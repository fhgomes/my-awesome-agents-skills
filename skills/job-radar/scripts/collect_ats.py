#!/usr/bin/env python3
"""Collect postings from company ATS public JSON endpoints into the job-radar jobs file.

Supported: Greenhouse, Lever, Ashby, SmartRecruiters, Workable, Recruitee, Teamtailor (RSS),
Workday (cxs), InHire, Gupy company page. Targets come from <ws>/data/targets.yaml (contract 3.1).

Usage:
  python collect_ats.py --ws <workspace>                       # every target in data/targets.yaml
  python collect_ats.py --ws <ws> --only "Acme,Beta" --ats greenhouse --budget-min 20
  python collect_ats.py --ws <ws> --discover https://acme.com/careers [--name Acme] [--write]
  python collect_ats.py --ws <ws> --probe-slugs "Acme Inc"     # try slug variants on the main ATSs

Output: data/jobs/<ats>-<YYYYMMDD>.json (one file per ATS family, contract 4), full posting text in
data/jd/<id>.md, raw responses in data/raw/<ats>/<YYYYMMDD>/ (a re-run the same day parses from disk,
so an interrupted run resumes for free). Titles are filtered with the profile (role_families[].titles,
title_include_regex, title_exclude_regex); coverage keeps open and matched counts per company.

This file also hosts the small collector toolkit (polite HTTP client with cache, backoff and block
detection; title matcher; jobs-file writer) that collect_linkedin_guest.py and collect_boards.py import.
Standard library only (PyYAML is used when present, as in common.py).
"""
import argparse
import datetime as _dt
import hashlib
import html
import json
import os
import re
import sys
import time
import unicodedata
import urllib.error
import urllib.parse
import urllib.request

HERE = os.path.dirname(os.path.abspath(__file__))
if HERE not in sys.path:
    sys.path.insert(0, HERE)
try:  # W1's shared helpers; everything below has a local fallback
    import common as _common  # noqa: E402
except Exception:  # pragma: no cover - common.py missing or broken
    _common = None

UA = ("Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
      "(KHTML, like Gecko) Chrome/131.0.0.0 Safari/537.36")


# ----------------------------------------------------------------------------- basics
def utf8_stdout():
    for s in (sys.stdout, sys.stderr):
        try:
            s.reconfigure(encoding="utf-8", errors="replace")
        except Exception:
            pass


def _cf(*names):
    """First callable found in common.py among `names`, else None."""
    for n in names:
        f = getattr(_common, n, None) if _common else None
        if callable(f):
            return f
    return None


def today():
    return _dt.date.today().strftime("%Y%m%d")


def now_iso():
    return _dt.datetime.now().astimezone().isoformat(timespec="seconds")


def read_json(path, default=None):
    f = _cf("read_json", "load_json")
    if f:
        try:
            return f(path)
        except Exception:
            pass
    try:
        with open(path, encoding="utf-8") as fh:
            return json.load(fh)
    except Exception:
        return default


def write_json(path, obj):
    f = _cf("write_json_atomic", "write_json", "dump_json", "atomic_write_json")
    if f:
        try:
            f(path, obj)
            return
        except TypeError:
            pass
    os.makedirs(os.path.dirname(os.path.abspath(path)), exist_ok=True)
    tmp = path + ".tmp"
    with open(tmp, "w", encoding="utf-8", newline="\n") as fh:
        json.dump(obj, fh, ensure_ascii=False, indent=1)
    os.replace(tmp, path)


def write_text(path, text):
    os.makedirs(os.path.dirname(os.path.abspath(path)), exist_ok=True)
    tmp = path + ".tmp"
    with open(tmp, "w", encoding="utf-8", newline="\n") as fh:
        fh.write(text)
    os.replace(tmp, path)


def strip_accents(s):
    return "".join(c for c in unicodedata.normalize("NFKD", s or "") if not unicodedata.combining(c))


def slugify(s, maxlen=60):
    s = re.sub(r"[^a-z0-9]+", "-", strip_accents(str(s or "")).lower()).strip("-")
    return s[:maxlen].strip("-") or "x"


def safe_id(*parts):
    raw = "-".join(str(p) for p in parts if p not in (None, ""))
    s = re.sub(r"[^A-Za-z0-9_.-]+", "-", raw).strip("-.")
    if len(s) > 120:
        s = s[:100] + "-" + hashlib.md5(raw.encode()).hexdigest()[:10]
    return s


def load_yaml_or_json(path):
    """YAML via PyYAML; else <same name>.json; else a tiny parser good enough for targets.yaml."""
    if not os.path.exists(path):
        return None
    with open(path, encoding="utf-8") as fh:
        text = fh.read()
    try:
        import yaml  # type: ignore
        return yaml.safe_load(text)
    except ImportError:
        pass
    jp = os.path.splitext(path)[0] + ".json"
    if os.path.exists(jp):
        return read_json(jp)
    return _mini_yaml_list(text)


def _mini_yaml_list(text):
    """Parse `key:\n  - { a: b, c: d }` or block-style list items of scalars. Nothing else."""
    out, key, cur = {}, None, None
    for line in text.splitlines():
        if not line.strip() or line.lstrip().startswith("#"):
            continue
        m = re.match(r"^([A-Za-z_][\w-]*):\s*$", line)
        if m:
            key = m.group(1)
            out[key] = []
            continue
        m = re.match(r"^\s*-\s*\{(.*)\}\s*$", line)
        if m and key:
            item = {}
            for part in re.findall(r'([\w-]+)\s*:\s*("[^"]*"|\'[^\']*\'|[^,]*)', m.group(1)):
                item[part[0]] = part[1].strip().strip("\"'")
            out[key].append(item)
            cur = None
            continue
        m = re.match(r"^\s*-\s*([\w-]+)\s*:\s*(.*)$", line)
        if m and key:
            cur = {m.group(1): m.group(2).strip().strip("\"'")}
            out[key].append(cur)
            continue
        m = re.match(r"^\s+([\w-]+)\s*:\s*(.*)$", line)
        if m and cur is not None:
            cur[m.group(1)] = m.group(2).strip().strip("\"'")
    return out


def load_profile(ws, profile_path=None):
    """Profile dict. Uses common.load_profile when available."""
    f = _cf("load_profile")
    if f and not profile_path:
        for arg in (ws, os.path.join(ws, "profile.yaml")):
            try:
                p = f(arg)
                if isinstance(p, dict):
                    return p
            except SystemExit:
                raise
            except Exception:
                continue
    path = profile_path or os.path.join(ws, "profile.yaml")
    if not os.path.exists(path) and os.path.exists(os.path.splitext(path)[0] + ".json"):
        return read_json(os.path.splitext(path)[0] + ".json", {}) or {}
    if not os.path.exists(path):
        sys.exit(f"profile not found: {path}")
    try:
        import yaml  # type: ignore
    except ImportError:
        jp = os.path.splitext(path)[0] + ".json"
        if os.path.exists(jp):
            return read_json(jp, {}) or {}
        sys.exit("PyYAML missing and no profile.json next to profile.yaml: pip install pyyaml")
    with open(path, encoding="utf-8") as fh:
        return yaml.safe_load(fh) or {}


class Budget:
    def __init__(self, minutes):
        self.t0 = time.time()
        self.limit = float(minutes) * 60 if minutes else 0

    def left(self):
        return float("inf") if not self.limit else self.limit - (time.time() - self.t0)

    def expired(self):
        return self.left() <= 0


# ----------------------------------------------------------------------------- text helpers
_BLOCK_TAGS = re.compile(r"(?i)<\s*(br|/p|/div|/h[1-6]|/li|/ul|/ol|/tr|hr)[^>]*>")


def html_to_text(s):
    if not s:
        return ""
    if "&lt;" in s and "<" not in s.replace("&lt;", ""):
        s = html.unescape(s)  # Greenhouse returns escaped HTML
    s = re.sub(r"(?is)<(script|style)[^>]*>.*?</\1>", " ", s)
    s = re.sub(r"(?i)<\s*li[^>]*>", "\n- ", s)
    s = re.sub(r"(?i)(?=<\s*p[\s>/])", "\n\n", s)   # HN-style bare <p> separators
    s = re.sub(r"(?i)<\s*h[1-6][^>]*>", "\n\n## ", s)
    s = _BLOCK_TAGS.sub("\n", s)
    s = re.sub(r"<[^>]+>", " ", s)
    s = html.unescape(s).replace("\xa0", " ")
    s = re.sub(r"[ \t\r\f\v]+", " ", s)
    s = re.sub(r" *\n *", "\n", s)
    s = re.sub(r"\n{3,}", "\n\n", s)
    return s.strip()


def clean(s):
    return re.sub(r"\s+", " ", html.unescape(re.sub(r"<[^>]+>", " ", s or ""))).strip()


_COUNTRIES = [
    ("BR", r"brazil|brasil|s[aã]o paulo|rio de janeiro|belo horizonte|curitiba|florian[oó]polis|porto alegre|"
           r"campinas|recife|bras[ií]lia|\bsp,|, sp\b|\bbrazilian"),
    ("US", r"united states|\busa\b|\bu\.s\.|, us\b|\bus-|new york|san francisco|seattle|austin|boston|"
           r"chicago|los angeles|denver|atlanta|remote - us\b|remote, us\b|\(us\)"),
    ("CA", r"canada|toronto|vancouver|montreal|ottawa"),
    ("MX", r"mexico|m[eé]xico|guadalajara|monterrey"),
    ("AR", r"argentina|buenos aires"),
    ("CO", r"colombia|bogot[aá]|medell[ií]n"),
    ("CL", r"\bchile\b|santiago"),
    ("UY", r"uruguay|montevideo"),
    ("PE", r"\bperu\b|\blima\b"),
    ("PT", r"portugal|lisbo[an]|porto, portugal"),
    ("ES", r"\bspain\b|espa[nñ]a|madrid|barcelona"),
    ("GB", r"united kingdom|\buk\b|london|england|scotland"),
    ("IE", r"ireland|dublin"),
    ("DE", r"germany|deutschland|berlin|munich|m[uü]nchen|hamburg"),
    ("NL", r"netherlands|amsterdam"),
    ("FR", r"france|paris"),
    ("PL", r"poland|warsaw|krak[oó]w"),
    ("IN", r"\bindia\b|bangalore|bengaluru|hyderabad|pune|chennai|gurgaon|noida"),
    ("SE", r"sweden|stockholm"), ("CH", r"switzerland|z[uü]rich|geneva"), ("IT", r"\bitaly\b|milan"),
    ("AU", r"australia|sydney|melbourne"), ("SG", r"singapore"), ("IL", r"israel|tel aviv"),
    ("JP", r"japan|tokyo"),
]
_COUNTRY_RX = [(c, re.compile(rx, re.I)) for c, rx in _COUNTRIES]
COUNTRY_NAMES = {"BR": "Brazil", "US": "United States", "CA": "Canada", "MX": "Mexico", "AR": "Argentina",
                 "CO": "Colombia", "CL": "Chile", "UY": "Uruguay", "PE": "Peru", "PT": "Portugal",
                 "ES": "Spain", "GB": "United Kingdom", "IE": "Ireland", "DE": "Germany",
                 "NL": "Netherlands", "FR": "France", "PL": "Poland", "IN": "India", "SE": "Sweden",
                 "CH": "Switzerland", "IT": "Italy", "AU": "Australia", "SG": "Singapore", "IL": "Israel",
                 "JP": "Japan"}


def infer_country(*texts):
    """ISO-2 country when exactly one country is named in the location text, else None."""
    t = " | ".join(x for x in texts if x)
    if not t:
        return None
    found = {c for c, rx in _COUNTRY_RX if rx.search(t)}
    return found.pop() if len(found) == 1 else None


def norm_country(v):
    if not v:
        return None
    v = str(v).strip()
    if len(v) == 2 and v.isalpha():
        return v.upper()
    if len(v) == 3 and v.isalpha():
        return {"BRA": "BR", "USA": "US", "CAN": "CA", "MEX": "MX", "ARG": "AR", "COL": "CO", "CHL": "CL",
                "PRT": "PT", "ESP": "ES", "GBR": "GB", "DEU": "DE", "IND": "IN", "IRL": "IE",
                "NLD": "NL", "FRA": "FR", "POL": "PL", "URY": "UY", "PER": "PE"}.get(v.upper())
    return infer_country(v)


def infer_work_model(*texts):
    t = " ".join(x for x in texts if x).lower()
    if not t:
        return "unknown"
    if re.search(r"hybrid|h[ií]brid", t):
        return "hybrid"
    if re.search(r"\bremote\b|remoto|remota|home.?office|anywhere|work from home|\bwfh\b|teletrabalho", t):
        return "remote"
    if re.search(r"on.?site|in.?office|presencial|onsite", t):
        return "onsite"
    return "unknown"


def wm_from_enum(v):
    """Map ATS enum values (Remote/Hybrid/OnSite/on_site/remote...) to the contract enum."""
    if v is None:
        return None
    s = str(v).lower().replace("-", "").replace("_", "").replace(" ", "")
    if s in ("remote", "remoto", "fullyremote", "true"):
        return "remote"
    if s in ("hybrid", "hibrido", "híbrido"):
        return "hybrid"
    if s in ("onsite", "office", "inoffice", "presencial", "false"):
        return "onsite"
    return None


def salary(currency=None, mn=None, mx=None, period=None, text=None):
    def num(v):
        try:
            return None if v in (None, "") else (int(v) if float(v) == int(float(v)) else float(v))
        except Exception:
            return None
    mn, mx = num(mn), num(mx)
    if mn is None and mx is None and not text:
        return None
    return {"currency": (currency or None) and str(currency).upper(), "min": mn, "max": mx,
            "period": period, "text": text or None}


def period_from_text(s):
    s = (s or "").lower()
    if re.search(r"year|annual|yr\b|/y\b|anual|ano", s):
        return "year"
    if re.search(r"month|mensal|/mo\b|m[eê]s", s):
        return "month"
    if re.search(r"hour|hora|/hr\b|/h\b", s):
        return "hour"
    return None


def salary_from_text(txt):
    """'$150,000.00/yr - $200,000.00/yr', '$180k-$225k' -> salary object; anything else -> text only."""
    if not txt:
        return None
    cur = {"$": "USD", "R$": "BRL", "€": "EUR", "£": "GBP", "CA$": "CAD"}
    m = re.findall(r"(R\$|CA\$|\$|€|£)\s?([\d.,]+)\s*([kK])?(?:/(yr|mo|hr))?", txt)
    if not m:
        return salary(text=txt)

    def num(s, k):
        s = s.strip(".,")
        if "," in s and "." in s:   # 150,000.00 | 25.000,00
            s = s.replace(",", "") if s.rfind(".") > s.rfind(",") else s.replace(".", "").replace(",", ".")
        elif "," in s:              # 150,000 | 3,5
            s = s.replace(",", "") if re.search(r",\d{3}$", s) else s.replace(",", ".")
        elif "." in s and re.search(r"\.\d{3}$", s) and not k:   # 25.000 (thousands)
            s = s.replace(".", "")
        v = float(s or 0)
        return v * 1000 if k else v
    vals = [num(a, k) for _, a, k, _ in m]
    unit = next((g[3] for g in m if g[3]), "")
    per = {"yr": "year", "mo": "month", "hr": "hour"}.get(unit) or period_from_text(txt)
    return salary(cur.get(m[0][0]), min(vals), max(vals), per, txt)


def iso_date(v):
    """YYYY-MM-DD from ISO string, epoch seconds or epoch ms; None if unknown."""
    if v in (None, ""):
        return None
    try:
        if isinstance(v, (int, float)) or (isinstance(v, str) and v.isdigit()):
            x = float(v)
            if x > 1e11:
                x /= 1000.0
            return _dt.datetime.fromtimestamp(x, _dt.timezone.utc).strftime("%Y-%m-%d")
        m = re.match(r"(\d{4}-\d{2}-\d{2})", str(v))
        if m:
            return m.group(1)
        from email.utils import parsedate_to_datetime
        return parsedate_to_datetime(str(v)).strftime("%Y-%m-%d")
    except Exception:
        return None


# ----------------------------------------------------------------------------- title matcher
_STOP = {"of", "the", "and", "de", "da", "do", "e", "a", "an", "for", "in", "em", "para", "-", "&", "/"}


def _tokens(s):
    return [t for t in re.split(r"[^a-z0-9+#.]+", strip_accents(s or "").lower()) if t and t not in _STOP]


class TitleMatcher:
    """Relevance by title, from profile.target. A title matches when no exclude regex hits and either an
    include regex hits or every word of one profile title appears in it (order free)."""

    def __init__(self, profile, match_all=False):
        tgt = (profile or {}).get("target") or {}
        self.match_all = match_all
        self.families = []
        for fam in tgt.get("role_families") or []:
            for t in fam.get("titles") or []:
                toks = set(_tokens(t))
                if toks:
                    self.families.append((fam.get("id"), toks))
        self.inc = [re.compile(r, re.I) for r in (tgt.get("title_include_regex") or []) if r]
        self.exc = [re.compile(r, re.I) for r in (tgt.get("title_exclude_regex") or []) if r]
        if not self.families and not self.inc:
            self.match_all = True

    def family(self, title):
        """family id (or True when only an include regex hit); None when not relevant."""
        title = title or ""
        if any(r.search(title) for r in self.exc):
            return None
        toks = set(_tokens(title))
        for fid, ft in self.families:
            if ft <= toks:
                return fid or True
        if any(r.search(title) for r in self.inc):
            return True
        return True if self.match_all else None

    def match(self, title):
        return self.family(title) is not None


# ----------------------------------------------------------------------------- HTTP
BLOCK_MARKERS = re.compile(
    r"just a moment|cf-chl|challenge-platform|attention required|access denied|verify you are human|"
    r"human verification|security check|are you a robot|captcha-delivery|px-captcha|datadome|"
    r"authwall|sign in to view|please log in|request unsuccessful|incapsula|perimeterx", re.I)


class Resp:
    __slots__ = ("status", "text", "url", "blocked", "cached", "ctype", "error")

    def __init__(self, status=0, text="", url="", blocked=None, cached=False, ctype="", error=None):
        self.status, self.text, self.url, self.blocked = status, text, url, blocked
        self.cached, self.ctype, self.error = cached, ctype, error

    @property
    def ok(self):
        return self.status == 200 and not self.blocked

    def json(self):
        try:
            return json.loads(self.text)
        except Exception:
            return None


def detect_block(status, body, final_url="", expect="json", min_bytes=0):
    """Reason string when the answer is a block page / throttle, else None. Blocks are data, not content."""
    if status in (429, 999):
        return f"HTTP {status} (throttled)"
    low_url = (final_url or "").lower()
    if any(k in low_url for k in ("/authwall", "/login", "/checkpoint", "/uas/login", "captcha")):
        return f"login wall / challenge redirect ({final_url[:80]})"
    body = body or ""
    if expect == "json":
        s = body.lstrip()[:1]
        if status == 200 and s in ("{", "["):
            return None
        if status == 200 and s == "<" and BLOCK_MARKERS.search(body[:20000]):
            return "challenge page instead of JSON"
        if status == 403 and (s == "<" or BLOCK_MARKERS.search(body[:5000])):
            return "HTTP 403 (bot protection)"
        return None
    head = body[:20000]
    title = re.search(r"(?is)<title[^>]*>(.*?)</title>", head)
    title = title.group(1) if title else ""
    if BLOCK_MARKERS.search(title) or (len(body) < 20000 and BLOCK_MARKERS.search(head)):
        return "challenge / login page"
    if status == 403:
        return "HTTP 403"
    if status == 200 and min_bytes and len(body) < min_bytes:
        return f"tiny body ({len(body)} bytes)"
    return None


class Http:
    """Polite client: per-host pacing, same-day disk cache, backoff on 429/999/503, block detection,
    per-host request cap, and a host kill-switch after repeated throttling (never hammer)."""

    def __init__(self, ws, source, budget=None, interval=0.8, refresh=False, max_tries=4,
                 base_wait=15, max_per_host=0, log=None, cache=True, day=None, offline=False, own_cookies=False):
        self.raw_dir = os.path.join(ws, "data", "raw", source, day or today())
        self.budget = budget or Budget(0)
        self.interval = interval
        self.host_interval = {}
        self.refresh, self.max_tries, self.base_wait = refresh, max_tries, base_wait
        self.max_per_host = max_per_host
        self.cache = cache
        self.offline = offline
        # own_cookies: a fresh, private cookie jar for sites that need a session (Consider CSRF).
        # Never load the user's browser cookies.
        self.opener = (urllib.request.build_opener(urllib.request.HTTPCookieProcessor()) if own_cookies
                       else urllib.request.build_opener())
        self.last = {}
        self.count = {}
        self.dead = {}          # host -> reason
        self.log = log or (lambda *a: print(*a, flush=True))
        self.stats = {"net": 0, "cache": 0, "blocked": 0}

    def _key(self, method, url, data):
        h = hashlib.sha1((method + " " + url + " " + (data or "")).encode()).hexdigest()[:16]
        host = urllib.parse.urlparse(url).netloc
        return os.path.join(self.raw_dir, f"{slugify(host, 40)}-{h}")

    def request(self, url, method="GET", data=None, headers=None, expect="json", min_bytes=0,
                cache=True, ext=None):
        if isinstance(data, (dict, list)):
            data = json.dumps(data)
        host = urllib.parse.urlparse(url).netloc
        ext = ext or {"json": "json", "html": "html", "xml": "xml"}.get(expect, "txt")
        path = self._key(method, url, data) + "." + ext
        if self.cache and cache and not self.refresh and os.path.exists(path):
            with open(path, encoding="utf-8") as fh:
                self.stats["cache"] += 1
                return Resp(200, fh.read(), url, None, True)
        if self.offline:
            return Resp(0, "", url, None, error="offline: not in today's raw cache")
        if host in self.dead:
            return Resp(0, "", url, f"host skipped: {self.dead[host]}")
        if self.max_per_host and self.count.get(host, 0) >= self.max_per_host:
            return Resp(0, "", url, None, error=f"request cap reached for {host}")
        h = {"User-Agent": UA, "Accept-Language": "en-US,en;q=0.9,pt-BR;q=0.8",
             "Accept": "application/json, text/plain, */*" if expect == "json"
             else "text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8"}
        if data is not None:
            h["Content-Type"] = "application/json"
        h.update(headers or {})
        body_bytes = data.encode() if isinstance(data, str) else data
        last_reason = None
        for attempt in range(1, self.max_tries + 1):
            gap = self.host_interval.get(host, self.interval) - (time.time() - self.last.get(host, 0))
            if gap > 0:
                time.sleep(gap)
            self.last[host] = time.time()
            self.count[host] = self.count.get(host, 0) + 1
            self.stats["net"] += 1
            st, text, final, ctype, retry_after = 0, "", url, "", None
            try:
                req = urllib.request.Request(url, data=body_bytes, headers=h, method=method)
                with self.opener.open(req, timeout=40) as r:
                    st, final, ctype = r.status, r.geturl(), r.headers.get("Content-Type", "")
                    text = r.read().decode("utf-8", "replace")
            except urllib.error.HTTPError as e:
                st, final = e.code, e.geturl() or url
                retry_after = e.headers.get("Retry-After") if e.headers else None
                try:
                    text = e.read().decode("utf-8", "replace")
                except Exception:
                    text = ""
            except Exception as e:  # network error: short retry
                last_reason = f"network error: {e.__class__.__name__}"
                if attempt < min(self.max_tries, 3) and self.budget.left() > 10:
                    time.sleep(5 * attempt)
                    continue
                return Resp(0, "", url, None, error=last_reason)
            if st in (429, 999, 503):
                wait = self.base_wait * attempt
                try:
                    wait = max(wait, min(float(retry_after), 300)) if retry_after else wait
                except ValueError:
                    pass
                last_reason = f"HTTP {st} (throttled)"
                self.log(f"  {host}: HTTP {st}, attempt {attempt}/{self.max_tries}, waiting {wait:.0f}s")
                if attempt == self.max_tries or self.budget.left() < wait + 5:
                    break
                time.sleep(wait)
                continue
            blocked = detect_block(st, text, final, expect, min_bytes)
            if blocked:
                self.stats["blocked"] += 1
                if "403" in blocked or "challenge" in blocked or "login" in blocked:
                    self.dead[host] = blocked
                return Resp(st, text, final, blocked, False, ctype)
            if st == 200 and self.cache and cache:
                write_text(path, text)
            return Resp(st, text, final, None, False, ctype)
        self.stats["blocked"] += 1
        self.dead[host] = last_reason or "throttled"
        return Resp(429, "", url, last_reason or "throttled")

    def get_json(self, url, **kw):
        r = self.request(url, expect="json", **kw)
        return r, (r.json() if r.ok else None)


# ----------------------------------------------------------------------------- jobs file
JOB_KEYS = ["id", "source", "url", "apply_url", "title", "company", "company_slug", "location", "country",
            "work_model", "eligible_regions", "salary", "posted", "jd_path", "jd_complete", "ats", "tags",
            "applicants", "closed"]


def make_job(**kw):
    j = {k: None for k in JOB_KEYS}
    j.update({"tags": [], "closed": False, "jd_complete": False, "work_model": "unknown"})
    for k, v in kw.items():
        if k in j:
            j[k] = v
    if j["id"] and safe_id(j["id"]) != j["id"]:   # ids name files in data/jd/
        j["id"] = safe_id(j["id"])
    if j["work_model"] not in ("remote", "hybrid", "onsite", "unknown"):
        j["work_model"] = "unknown"
    j["tags"] = [t for t in dict.fromkeys(str(x).strip() for x in (j["tags"] or []) if x not in (None, "", []))
                 if t and t.lower() not in ("none", "null")]
    return j


def write_jd(ws, job, text, header_extra=None, complete=None):
    """Write data/jd/<id>.md; sets jd_path and jd_complete on the job. Returns the job."""
    text = (text or "").strip()
    if not text:
        job["jd_path"], job["jd_complete"] = None, False
        return job
    rel = f"data/jd/{job['id']}.md"
    lines = [f"# {job.get('title') or ''} — {job.get('company') or ''}", "",
             f"- source: {job.get('source')}", f"- url: {job.get('url')}"]
    if job.get("apply_url") and job.get("apply_url") != job.get("url"):
        lines.append(f"- apply: {job['apply_url']}")
    for k in ("location", "work_model", "country", "posted"):
        if job.get(k):
            lines.append(f"- {k}: {job[k]}")
    if job.get("salary") and (job["salary"].get("text") or job["salary"].get("min")):
        s = job["salary"]
        lines.append(f"- salary: {s.get('text') or ''} [{s.get('currency')} {s.get('min')}-{s.get('max')}"
                     f" / {s.get('period')}]")
    for k, v in (header_extra or {}).items():
        if v:
            lines.append(f"- {k}: {v}")
    lines += ["", "---", "", text, ""]
    write_text(os.path.join(ws, rel), "\n".join(lines))
    job["jd_path"] = rel
    job["jd_complete"] = bool(len(text) >= 400) if complete is None else bool(complete)
    return job


class JobsOut:
    """data/jobs/<key>-<YYYYMMDD>.json, merged with what an earlier run wrote the same day."""

    def __init__(self, ws, key, label, day=None):
        self.ws, self.key, self.label = ws, key, label
        self.path = os.path.join(ws, "data", "jobs", f"{key}-{day or today()}.json")
        old = read_json(self.path, {}) or {}
        self.jobs = {j["id"]: j for j in old.get("jobs", []) if isinstance(j, dict) and j.get("id")}
        cov = old.get("coverage") or {}
        self.companies = {(c.get("ats"), str(c.get("token"))): c for c in cov.get("companies_checked", [])}
        self.sources = {(s.get("source"), s.get("url")): s for s in cov.get("sources_checked", [])}
        self.not_covered = list(cov.get("not_covered", []))

    def drop_prefix(self, prefix):
        for i in [i for i in self.jobs if i.startswith(prefix)]:
            del self.jobs[i]

    def add(self, job):
        old = self.jobs.get(job["id"])
        if old and old.get("jd_path") and not job.get("jd_path"):
            return
        self.jobs[job["id"]] = job

    def company(self, entry):
        self.companies[(entry.get("ats"), str(entry.get("token")))] = entry

    def source(self, entry):
        self.sources[(entry.get("source"), entry.get("url"))] = entry

    def gap(self, text):
        if text not in self.not_covered:
            self.not_covered.append(text)

    def save(self):
        cov = {"companies_checked": list(self.companies.values()),
               "sources_checked": list(self.sources.values()),
               "not_covered": self.not_covered}
        write_json(self.path, {"source": self.key, "collected_at": now_iso(), "coverage": cov,
                               "jobs": sorted(self.jobs.values(), key=lambda j: j["id"])})
        return self.path


# ============================================================================= ATS collectors
ATS_LABEL = {"greenhouse": "Greenhouse", "lever": "Lever", "ashby": "Ashby", "smartrecruiters": "SmartRecruiters",
             "workable": "Workable", "recruitee": "Recruitee", "teamtailor": "Teamtailor", "workday": "Workday",
             "inhire": "InHire", "gupy": "Gupy"}
ATS_PREFIX = {"greenhouse": "gh", "lever": "lv", "ashby": "ab", "smartrecruiters": "sr", "workable": "wk",
              "recruitee": "rc", "teamtailor": "tt", "workday": "wd", "inhire": "ih", "gupy": "gp"}


class Ctx:
    def __init__(self, ws, http, matcher, args):
        self.ws, self.http, self.matcher, self.args = ws, http, matcher, args
        self.outs = {}
        self._details = {}

    def out(self, ats):
        if ats not in self.outs:
            self.outs[ats] = JobsOut(self.ws, ats, ATS_LABEL.get(ats, ats))
        return self.outs[ats]

    def detail_ok(self, key):
        """Per-company cap on detail requests (--max-details)."""
        cap = self.args.max_details
        n = self._details.get(key, 0)
        if cap is not None and n >= cap:
            return False
        self._details[key] = n + 1
        return True


def _base(t, ats, native_id, **kw):
    tok = slugify(t.get("token"), 40)
    company = kw.pop("company", None) or t.get("name") or t.get("token")
    return make_job(id=safe_id(ATS_PREFIX[ats], tok, native_id), source=ATS_LABEL[ats], ats=ats,
                    company=company, company_slug=slugify(company), **kw)


def _cents(v):
    try:
        return None if v is None else round(float(v) / 100)
    except Exception:
        return None


def ats_greenhouse(ctx, t):
    tok = t["token"]
    r, d = ctx.http.get_json(f"https://boards-api.greenhouse.io/v1/boards/{tok}/jobs")
    if d is None:
        return {"error": r.blocked or r.error or f"HTTP {r.status}"}
    jobs, matched = d.get("jobs") or [], []
    for it in jobs:
        title = it.get("title") or ""
        if not ctx.matcher.match(title):
            continue
        loc = (it.get("location") or {}).get("name") or ""
        meta = " ".join(f"{m.get('name')}: {m.get('value')}" for m in (it.get("metadata") or [])
                        if isinstance(m, dict) and m.get("value") not in (None, "", []))
        j = _base(t, "greenhouse", it.get("id"), title=title, url=it.get("absolute_url"),
                  apply_url=it.get("absolute_url"), location=loc or None,
                  country=infer_country(loc), work_model=infer_work_model(loc, meta),
                  posted=iso_date(it.get("first_published") or it.get("updated_at")),
                  tags=[x.get("name") for x in it.get("departments") or [] if isinstance(x, dict)])
        text = ""
        if not ctx.args.no_details and ctx.detail_ok(("greenhouse", tok)):
            r2, dd = ctx.http.get_json(
                f"https://boards-api.greenhouse.io/v1/boards/{tok}/jobs/{it.get('id')}?pay_transparency=true")
            if dd:
                text = html_to_text(dd.get("content"))
                pr = [p for p in dd.get("pay_input_ranges") or [] if isinstance(p, dict)]
                if pr:
                    p = pr[0]
                    mn, mx, cur = _cents(p.get("min_cents")), _cents(p.get("max_cents")), p.get("currency_type")
                    label = clean(str(p.get("title") or ""))[:80]
                    per = period_from_text(label + " " + clean(str(p.get("blurb") or ""))[:300])
                    if not per and cur in ("USD", "EUR", "GBP", "CAD") and (mn or 0) >= 20000:
                        per = "year"
                    j["salary"] = salary(cur, mn, mx, per, (f"{label}: " if label else "")
                                         + f"{cur} {mn}-{mx}" + (f" (+{len(pr) - 1} more ranges)" if len(pr) > 1 else ""))
                if j["work_model"] == "unknown":
                    j["work_model"] = infer_work_model(" ".join(
                        str(o.get("name") or "") for o in dd.get("offices") or [] if isinstance(o, dict)))
        write_jd(ctx.ws, j, text)
        matched.append(j)
    return {"open": d.get("meta", {}).get("total", len(jobs)), "jobs": matched}


def _lever_interval(v):
    v = (v or "").lower()
    return "year" if "year" in v else "month" if "month" in v else "hour" if "hour" in v else None


def ats_lever(ctx, t):
    tok = t["token"]
    host = "api.eu.lever.co" if str(t.get("site") or "").lower() in ("eu", "api.eu.lever.co") else "api.lever.co"
    r, d = ctx.http.get_json(f"https://{host}/v0/postings/{tok}?mode=json")
    if d is None:
        return {"error": r.blocked or r.error or f"HTTP {r.status}"}
    if isinstance(d, dict):  # {"ok": false, "error": "Document not found"}
        return {"error": d.get("error") or "unexpected answer"}
    matched = []
    for it in d:
        title = it.get("text") or ""
        if not ctx.matcher.match(title):
            continue
        cat = it.get("categories") or {}
        loc = cat.get("location") or ", ".join(cat.get("allLocations") or []) or ""
        wm = wm_from_enum(it.get("workplaceType")) or infer_work_model(loc, cat.get("commitment"))
        sr = it.get("salaryRange") or {}
        j = _base(t, "lever", it.get("id"), title=title, url=it.get("hostedUrl"), apply_url=it.get("applyUrl"),
                  location=loc or None, country=norm_country(it.get("country")) or infer_country(loc),
                  work_model=wm, posted=iso_date(it.get("createdAt")),
                  salary=salary(sr.get("currency"), sr.get("min"), sr.get("max"), _lever_interval(sr.get("interval")),
                                it.get("salaryDescriptionPlain") or None) if sr else None,
                  tags=[cat.get("team"), cat.get("commitment"), cat.get("department")])
        parts = [it.get("descriptionPlain") or html_to_text(it.get("description"))]
        for li in it.get("lists") or []:
            parts.append(f"## {li.get('text')}\n{html_to_text(li.get('content'))}")
        parts.append(it.get("additionalPlain") or html_to_text(it.get("additional")))
        write_jd(ctx.ws, j, "\n\n".join(p for p in parts if p))
        matched.append(j)
    return {"open": len(d), "jobs": matched}


def ats_ashby(ctx, t):
    tok = t["token"]
    r, d = ctx.http.get_json(
        f"https://api.ashbyhq.com/posting-api/job-board/{urllib.parse.quote(tok)}?includeCompensation=true")
    if d is None:
        return {"error": r.blocked or r.error or f"HTTP {r.status}"}
    jobs, matched = d.get("jobs") or [], []
    for it in jobs:
        title = it.get("title") or ""
        if it.get("isListed") is False or not ctx.matcher.match(title):
            continue
        sec = [s.get("location") for s in it.get("secondaryLocations") or [] if isinstance(s, dict)]
        loc = "; ".join(x for x in [it.get("location")] + sec if x)
        addr = ((it.get("address") or {}).get("postalAddress") or {})
        wm = wm_from_enum(it.get("workplaceType")) or ("remote" if it.get("isRemote") else infer_work_model(loc))
        comp = it.get("compensation") or {}
        sal = None
        for c in comp.get("summaryComponents") or []:
            if (c.get("compensationType") or "").lower() == "salary":
                iv = (c.get("interval") or "").upper()
                per = "year" if "YEAR" in iv else "month" if "MONTH" in iv else "hour" if "HOUR" in iv else None
                sal = salary(c.get("currencyCode"), c.get("minValue"), c.get("maxValue"), per,
                             comp.get("compensationTierSummary") or comp.get("scrapeableCompensationSalarySummary"))
                break
        if not sal and (comp.get("compensationTierSummary") or comp.get("scrapeableCompensationSalarySummary")):
            sal = salary(text=comp.get("compensationTierSummary") or comp.get("scrapeableCompensationSalarySummary"))
        j = _base(t, "ashby", it.get("id"), title=title, url=it.get("jobUrl"), apply_url=it.get("applyUrl"),
                  location=loc or None,
                  country=norm_country(addr.get("addressCountry")) or infer_country(loc), work_model=wm,
                  posted=iso_date(it.get("publishedAt")), salary=sal,
                  tags=[it.get("department"), it.get("team"), it.get("employmentType")])
        write_jd(ctx.ws, j, it.get("descriptionPlain") or html_to_text(it.get("descriptionHtml")))
        matched.append(j)
    return {"open": len(jobs), "jobs": matched}


def ats_smartrecruiters(ctx, t):
    tok = t["token"]
    items, offset, total = [], 0, None
    while True:
        r, d = ctx.http.get_json(
            f"https://api.smartrecruiters.com/v1/companies/{tok}/postings?limit=100&offset={offset}")
        if d is None:
            if not items:
                return {"error": r.blocked or r.error or f"HTTP {r.status}"}
            break
        total = d.get("totalFound", total)
        items += d.get("content") or []
        offset += 100
        if not d.get("content") or offset >= (total or 0) or offset >= 100 * ctx.args.max_pages:
            break
    if total == 0:
        return {"open": 0, "jobs": [], "note": "0 postings (SmartRecruiters answers 200 for any id: check the token)"}
    matched = []
    for it in items:
        title = it.get("name") or ""
        if not ctx.matcher.match(title):
            continue
        L = it.get("location") or {}
        loc = L.get("fullLocation") or ", ".join(x for x in (L.get("city"), L.get("region"), L.get("country")) if x)
        wm = "remote" if L.get("remote") else "hybrid" if L.get("hybrid") else infer_work_model(loc)
        pid = it.get("id")
        j = _base(t, "smartrecruiters", pid, title=title, url=f"https://jobs.smartrecruiters.com/{tok}/{pid}",
                  location=loc or None, country=norm_country(L.get("country")) or infer_country(loc),
                  work_model=wm, posted=iso_date(it.get("releasedDate")),
                  company=(it.get("company") or {}).get("name") or t.get("name"),
                  tags=[(it.get("experienceLevel") or {}).get("label"), (it.get("function") or {}).get("label")])
        text = ""
        if not ctx.args.no_details and ctx.detail_ok(("smartrecruiters", tok)):
            r2, dd = ctx.http.get_json(f"https://api.smartrecruiters.com/v1/companies/{tok}/postings/{pid}")
            if dd:
                secs = ((dd.get("jobAd") or {}).get("sections") or {})
                text = "\n\n".join(f"## {s.get('title') or k}\n{html_to_text(s.get('text'))}"
                                   for k, s in secs.items() if isinstance(s, dict) and s.get("text"))
                j["apply_url"] = dd.get("applyUrl")
                j["url"] = dd.get("postingUrl") or j["url"]
                L2 = dd.get("location") or {}
                if L2.get("remote"):
                    j["work_model"] = "remote"
                elif L2.get("hybrid"):
                    j["work_model"] = "hybrid"
                elif L2.get("remote") is False and L2.get("hybrid") is False:
                    j["work_model"] = "onsite"
                c = dd.get("compensation") or {}
                if c.get("min") or c.get("max"):
                    j["salary"] = salary(c.get("currency"), c.get("min"), c.get("max"),
                                         period_from_text(str(c.get("period") or "")),
                                         f"{c.get('currency')} {c.get('min')}-{c.get('max')} "
                                         f"{c.get('period') or ''}".strip())
                if dd.get("active") is False:
                    j["closed"] = True
        write_jd(ctx.ws, j, text)
        matched.append(j)
    return {"open": total if total is not None else len(items), "jobs": matched}


def ats_workable(ctx, t):
    tok = t["token"]
    r, d = ctx.http.get_json(f"https://apply.workable.com/api/v1/widget/accounts/{tok}")
    if d is None:
        return {"error": r.blocked or r.error or f"HTTP {r.status}"}
    uniq = {}
    for it in d.get("jobs") or []:
        sc = it.get("shortcode")
        if sc in uniq:
            uniq[sc].setdefault("locations", []).extend(it.get("locations") or [])
        else:
            uniq[sc] = dict(it)
    jobs, matched = list(uniq.values()), []
    name = t.get("name") or d.get("name")
    for it in jobs:
        title = it.get("title") or ""
        if not ctx.matcher.match(title):
            continue
        locs = it.get("locations") or []
        loc = "; ".join(", ".join(x for x in (l.get("city"), l.get("region"), l.get("country")) if x)
                        for l in locs if isinstance(l, dict) and not l.get("hidden")) \
            or ", ".join(x for x in (it.get("city"), it.get("state"), it.get("country")) if x)
        ccs = {l.get("countryCode") for l in locs if isinstance(l, dict) and l.get("countryCode")}
        cc = ccs.pop() if len(ccs) == 1 else None
        sc = it.get("shortcode")
        j = _base(t, "workable", sc, title=title, company=name,
                  url=it.get("url") or f"https://apply.workable.com/{tok}/j/{sc}/",
                  apply_url=it.get("application_url"), location=loc or None,
                  country=norm_country(cc) or infer_country(loc),
                  work_model="remote" if it.get("telecommuting") else infer_work_model(loc),
                  posted=iso_date(it.get("published_on") or it.get("created_at")),
                  tags=[it.get("department"), it.get("employment_type"), it.get("experience")])
        text = ""
        if not ctx.args.no_details and ctx.detail_ok(("workable", tok)):
            r2, dd = ctx.http.get_json(f"https://apply.workable.com/api/v2/accounts/{tok}/jobs/{sc}")
            if dd:
                text = "\n\n".join(f"## {k.title()}\n{html_to_text(dd.get(k))}"
                                   for k in ("description", "requirements", "benefits") if dd.get(k))
                wp = wm_from_enum(dd.get("workplace"))
                if wp:
                    j["work_model"] = wp
        write_jd(ctx.ws, j, text)
        matched.append(j)
    return {"open": len(jobs), "jobs": matched, "company_name": d.get("name")}


def ats_recruitee(ctx, t):
    tok = t["token"]
    r, d = ctx.http.get_json(f"https://{tok}.recruitee.com/api/offers/")
    if d is None:
        return {"error": r.blocked or r.error or f"HTTP {r.status}"}
    offers, matched = d.get("offers") or [], []
    for it in offers:
        title = it.get("title") or ""
        if not ctx.matcher.match(title):
            continue
        loc = it.get("location") or ", ".join(x for x in (it.get("city"), it.get("country")) if x)
        wm = "remote" if it.get("remote") else "hybrid" if it.get("hybrid") else \
            "onsite" if it.get("on_site") else infer_work_model(loc)
        s = it.get("salary") or {}
        j = _base(t, "recruitee", it.get("id"), title=title, url=it.get("careers_url"),
                  apply_url=it.get("careers_apply_url"), location=loc or None,
                  country=norm_country(it.get("country_code")) or infer_country(loc), work_model=wm,
                  posted=iso_date(it.get("published_at") or it.get("created_at")),
                  company=it.get("company_name") or t.get("name"),
                  salary=salary(s.get("currency"), s.get("min"), s.get("max"), period_from_text(s.get("period")))
                  if isinstance(s, dict) and (s.get("min") or s.get("max")) else None,
                  tags=[it.get("department"), it.get("employment_type_code"), it.get("experience_code")]
                  + list(it.get("tags") or []))
        write_jd(ctx.ws, j, "\n\n".join(x for x in (html_to_text(it.get("description")),
                                                     html_to_text(it.get("requirements"))) if x))
        matched.append(j)
    return {"open": len(offers), "jobs": matched}


def _xml_items(xml):
    return re.findall(r"(?is)<item\b.*?</item>", xml or "")


def _xml_tag(item, tag):
    m = re.search(rf"(?is)<{tag}\b[^>]*>(.*?)</{tag}>", item)
    if not m:
        return ""
    v = m.group(1).strip()
    c = re.match(r"(?is)^<!\[CDATA\[(.*)\]\]>$", v)
    return c.group(1) if c else html.unescape(v)


def ats_teamtailor(ctx, t):
    tok = t["token"]
    site = t.get("site") or (tok if "." in tok else f"{tok}.teamtailor.com")
    site = re.sub(r"^https?://", "", site).rstrip("/")
    items, offset = [], 0
    while True:
        url = f"https://{site}/jobs.rss" + (f"?offset={offset}" if offset else "")
        r = ctx.http.request(url, expect="xml")
        if not r.ok:
            if not items:
                return {"error": r.blocked or r.error or f"HTTP {r.status}"}
            break
        page = _xml_items(r.text)
        items += page
        offset += len(page)
        if len(page) < 100 or offset >= 100 * ctx.args.max_pages:
            break
    matched = []
    for it in items:
        title = clean(_xml_tag(it, "title"))
        if not ctx.matcher.match(title):
            continue
        link = clean(_xml_tag(it, "link"))
        loc = "; ".join(clean(x) for x in re.findall(r"(?is)<tt:city>(.*?)</tt:city>", it)) or \
            clean(_xml_tag(it, "tt:location"))
        countries = [clean(x) for x in re.findall(r"(?is)<tt:country>(.*?)</tt:country>", it)]
        remote = clean(_xml_tag(it, "remoteStatus") or _xml_tag(it, "tt:remoteStatus"))
        native = re.search(r"/jobs/(\d+)", link)
        j = _base(t, "teamtailor", native.group(1) if native else hashlib.md5(link.encode()).hexdigest()[:10],
                  title=title, url=link, apply_url=link, location=loc or None,
                  country=infer_country(*countries) if countries else infer_country(loc),
                  work_model=wm_from_enum(remote) or infer_work_model(remote, loc),
                  posted=iso_date(clean(_xml_tag(it, "pubDate"))),
                  tags=[clean(_xml_tag(it, "tt:department"))])
        write_jd(ctx.ws, j, html_to_text(_xml_tag(it, "description")))
        matched.append(j)
    return {"open": len(items), "jobs": matched}


def ats_workday(ctx, t):
    tok = t["token"]  # <tenant>.wd<N>/<site>
    m = re.match(r"^([\w-]+)\.(wd\d+)/([\w-]+)$", tok)
    if not m:
        return {"error": "workday token must be <tenant>.wd<N>/<site>"}
    tenant, wd, site = m.groups()
    host = f"{tenant}.{wd}.myworkdayjobs.com"
    ctx.http.host_interval[host] = max(2.2, ctx.http.interval)   # Workday throttles under ~2 s
    base = f"https://{host}/wday/cxs/{tenant}/{site}"
    r, d = ctx.http.get_json(base + "/jobs", method="POST",
                             data={"appliedFacets": {}, "limit": 1, "offset": 0, "searchText": ""})
    if d is None:
        return {"error": r.blocked or r.error or f"HTTP {r.status}"}
    total = d.get("total")
    queries = ctx.args.workday_query or _workday_queries(ctx)
    seen, matched = {}, []
    for q in queries:
        for page in range(ctx.args.max_pages):
            if ctx.http.budget.expired():
                break
            r, d = ctx.http.get_json(base + "/jobs", method="POST",
                                     data={"appliedFacets": {}, "limit": 20, "offset": page * 20, "searchText": q})
            posts = (d or {}).get("jobPostings") or []
            for p in posts:
                if p.get("externalPath") and p["externalPath"] not in seen and ctx.matcher.match(p.get("title")):
                    seen[p["externalPath"]] = p
            if len(posts) < 20:
                break
    for path, p in seen.items():
        native = (p.get("bulletFields") or [None])[0] or path.rsplit("/", 1)[-1]
        loc = p.get("locationsText") or ""
        j = _base(t, "workday", native, title=p.get("title"), url=f"https://{host}/{site}{path}",
                  location=loc or None, country=infer_country(loc), work_model=infer_work_model(loc),
                  posted=None, tags=[x for x in (p.get("bulletFields") or [])[1:]])
        text = ""
        if not ctx.args.no_details and ctx.detail_ok(("workday", tok)):
            r2, dd = ctx.http.get_json(base + path)
            info = (dd or {}).get("jobPostingInfo") or {}
            if info:
                text = html_to_text(info.get("jobDescription"))
                j["url"] = info.get("externalUrl") or j["url"]
                j["apply_url"] = j["url"]
                j["posted"] = iso_date(info.get("startDate"))
                loc2 = "; ".join(x for x in [info.get("location")] + list(info.get("additionalLocations") or []) if x)
                if loc2:
                    j["location"] = loc2
                    j["country"] = norm_country(((info.get("jobRequisitionLocation") or {}).get("country") or {})
                                                .get("alpha2Code")) or norm_country(
                        (info.get("country") or {}).get("descriptor")) or infer_country(loc2)
                j["work_model"] = wm_from_enum(info.get("remoteType")) or infer_work_model(
                    info.get("remoteType"), loc2, info.get("timeType"))
                if info.get("canApply") is False:
                    j["closed"] = True
        write_jd(ctx.ws, j, text)
        matched.append(j)
    return {"open": total, "jobs": matched,
            "note": f"searched: {', '.join(queries)}" if queries else ""}


def _workday_queries(ctx):
    prof = ctx.args._profile or {}
    qs = []
    for fam in ((prof.get("target") or {}).get("role_families") or []):
        qs += fam.get("titles") or []
    return list(dict.fromkeys(qs))[:8] or [""]


def ats_inhire(ctx, t):
    tok = t["token"]
    hdr = {"X-Tenant": tok}
    r, d = ctx.http.get_json("https://api.inhire.app/job-posts/public/pages", headers=hdr)
    if d is None:
        return {"error": r.blocked or r.error or f"HTTP {r.status}"}
    jobs = d.get("jobsPage") or []
    jobs = [x for x in jobs if (x.get("status") or "published").lower() not in ("closed", "canceled", "draft")]
    matched = []
    for it in jobs:
        title = it.get("displayName") or it.get("name") or ""
        if not ctx.matcher.match(title):
            continue
        jid = it.get("jobId")
        loc = it.get("location") or ""
        j = _base(t, "inhire", jid, title=title,
                  url=f"https://{tok}.inhire.app/vagas/{jid}/{slugify(title, 120)}",
                  location=loc or None, country=norm_country(loc),
                  work_model=wm_from_enum(it.get("workplaceType")) or infer_work_model(it.get("workplaceType"), loc))
        j["apply_url"] = j["url"]
        text = ""
        if not ctx.args.no_details and ctx.detail_ok(("inhire", tok)):
            r2, dd = ctx.http.get_json(f"https://api.inhire.app/job-posts/public/pages/{jid}", headers=hdr)
            if dd:
                text = html_to_text(dd.get("description") or dd.get("about"))
                j["posted"] = iso_date(dd.get("publishedAt") or dd.get("createdAt"))
                j["work_model"] = wm_from_enum(dd.get("workplaceType")) or j["work_model"]
                if dd.get("contractType"):
                    j["tags"].append(str(dd["contractType"]))
                if dd.get("salaryMin") or dd.get("salaryMax") or dd.get("salary"):
                    j["salary"] = salary(dd.get("salaryCurrency"), dd.get("salaryMin"), dd.get("salaryMax"),
                                         None, str(dd.get("salary") or "") or None)
        write_jd(ctx.ws, j, text)
        matched.append(j)
    return {"open": len(jobs), "jobs": matched}


def next_data(text):
    m = re.search(r'(?s)<script id="__NEXT_DATA__"[^>]*>(.*?)</script>', text or "")
    if not m:
        return None
    try:
        return json.loads(m.group(1))
    except Exception:
        return None


def ats_gupy(ctx, t):
    tok = t["token"]
    r = ctx.http.request(f"https://{tok}.gupy.io/", expect="html", min_bytes=2000)
    nd = next_data(r.text) if r.ok else None
    if nd is None:
        return {"error": r.blocked or r.error or (f"HTTP {r.status}" if r.status != 200 else "no __NEXT_DATA__ "
                                                  "(Gupy page format changed?)")}
    pp = (nd.get("props") or {}).get("pageProps") or {}
    jobs = pp.get("jobs") or []
    matched = []
    for it in jobs:
        title = it.get("title") or it.get("name") or ""
        if not ctx.matcher.match(title):
            continue
        jid = it.get("id")
        wp = it.get("workplace") if isinstance(it.get("workplace"), dict) else {}
        addr = wp.get("address") if isinstance(wp.get("address"), dict) else {}
        loc = ", ".join(x for x in (addr.get("city") or it.get("city"), addr.get("state") or it.get("state"),
                                    addr.get("country")) if x)
        wm = wm_from_enum(wp.get("workplaceType") or it.get("workplaceType")) or infer_work_model(
            str(wp.get("workplaceType") or it.get("workplaceType") or ""), loc)
        url = f"https://{tok}.gupy.io/jobs/{jid}"
        j = _base(t, "gupy", jid, title=title, url=url, apply_url=url, location=loc or None,
                  country=norm_country(addr.get("country")) or infer_country(loc), work_model=wm,
                  posted=iso_date(it.get("publishedAt") or it.get("publishedDate")),
                  tags=[it.get("department"), it.get("type")])
        text = ""
        if not ctx.args.no_details and ctx.detail_ok(("gupy", tok)):
            r2 = ctx.http.request(url, expect="html", min_bytes=2000)
            nd2 = next_data(r2.text) if r2.ok else None
            job = (((nd2 or {}).get("props") or {}).get("pageProps") or {}).get("job") or {}
            if job:
                parts = [("Description", job.get("description")), ("Responsibilities", job.get("responsibilities")),
                         ("Prerequisites", job.get("prerequisites")),
                         ("Additional information", job.get("additionalInformation"))]
                text = "\n\n".join(f"## {k}\n{html_to_text(v)}" for k, v in parts if v)
                j["posted"] = j["posted"] or iso_date(job.get("publishedAt"))
                wm2 = wm_from_enum(job.get("workplaceType"))
                if wm2:
                    j["work_model"] = wm2
                city = ", ".join(x for x in (job.get("addressCity"), job.get("addressState"),
                                             job.get("addressCountry")) if x)
                if city:
                    j["location"] = city
                j["country"] = norm_country(job.get("addressCountryShortName")) or j["country"]
        write_jd(ctx.ws, j, text)
        matched.append(j)
    return {"open": len(jobs), "jobs": matched}


COLLECTORS = {"greenhouse": ats_greenhouse, "lever": ats_lever, "ashby": ats_ashby,
              "smartrecruiters": ats_smartrecruiters, "workable": ats_workable, "recruitee": ats_recruitee,
              "teamtailor": ats_teamtailor, "workday": ats_workday, "inhire": ats_inhire, "gupy": ats_gupy}


# ============================================================================= discovery
_DISCOVER = [
    ("greenhouse", r"boards-api\.greenhouse\.io/v1/boards/([A-Za-z0-9_-]+)"),
    ("greenhouse", r"(?:job-)?boards(?:\.eu)?\.greenhouse\.io/embed/job_board(?:/js)?\?for=([A-Za-z0-9_-]+)"),
    ("greenhouse", r"(?:job-)?boards(?:\.eu)?\.greenhouse\.io/(?!embed\b)([A-Za-z0-9_-]+)"),
    ("lever", r"(?:jobs|api)\.(?:eu\.)?lever\.co/(?:v0/postings/)?([A-Za-z0-9_.-]+)"),
    ("ashby", r"(?:jobs\.ashbyhq\.com|api\.ashbyhq\.com/posting-api/job-board)/([A-Za-z0-9_.%-]+)"),
    ("workday", r"([a-z0-9-]+)\.(wd\d+)\.myworkdayjobs\.com/(?:wday/cxs/[a-z0-9-]+/)?(?:[a-z]{2}-[A-Z]{2}/)?([A-Za-z0-9_-]+)"),
    ("smartrecruiters", r"(?:jobs|careers)\.smartrecruiters\.com/([A-Za-z0-9_-]+)"),
    ("smartrecruiters", r"api\.smartrecruiters\.com/v1/companies/([A-Za-z0-9_-]+)"),
    ("workable", r"apply\.workable\.com/(?!api\b|j\b)([A-Za-z0-9_-]+)"),
    ("recruitee", r"([a-z0-9-]+)\.recruitee\.com"),
    ("teamtailor", r"([a-z0-9-]+)\.teamtailor\.com"),
    ("gupy", r"([a-z0-9-]+)\.gupy\.io"),
    ("inhire", r"([a-z0-9-]+)\.inhire\.app"),
    # recognised but without a collector here (sources.md says how to handle them)
    ("breezy", r"([a-z0-9-]+)\.breezy\.hr"),
    ("bamboohr", r"([a-z0-9-]+)\.bamboohr\.com"),
    ("eightfold", r"([a-z0-9-]+)\.eightfold\.ai"),
    ("oracle-hcm", r"([a-z0-9-]+)\.(?:fa\.)?[a-z0-9.-]*oraclecloud\.com/hcmUI/CandidateExperience"),
    ("cornerstone", r"([a-z0-9-]+)\.csod\.com"),
    ("solides", r"([a-z0-9-]+)\.vagas\.solides\.com\.br"),
    ("quickin", r"jobs\.quickin\.io/([A-Za-z0-9_-]+)"),
]
_NOT_TOKENS = {"www", "api", "portal", "app", "embed", "jobs", "careers", "boards", "static", "assets", "cdn",
               "employability-portal", "login", "help", "support", "blog", "v0", "v1", "postings", "js",
               "job_board", "privacy", "favicon.ico", "images", "img"}


def find_ats(text):
    found = {}
    for ats, rx in _DISCOVER:
        for m in re.finditer(rx, text or "", re.I if ats not in ("workday",) else 0):
            if ats == "workday":
                token = f"{m.group(1)}.{m.group(2)}/{m.group(3)}"
                if m.group(3).lower() in ("wday", "en-us"):
                    continue
            else:
                token = m.group(1).strip(".")
                if token.lower() in _NOT_TOKENS:
                    continue
            found.setdefault((ats, token), m.group(0))
    return found


def probe_token(http, ats, token):
    """(open_count, board_name|None) when the token answers with a board, else (None, reason)."""
    try:
        if ats == "greenhouse":
            r, d = http.get_json(f"https://boards-api.greenhouse.io/v1/boards/{token}")
            if not d:
                return None, r.blocked or f"HTTP {r.status}"
            r2, d2 = http.get_json(f"https://boards-api.greenhouse.io/v1/boards/{token}/jobs")
            return (d2 or {}).get("meta", {}).get("total"), d.get("name")
        if ats == "lever":
            r, d = http.get_json(f"https://api.lever.co/v0/postings/{token}?mode=json")
            if not isinstance(d, list):
                r, d = http.get_json(f"https://api.eu.lever.co/v0/postings/{token}?mode=json")
            return (len(d), None) if isinstance(d, list) else (None, r.blocked or f"HTTP {r.status}")
        if ats == "ashby":
            r, d = http.get_json(f"https://api.ashbyhq.com/posting-api/job-board/{urllib.parse.quote(token)}")
            return (len(d.get("jobs") or []), None) if d else (None, r.blocked or f"HTTP {r.status}")
        if ats == "smartrecruiters":
            r, d = http.get_json(f"https://api.smartrecruiters.com/v1/companies/{token}/postings?limit=1")
            if not d or not d.get("totalFound"):
                return None, "0 postings (SmartRecruiters answers 200 for any id)"
            return d.get("totalFound"), ((d.get("content") or [{}])[0].get("company") or {}).get("name")
        if ats == "workable":
            r, d = http.get_json(f"https://apply.workable.com/api/v1/widget/accounts/{token}")
            return (len(d.get("jobs") or []), d.get("name")) if d else (None, r.blocked or f"HTTP {r.status}")
        if ats == "recruitee":
            r, d = http.get_json(f"https://{token}.recruitee.com/api/offers/")
            return (len(d.get("offers") or []), None) if d else (None, r.blocked or f"HTTP {r.status}")
        if ats == "inhire":
            r, d = http.get_json("https://api.inhire.app/job-posts/public/pages", headers={"X-Tenant": token})
            return (len(d.get("jobsPage") or []), None) if d and d.get("jobsPage") is not None \
                else (None, r.blocked or f"HTTP {r.status}")
        if ats == "gupy":
            r = http.request(f"https://{token}.gupy.io/", expect="html", min_bytes=2000)
            nd = next_data(r.text) if r.ok else None
            pp = ((nd or {}).get("props") or {}).get("pageProps") or {}
            return (len(pp.get("jobs") or []), None) if "jobs" in pp else (None, r.blocked or f"HTTP {r.status}")
        if ats == "teamtailor":
            site = token if "." in token else f"{token}.teamtailor.com"
            r = http.request(f"https://{site}/jobs.rss", expect="xml")
            return (len(_xml_items(r.text)), None) if r.ok else (None, r.blocked or f"HTTP {r.status}")
        if ats == "workday":
            m = re.match(r"^([\w-]+)\.(wd\d+)/([\w-]+)$", token)
            host = f"{m.group(1)}.{m.group(2)}.myworkdayjobs.com"
            http.host_interval[host] = 2.2
            r, d = http.get_json(f"https://{host}/wday/cxs/{m.group(1)}/{m.group(3)}/jobs", method="POST",
                                 data={"appliedFacets": {}, "limit": 1, "offset": 0, "searchText": ""})
            return (d.get("total"), None) if d else (None, r.blocked or f"HTTP {r.status}")
    except Exception as e:
        return None, f"probe error: {e!r}"
    return None, "no collector for this ATS (see references/sources.md)"


def slug_variants(name, url=None):
    words = slugify(name or "", 40).split("-")
    while len(words) > 1 and words[-1] in ("s", "a", "sa", "inc", "ltda", "llc", "ltd", "gmbh", "corp", "co", "me"):
        words.pop()
    base = "-".join(words)
    out = [base.replace("-", ""), base, words[0]]
    for suf in ("inc", "hq", "careers", "jobs", "carreiras", "tech"):
        out.append(base.replace("-", "") + suf)
    if url:
        host = urllib.parse.urlparse(url if "//" in url else "https://" + url).netloc.lower()
        host = re.sub(r"^(www|careers|jobs|carreiras|vagas)\.", "", host)
        out += [host.split(".")[0], host]
    return [s for s in dict.fromkeys(out) if s and s != "x"]


def run_discover(args, ws):
    http = Http(ws, "discover", Budget(args.budget_min), interval=1.0, max_tries=2, base_wait=10,
                refresh=args.refresh)
    url, name = args.discover, args.name
    cands = {}
    if url:
        r = http.request(url, expect="html", min_bytes=500)
        print(f"GET {url} -> HTTP {r.status}, final {r.url}, {len(r.text)} bytes"
              + (f", BLOCKED: {r.blocked}" if r.blocked else ""))
        if r.blocked:
            print("  Blocked: do not bypass. Open it in the user's browser or use Scrapling `fetch` "
                  "(never stealth) and grep the HTML for the patterns in references/sources.md.")
        cands.update(find_ats((r.url or "") + "\n" + (r.text or "")))
        if not cands and r.ok and re.search(r"<div id=\"(root|__next|app)\"", r.text or ""):
            print("  Looks like a JS app (SPA): try Scrapling `fetch` with XHR capture to see which API it calls.")
    probe_names = []
    if args.probe_slugs or (not cands and name):
        probe_names = slug_variants(name or args.probe_slugs or "", url)
    results = []
    for (ats, token), ev in cands.items():
        n, info = probe_token(http, ats, token)
        results.append((ats, token, n, info, f"found in page: {ev[:80]}"))
    if probe_names:
        print(f"probing slugs: {', '.join(probe_names[:12])}")
        for s in probe_names[:12]:
            for ats in ("greenhouse", "lever", "ashby", "workable", "recruitee", "inhire", "gupy"):
                if http.budget.expired():
                    break
                n, info = probe_token(http, ats, s)
                if n is not None and n > 0:
                    results.append((ats, s, n, info, "slug probe"))
    if not results:
        print("No ATS found. Next: Scrapling fetch with XHR capture; the 'Apply' link of an aggregator; "
              "WebSearch '<company> greenhouse OR lever OR ashby' (counts against the shared quota).")
        return 1
    print("\nCandidates (verify the board really is this company: homonyms exist, e.g. two 'Neon's):")
    snippet = []
    for ats, token, n, info, how in results:
        ok = n is not None
        print(f"  [{'ok' if ok else '--'}] {ats:15} {token:30} open={n} "
              f"{'board name=' + str(info) if ok and info else ('' if ok else info)}  ({how})")
        if ok:
            snippet.append(f"  - {{ name: \"{name or info or token}\", ats: {ats}, token: \"{token}\""
                           + (f", careers_url: \"{url}\"" if url else "") + " }")
    if snippet:
        print("\nAdd to data/targets.yaml under `companies:`\n" + "\n".join(snippet))
        if args.write:
            tp = os.path.join(ws, "data", "targets.yaml")
            existing = load_yaml_or_json(tp) if os.path.exists(tp) else None
            if existing is not None and set(existing.keys()) - {"companies"}:
                print(f"--write skipped: {tp} has keys besides `companies`; paste the lines by hand.")
            else:
                prev = open(tp, encoding="utf-8").read() if os.path.exists(tp) else "companies:\n"
                if not prev.endswith("\n"):
                    prev += "\n"
                write_text(tp, prev + snippet[0] + "\n")
                print(f"appended the first candidate to {tp}")
    return 0


# ============================================================================= main
def load_targets(ws, path):
    p = path if os.path.isabs(path) else os.path.join(ws, path)
    data = load_yaml_or_json(p)
    if data is None:
        sys.exit(f"targets file not found: {p} (contract 3.1: companies: [ {{name, ats, token}} ])")
    comps = data.get("companies") if isinstance(data, dict) else data
    return [c for c in comps or [] if isinstance(c, dict) and c.get("ats") and c.get("token")]


def main(argv=None):
    utf8_stdout()
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--ws", default=".", help="candidate workspace (default: cwd)")
    ap.add_argument("--profile", help="profile path (default <ws>/profile.yaml)")
    ap.add_argument("--targets", default="data/targets.yaml", help="targets file, relative to --ws")
    ap.add_argument("--only", help="comma list of company names or tokens to run")
    ap.add_argument("--ats", help="comma list of ATS families to run")
    ap.add_argument("--all-titles", action="store_true", help="keep every posting (no title filter)")
    ap.add_argument("--no-details", action="store_true", help="skip per-job detail calls (less text/salary)")
    ap.add_argument("--max-details", type=int, default=None, help="cap detail calls per company")
    ap.add_argument("--max-pages", type=int, default=5, help="pages for paginated ATS (SR, Workday, Teamtailor)")
    ap.add_argument("--workday-query", action="append", help="Workday searchText (repeatable); default = titles")
    ap.add_argument("--budget-min", type=float, default=0, help="stop after N minutes (0 = no limit)")
    ap.add_argument("--interval", type=float, default=0.8, help="seconds between calls to the same host")
    ap.add_argument("--max-per-host", type=int, default=0, help="hard cap of network calls per host (tests)")
    ap.add_argument("--refresh", action="store_true", help="ignore today's raw cache (fetch again)")
    ap.add_argument("--offline", action="store_true", help="parse only what is in today's raw cache (no network)")
    ap.add_argument("--discover", metavar="CAREERS_URL", help="find the ATS + token behind a careers page")
    ap.add_argument("--name", help="company name for --discover / slug probing")
    ap.add_argument("--probe-slugs", metavar="NAME", help="probe slug variants of NAME on the main ATSs")
    ap.add_argument("--write", action="store_true", help="with --discover: append the first hit to targets.yaml")
    args = ap.parse_args(argv)
    ws = os.path.abspath(args.ws)

    if args.discover or args.probe_slugs:
        return run_discover(args, ws)

    profile = load_profile(ws, args.profile)
    args._profile = profile
    matcher = TitleMatcher(profile, match_all=args.all_titles)
    targets = load_targets(ws, args.targets)
    if args.only:
        want = {slugify(x) for x in args.only.split(",")}
        targets = [t for t in targets if slugify(t.get("name")) in want or slugify(t.get("token")) in want]
    if args.ats:
        fams = {x.strip().lower() for x in args.ats.split(",")}
        targets = [t for t in targets if str(t["ats"]).lower() in fams]
    budget = Budget(args.budget_min)
    http = Http(ws, "ats", budget, interval=args.interval, refresh=args.refresh, max_per_host=args.max_per_host,
                offline=args.offline)
    ctx = Ctx(ws, http, matcher, args)
    print(f"{len(targets)} targets; title filter: "
          f"{'off' if matcher.match_all else f'{len(matcher.families)} titles + {len(matcher.inc)} regex'}")
    done = 0
    for n, t in enumerate(targets):
        ats = str(t["ats"]).lower()
        t["token"] = str(t["token"]).strip()
        out = ctx.out(ats) if ats in COLLECTORS else ctx.out("ats-other")
        label = t.get("name") or t["token"]
        if budget.expired():
            for rest in targets[n:]:
                ctx.out(str(rest["ats"]).lower() if str(rest["ats"]).lower() in COLLECTORS else "ats-other").gap(
                    f"{rest.get('name') or rest['token']} ({rest['ats']}): not reached (budget)")
            print(f"budget reached after {n}/{len(targets)} targets")
            break
        if ats not in COLLECTORS:
            out.company({"company": label, "ats": ats, "token": t["token"], "open": None, "matched": 0,
                         "note": "no collector for this ATS: see references/sources.md (manual or sweep)"})
            out.gap(f"{label} ({ats}): no collector")
            continue
        out.drop_prefix(safe_id(ATS_PREFIX[ats], slugify(t["token"], 40)) + "-")
        try:
            res = COLLECTORS[ats](ctx, t)
        except Exception as e:  # keep going; one broken board must not stop the run
            res = {"error": f"parser error: {e.__class__.__name__}: {e}"}
        if res.get("error"):
            blocked = re.search(r"throttl|403|challenge|login|blocked|skipped", res["error"])
            note = ("blocked: " if blocked else "error: ") + res["error"]
            out.company({"company": label, "ats": ats, "token": t["token"], "open": None, "matched": 0,
                         "note": note})
            out.gap(f"{label} ({ats}/{t['token']}): {note}")
            print(f"[{n + 1}/{len(targets)}] {label} ({ats}): {note}")
        else:
            for j in res["jobs"]:
                out.add(j)
            note = res.get("note") or ""
            if res.get("company_name") and slugify(res["company_name"]) != slugify(label):
                note = (note + f"; board name: {res['company_name']}").strip("; ")
            out.company({"company": label, "ats": ats, "token": t["token"], "open": res.get("open"),
                         "matched": len(res["jobs"]), "note": note})
            out.not_covered = [x for x in out.not_covered if not x.startswith(f"{label} ({ats}")]
            print(f"[{n + 1}/{len(targets)}] {label} ({ats}): open={res.get('open')} matched={len(res['jobs'])}")
            done += 1
        out.save()
    for o in ctx.outs.values():
        print("wrote", os.path.relpath(o.save(), ws), f"({len(o.jobs)} jobs)")
    print(f"network calls={http.stats['net']} cache hits={http.stats['cache']} blocked={http.stats['blocked']}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
