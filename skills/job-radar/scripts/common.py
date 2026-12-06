#!/usr/bin/env python3
"""Shared helpers for the job-radar scripts (standard library only, YAML optional).

Import from any script in this folder:

    import os, sys
    sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
    from common import load_profile, read_json, write_json, make_job_id, utf8_stdout

What is here:
  utf8_stdout()                       force UTF-8 on stdout/stderr (Windows consoles)
  load_profile(ws)                    <ws>/profile.yaml (PyYAML) -> fallback <ws>/profile.json -> exit with a hint
  pget(profile, "a.b.c", default)     safe nested get
  read_json(path, default) / write_json(path, data) / write_text(path, text)   (writes are atomic: .tmp + os.replace)
  norm(s) / slugify(s) / company_key(name) / title_key(title, extra_noise)    name normalization
  make_job_id(prefix, company, native_id) / url_id(url) / norm_url(url)        stable ids
  parse_date(s) / today_date(arg)     dates (today defaults to the real current date)
  jobs_files(ws) / fit_files(ws) / company_files(ws)                            workspace globs

Aliases kept for other writers: force_utf8_stdout, load_json, save_json, atomic_write_json, job_id, slug.
"""
import glob
import hashlib
import json
import os
import re
import sys
import unicodedata
from datetime import date, datetime

SCHEMA_VERSION = 1


# ------------------------------------------------------------------ console
def utf8_stdout():
    for s in (sys.stdout, sys.stderr):
        try:
            s.reconfigure(encoding="utf-8", errors="replace")
        except Exception:
            pass


force_utf8_stdout = utf8_stdout


def die(msg, code=2):
    print("error: " + msg, file=sys.stderr)
    sys.exit(code)


# ------------------------------------------------------------------ files
def read_json(path, default=None):
    if not os.path.exists(path):
        return default
    with open(path, encoding="utf-8") as f:
        return json.load(f)


def write_text(path, text):
    d = os.path.dirname(os.path.abspath(path))
    os.makedirs(d, exist_ok=True)
    tmp = path + ".tmp"
    with open(tmp, "w", encoding="utf-8", newline="\n") as f:
        f.write(text)
    os.replace(tmp, path)


def write_json(path, data, indent=2):
    write_text(path, json.dumps(data, ensure_ascii=False, indent=indent) + "\n")


load_json = read_json
save_json = write_json
atomic_write_json = write_json


def _plain(o):
    """YAML gives date/datetime objects; the rest of the pipeline wants JSON-safe values."""
    if isinstance(o, dict):
        return {str(k): _plain(v) for k, v in o.items()}
    if isinstance(o, list):
        return [_plain(v) for v in o]
    if isinstance(o, (date, datetime)):
        return o.isoformat()
    return o


def load_profile(ws):
    """Return the candidate profile as a plain dict.

    Order: <ws>/profile.yaml with PyYAML; if PyYAML is missing, <ws>/profile.json; else exit with
    `pip install pyyaml`. A profile.json older than profile.yaml is used with a warning.
    """
    y, j = os.path.join(ws, "profile.yaml"), os.path.join(ws, "profile.json")
    if os.path.exists(y):
        try:
            import yaml  # type: ignore
        except ImportError:
            yaml = None
        if yaml is not None:
            with open(y, encoding="utf-8") as f:
                prof = yaml.safe_load(f) or {}
            return _plain(prof)
        if os.path.exists(j):
            if os.path.getmtime(j) < os.path.getmtime(y):
                print("warning: PyYAML missing and profile.json is older than profile.yaml; "
                      "using profile.json (pip install pyyaml to read the yaml)", file=sys.stderr)
            return _plain(read_json(j, {}))
        die("profile.yaml found but PyYAML is not installed: pip install pyyaml "
            "(or save a profile.json copy next to it)")
    if os.path.exists(j):
        return _plain(read_json(j, {}))
    die(f"no profile.yaml or profile.json in {ws}")


def pget(d, path, default=None):
    cur = d
    for part in path.split("."):
        if not isinstance(cur, dict) or part not in cur or cur[part] is None:
            return default
        cur = cur[part]
    return cur


# ------------------------------------------------------------------ names
def norm(s):
    """lowercase, accents stripped, punctuation -> space (keeps & . + #)."""
    s = unicodedata.normalize("NFKD", str(s or "")).encode("ascii", "ignore").decode().lower()
    return re.sub(r"\s+", " ", re.sub(r"[^a-z0-9&.+# ]", " ", s)).strip()


def slugify(s):
    return re.sub(r"[^a-z0-9]+", "-", norm(s)).strip("-")


slug = slugify

# corporate suffixes and country words that do not identify a company
CORP_WORDS = ["inc", "ltd", "ltda", "llc", "plc", "gmbh", "ag", "bv", "b.v", "sa", "s.a", "s a", "sas", "srl", "spa",
              "corp", "corporation", "company", "co", "group", "grupo", "holding", "holdings", "technologies",
              "technology", "tecnologia", "labs", "brasil", "brazil", "do brasil", "international", "global"]


def company_key(name, extra_words=None):
    """Stable key for a company: normalized, corporate suffixes removed, slug form."""
    n = norm(name).replace(".", " ")
    words = CORP_WORDS + [norm(w) for w in (extra_words or [])]
    rx = r"\b(" + "|".join(re.escape(w).replace(r"\ ", r"\s+") for w in sorted(words, key=len, reverse=True)) + r")\b"
    s = re.sub(r"\s+", " ", re.sub(rx, " ", n)).strip()
    return slugify(s or n)


TITLE_NOISE = ["job", "vaga", "remote", "remoto", "remota", "hybrid", "hibrido", "hibrida", "onsite", "on site",
               "presencial", "full time", "fulltime", "brazil", "brasil", "latam", "latin america", "worldwide",
               "anywhere", "afirmativa", "affirmative", "pcd", "pwd", "only", "applicants", "m f d", "f m d", "h f"]


def title_key(title, extra_noise=None):
    """Title for dedupe: noise words (remote, country, affirmative-action tags...) and long numbers removed."""
    t = norm(title).replace("/", " ")
    words = TITLE_NOISE + [norm(w) for w in (extra_noise or [])]
    rx = r"\b(" + "|".join(re.escape(w).replace(r"\ ", r"\s+") for w in sorted(words, key=len, reverse=True)) + r")\b"
    t = re.sub(rx, " ", t)
    t = re.sub(r"\b\d{3,}\b", " ", t)
    t = re.sub(r"[^a-z0-9+# ]", " ", t)
    return re.sub(r"\s+", " ", t).strip()


# ------------------------------------------------------------------ ids and urls
def make_job_id(prefix, company, native_id):
    """<src-prefix>-<company-slug>-<native id>; LinkedIn: make_job_id('li', None, id) -> 'li-<id>'."""
    nid = re.sub(r"[^A-Za-z0-9_.-]+", "-", str(native_id)).strip("-")
    if not company:
        return f"{prefix}-{nid}"
    return f"{prefix}-{slugify(company)}-{nid}"


job_id = make_job_id


def url_id(url):
    """Fallback id for postings without a native id."""
    return "x-" + hashlib.md5(str(url or "").encode("utf-8")).hexdigest()[:10]


def norm_url(u):
    """Dedupe form of a URL: no fragment, no utm_* params, no trailing slash, lowercase host.
    The query string stays: on many ATS it is what identifies the posting (?gh_jid=..., ?jobId=...)."""
    u = str(u or "").strip()
    if not u:
        return ""
    u = re.sub(r"#.*$", "", u)
    if "?" in u:
        base, q = u.split("?", 1)
        parts = [p for p in q.split("&") if p and not p.lower().startswith("utm_")]
        u = base + ("?" + "&".join(parts) if parts else "")
    u = re.sub(r"^(https?://)([^/]+)", lambda m: m.group(1).lower() + m.group(2).lower(), u)
    u = re.sub(r"^http://", "https://", u)
    return u.rstrip("/")


# ------------------------------------------------------------------ dates
def parse_date(s):
    m = re.match(r"(\d{4})-(\d{2})-(\d{2})", str(s or ""))
    if not m:
        return None
    try:
        return date(int(m.group(1)), int(m.group(2)), int(m.group(3)))
    except ValueError:
        return None


def today_date(arg=None):
    """--today YYYY-MM-DD, else the real current date."""
    if arg:
        d = parse_date(arg)
        if not d:
            die(f"bad --today value: {arg} (expected YYYY-MM-DD)")
        return d
    return date.today()


def now_iso():
    return datetime.now().astimezone().replace(microsecond=0).isoformat()


# ------------------------------------------------------------------ workspace
def jobs_files(ws):
    return sorted(glob.glob(os.path.join(ws, "data", "jobs", "*.json")))


def fit_files(ws):
    return sorted(glob.glob(os.path.join(ws, "data", "fit", "*.json")))


def company_files(ws):
    return sorted(glob.glob(os.path.join(ws, "data", "companies", "*.json")))


def batch_files(ws):
    return sorted(glob.glob(os.path.join(ws, "data", "batches", "batch-*.json")))


def jobs_file_path(ws, source, day=None):
    d = (day or date.today()).strftime("%Y%m%d")
    return os.path.join(ws, "data", "jobs", f"{slugify(source)}-{d}.json")


def ws_arg(p):
    ws = os.path.abspath(p)
    if not os.path.isdir(ws):
        die(f"workspace not found: {p}")
    return ws
