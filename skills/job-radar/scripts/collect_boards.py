#!/usr/bin/env python3
"""Collect postings from public job boards and aggregators into the job-radar jobs file.

Boards (names for --boards and profile.search.boards):
  himalayas  Himalayas search API, country filter is real                     (worth)
  hn         Hacker News "Who is hiring?" of the current month (Algolia API)  (sometimes)
  remotive   Remotive API, ONE call per run (small, delayed sample)          (not worth for volume)
  wwr        We Work Remotely RSS (back-end, full-stack, devops)            (sometimes)
  gupy       Gupy portal search (__NEXT_DATA__), Brazil                      (sometimes)
  getonbrd   Get on Board API, LATAM                                         (sometimes)
  getro      Getro VC portfolio boards: only with --getro <collection id>    (sometimes)
  consider   Consider VC portfolio boards: only with --consider <board host> (worth)

Usage:
  python collect_boards.py --ws <ws>                                   # profile.search.boards
  python collect_boards.py --ws <ws> --boards himalayas,hn --max-pages 2 --budget-min 10
  python collect_boards.py --ws <ws> --boards getro --getro 299,8672
  python collect_boards.py --ws <ws> --boards consider --consider jobs.example-vc.com

Search terms: profile.search.terms[].q (else role_families titles). Country: profile.location.country.
Titles are filtered with the profile; coverage keeps seen/matched counts per board.
Output: data/jobs/<board>-<YYYYMMDD>.json, data/jd/<id>.md, raw in data/raw/<board>/<YYYYMMDD>/.
Terms of use (references/sources.md): personal use; keep the link to the original posting and credit the
board; never republish Remotive/RemoteOK/Jobicy data on another job board. Aggregator postings must be
confirmed on the company's own ATS before applying.
"""
import argparse
import datetime as _dt
import json
import os
import re
import sys
import urllib.parse

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from collect_ats import (COUNTRY_NAMES, Budget, Http, JobsOut, TitleMatcher, _xml_items, _xml_tag,  # noqa: E402
                         clean, find_ats, html_to_text, infer_country, infer_work_model, iso_date, load_profile,
                         make_job, next_data, norm_country, period_from_text, safe_id, salary, salary_from_text, slugify,
                         utf8_stdout,
                         write_jd, wm_from_enum)

VERDICT = {"himalayas": "worth", "hn": "sometimes", "remotive": "not_worth", "wwr": "sometimes",
           "gupy": "sometimes", "getonbrd": "sometimes", "getro": "sometimes", "consider": "worth"}
LABEL = {"himalayas": "Himalayas", "hn": "HN Who is hiring", "remotive": "Remotive", "wwr": "We Work Remotely",
         "gupy": "Gupy portal", "getonbrd": "Get on Board", "getro": "Getro", "consider": "Consider"}
FILE_KEY = {"gupy": "gupy-portal"}   # collect_ats.py already writes gupy-<date>.json (company pages)
WWR_CATEGORIES = ["remote-back-end-programming-jobs", "remote-full-stack-programming-jobs",
                  "remote-devops-sysadmin-jobs"]


class Board:
    def __init__(self, key, ws, http, matcher, args, profile):
        self.key, self.ws, self.http, self.matcher, self.args, self.profile = key, ws, http, matcher, args, profile
        self.out = JobsOut(ws, FILE_KEY.get(key, key), LABEL[key])
        self.out.sources, self.out.not_covered = {}, []
        self.seen = self.matched = 0
        self.status = "ok"
        self.notes = []

    def keep(self, title):
        self.seen += 1
        ok = self.matcher.match(title)
        self.matched += bool(ok)
        return ok

    def fail(self, r, what):
        reason = r.blocked or r.error or f"HTTP {r.status}"
        self.status = ("blocked: " if r.blocked or r.status in (403, 429, 999) else "error: ") + reason
        self.notes.append(f"{what}: {reason}")
        return None

    def add(self, job, text, complete=None, header=None):
        write_jd(self.ws, job, text, header, complete)
        self.out.add(job)

    def finish(self, url, extra_note=""):
        verdict = "blocked" if self.status.startswith("blocked") else VERDICT[self.key]
        note = f"seen {self.seen}, matched {self.matched}; {self.status}"
        if extra_note:
            note += f"; {extra_note}"
        if self.notes:
            note += "; " + " | ".join(self.notes[:3])
        self.out.source({"source": LABEL[self.key], "url": url, "verdict": verdict, "note": note})
        if self.status != "ok":
            self.out.gap(f"{LABEL[self.key]}: {self.status}")
        return self.out.save()


def terms_of(profile, args):
    if args.terms:
        return [t.strip() for t in args.terms.split(",") if t.strip()]
    s = (profile.get("search") or {}).get("terms") or []
    qs = [t.get("q") if isinstance(t, dict) else str(t) for t in s]
    if not qs:
        for fam in ((profile.get("target") or {}).get("role_families") or []):
            qs += fam.get("search_terms") or fam.get("titles") or []
    return [q for q in dict.fromkeys(qs) if q][: args.max_terms]


def country_of(profile, args):
    c = (args.country or (profile.get("location") or {}).get("country") or "").strip()
    return norm_country(c) or None


# ----------------------------------------------------------------------------- boards
def b_himalayas(b):
    cc = country_of(b.profile, b.args)
    cname = COUNTRY_NAMES.get(cc) if cc else None
    base = "https://himalayas.app/jobs/api/search"
    for q in terms_of(b.profile, b.args):
        for page in range(1, b.args.max_pages + 1):
            if b.http.budget.expired():
                b.status = "budget"
                return base
            params = {"q": q, "page": page}
            if cname:
                params["country"] = cname
            r, d = b.http.get_json(base + "?" + urllib.parse.urlencode(params))
            if d is None:
                b.fail(r, q)
                return base
            jobs = d.get("jobs") or []
            for it in jobs:
                title = it.get("title") or ""
                if not b.keep(title):
                    continue
                restr = it.get("locationRestrictions") or []
                names = [x if isinstance(x, str) else (x.get("name") or x.get("alpha2") or "") for x in restr]
                restr_txt = ", ".join(names) or None
                short = restr_txt
                if len(names) > 4:
                    mine = [n for n in names if cname and n.lower() == cname.lower()]
                    short = f"{len(names)} countries" + (f" incl. {mine[0]}" if mine else f" (not {cname})"
                                                         if cname else "")
                guid = it.get("guid") or it.get("applicationLink") or title
                native = re.sub(r"\W+", "-", str(guid).rstrip("/").rsplit("/", 1)[-1])[:60]
                per = (it.get("salaryPeriod") or it.get("salary_period") or "")
                j = make_job(id=f"hm-{slugify(it.get('companySlug') or it.get('companyName'), 30)}-{native}",
                             source="Himalayas", url=it.get("guid") or it.get("applicationLink"),
                             apply_url=it.get("applicationLink"), title=title, company=it.get("companyName"),
                             company_slug=it.get("companySlug"),
                             location=("Remote - " + short) if short else "Remote",
                             country=norm_country(restr[0]) if len(restr) == 1 and isinstance(restr[0], str) else None,
                             work_model="remote", eligible_regions=restr_txt,
                             salary=salary(it.get("currency"), it.get("minSalary"), it.get("maxSalary"),
                                           period_from_text(per) or ("year" if per == "" and (it.get("minSalary") or 0)
                                                                     >= 20000 else None))
                             if (it.get("minSalary") or it.get("maxSalary")) else None,
                             posted=iso_date(it.get("pubDate")),
                             tags=list(it.get("seniority") or []) + [it.get("employmentType")])
                b.add(j, html_to_text(it.get("description")) or it.get("excerpt") or "",
                      header={"timezones": ", ".join(map(str, it.get("timezoneRestrictions") or []))})
            if len(jobs) < 20:
                break
    return base


def _hn_thread(b):
    r, d = b.http.get_json("https://hn.algolia.com/api/v1/search_by_date?tags=story,author_whoishiring&hitsPerPage=6")
    if d is None:
        return b.fail(r, "thread list")
    for h in d.get("hits") or []:
        if re.search(r"who is hiring", h.get("title") or "", re.I):
            return h
    b.status = "error: no 'Who is hiring?' thread found"
    return None


def b_hn(b):
    h = _hn_thread(b)
    if not h:
        return "https://news.ycombinator.com/submitted?id=whoishiring"
    sid = h.get("objectID") or h.get("story_id")
    url = f"https://news.ycombinator.com/item?id={sid}"
    r, d = b.http.get_json(f"https://hn.algolia.com/api/v1/items/{sid}")
    if d is None:
        b.fail(r, "thread items")
        return url
    month = iso_date(h.get("created_at"))
    req = re.compile(b.args.hn_require, re.I) if b.args.hn_require else None
    for c in d.get("children") or []:
        raw = c.get("text") or ""
        if not raw:
            continue
        text = html_to_text(raw)
        first = text.split("\n", 1)[0][:300]
        parts = [p.strip() for p in first.split("|")]
        # titles live in the first line ("Company | Role | Location | REMOTE"); roles may be listed below it
        b.seen += 1
        if not any(b.matcher.match(p) for p in parts + text.split("\n")[1:8]):
            continue
        if req and not req.search(text):
            continue
        b.matched += 1
        m = re.search(r'href="([^"]+)"', raw)
        link = html_to_text(m.group(1)) if m else None
        wm = infer_work_model(first)
        sm = re.search(r"(?:US)?\$\s?\d[\d,.]*\s?[kK]?\s?(?:-|–|to)\s?\$?\s?\d[\d,.]*\s?[kK]?", first)
        role_rx = re.compile(r"engineer|developer|architect|lead|manager|scientist|advocate|devrel|sre|"
                             r"devops|designer|analyst|head of|director|cto|staff|principal|roles|positions", re.I)
        title = next((p for p in parts[1:] if b.matcher.match(p)), None) or \
            next((p for p in parts[1:] if role_rx.search(p)), None) or "(see post)"
        j = make_job(id=f"hn-{c.get('id')}", source="HN Who is hiring",
                     url=f"https://news.ycombinator.com/item?id={c.get('id')}",
                     apply_url=link, title=title[:160], company=parts[0][:80] if parts else None,
                     company_slug=slugify(parts[0]) if parts else None, location=first[:200],
                     country=infer_country(first), work_model=wm, posted=iso_date(c.get("created_at")) or month,
                     salary=salary_from_text(sm.group(0)) if sm else None,
                     eligible_regions=None, tags=["hn"])
        b.add(j, text, complete=True, header={"thread": url})
    return url


def b_remotive(b):
    url = "https://remotive.com/api/remote-jobs?category=software-dev"
    r, d = b.http.get_json(url)   # one call per run: their API asks for few requests a day
    if d is None:
        b.fail(r, "api")
        return url
    for it in d.get("jobs") or []:
        title = it.get("title") or ""
        if not b.keep(title):
            continue
        loc = it.get("candidate_required_location") or ""
        j = make_job(id=f"rm-{it.get('id')}", source="Remotive", url=it.get("url"), apply_url=it.get("url"),
                     title=title, company=it.get("company_name"), company_slug=slugify(it.get("company_name")),
                     location=f"Remote - {loc}" if loc else "Remote", country=infer_country(loc),
                     work_model="remote", eligible_regions=loc or None,
                     salary=salary(text=it.get("salary")) if it.get("salary") else None,
                     posted=iso_date(it.get("publication_date")), tags=[it.get("job_type")] + list(it.get("tags") or [])[:5])
        b.add(j, html_to_text(it.get("description")), header={"credit": "Remotive (do not republish)"})
    return url


def b_wwr(b):
    cats = [c.strip() for c in (b.args.wwr_categories or ",".join(WWR_CATEGORIES)).split(",") if c.strip()]
    for cat in cats:
        url = f"https://weworkremotely.com/categories/{cat}.rss"
        r = b.http.request(url, expect="xml")
        if not r.ok:
            b.fail(r, cat)
            continue
        for it in _xml_items(r.text):
            full = clean(_xml_tag(it, "title"))
            company, _, title = full.partition(": ")
            title = title or full
            if not b.keep(title):
                continue
            link = clean(_xml_tag(it, "link")).split("?", 1)[0]
            region = clean(_xml_tag(it, "region"))
            country = clean(_xml_tag(it, "country"))
            native = urllib.parse.urlparse(link).path.rstrip("/").rsplit("/", 1)[-1][:80]
            j = make_job(id=safe_id("wwr", native), source="We Work Remotely", url=link, apply_url=link, title=title,
                         company=company or None, company_slug=slugify(company) if company else None,
                         location=f"Remote - {region or country}".strip(" -"), country=None, work_model="remote",
                         eligible_regions=", ".join(x for x in (region, country) if x) or None,
                         posted=iso_date(clean(_xml_tag(it, "pubDate"))),
                         tags=[clean(_xml_tag(it, "type")), clean(_xml_tag(it, "category"))])
            b.add(j, html_to_text(_xml_tag(it, "description")))
    return "https://weworkremotely.com/categories/<category>.rss"


def b_gupy(b):
    base = "https://portal.gupy.io/job-search/term="
    for q in terms_of(b.profile, b.args):
        r = b.http.request(base + urllib.parse.quote(q), expect="html", min_bytes=2000)
        nd = next_data(r.text) if r.ok else None
        if nd is None:
            if r.ok:
                b.status = "error: no __NEXT_DATA__ (Gupy portal format changed?)"
            else:
                b.fail(r, q)
            return base + "<term>"
        lst = (((nd.get("props") or {}).get("pageProps") or {}).get("initialJobList") or {}).get("data") or []
        for it in lst:
            title = it.get("name") or it.get("title") or ""
            if not b.keep(title):
                continue
            loc = ", ".join(x for x in (it.get("city"), it.get("state"), it.get("country")) if x)
            url = it.get("jobUrl") or ""
            sub = re.match(r"https?://([a-z0-9-]+)\.gupy\.io/", url)
            if sub and it.get("id"):
                url = f"https://{sub.group(1)}.gupy.io/jobs/{it.get('id')}"
            m = re.match(r"https?://([a-z0-9-]+)\.gupy\.io/jobs/(\d+)", url or "")
            jid = f"gp-{slugify(m.group(1), 40)}-{m.group(2)}" if m else f"gpp-{it.get('id')}"
            j = make_job(id=jid, source="Gupy portal", url=url, apply_url=url, title=title,
                         company=it.get("careerPageName"), company_slug=slugify(it.get("careerPageName")),
                         location=loc or None, country=norm_country(it.get("country")) or infer_country(loc),
                         work_model=wm_from_enum(it.get("workplaceType")) or infer_work_model(it.get("workplaceType")),
                         posted=iso_date(it.get("publishedDate")), ats="gupy", tags=[it.get("type")])
            desc = html_to_text(it.get("description"))
            b.add(j, desc, complete=len(desc) > 1500)
    return base + "<term>"


def b_getonbrd(b):
    base = "https://www.getonbrd.com/api/v0/search/jobs"
    for q in terms_of(b.profile, b.args):
        for page in range(1, b.args.max_pages + 1):
            params = {"query": q, "per_page": 50, "page": page, "expand": '["company"]'}
            r, d = b.http.get_json(base + "?" + urllib.parse.urlencode(params))
            if d is None:
                b.fail(r, q)
                return base
            data = d.get("data") or []
            for it in data:
                a = it.get("attributes") or {}
                title = a.get("title") or ""
                if not b.keep(title):
                    continue
                comp = (((a.get("company") or {}).get("data") or {}).get("attributes") or {})
                countries = a.get("countries") or []
                remote = a.get("remote")
                mod = a.get("remote_modality") or ""
                wm = "remote" if remote and "hybrid" not in mod else "hybrid" if "hybrid" in mod else \
                    ("onsite" if remote is False else "unknown")
                url = (it.get("links") or {}).get("public_url") or f"https://www.getonbrd.com/jobs/{it.get('id')}"
                j = make_job(id=f"gob-{it.get('id')}", source="Get on Board", url=url, apply_url=url, title=title,
                             company=comp.get("name"), company_slug=slugify(comp.get("name")) if comp else None,
                             location=", ".join(countries) or ("Remote" if remote else None),
                             country=norm_country(countries[0]) if len(countries) == 1 else None, work_model=wm,
                             eligible_regions=a.get("remote_zone") and str(a.get("remote_zone")),
                             salary=salary("USD", a.get("min_salary"), a.get("max_salary"), "month",
                                           f"USD {a.get('min_salary')}-{a.get('max_salary')} gross/month")
                             if (a.get("min_salary") or a.get("max_salary")) else None,
                             posted=iso_date(a.get("published_at")),
                             applicants=f"{a['applications_count']} applications" if a.get("applications_count") else None,
                             tags=[a.get("category_name"), a.get("lang") and f"lang:{a.get('lang')}"])
                text = "\n\n".join(f"## {k.title()}\n{html_to_text(a.get(k))}"
                                   for k in ("description", "functions", "desirable", "benefits") if a.get(k))
                b.add(j, text)
            if len(data) < 50:
                break
    return base


def b_getro(b):
    ids = [x.strip() for x in (b.args.getro or "").split(",") if x.strip()]
    if not ids:
        b.status = "skipped: needs --getro <collection id> (see references/sources.md)"
        return "https://api.getro.com/api/v2/collections/<id>/search/jobs"
    for cid in ids:
        url = f"https://api.getro.com/api/v2/collections/{cid}/search/jobs"
        for q in terms_of(b.profile, b.args):
            for page in range(b.args.max_pages):
                r, d = b.http.get_json(url, method="POST",  # Rails app: answers 406 to a loose Accept
                                       data={"hitsPerPage": 20, "page": page, "query": q, "filters": ""},
                                       headers={"Accept": "application/json, text/html;q=0.9"})
                if d is None:
                    b.fail(r, f"{cid}/{q}")
                    break
                jobs = (d.get("results") or {}).get("jobs") or []
                for it in jobs:
                    title = it.get("title") or ""
                    if not b.keep(title):
                        continue
                    org = it.get("organization") or {}
                    locs = it.get("locations") or []
                    mn, mx = it.get("compensation_amount_min_cents"), it.get("compensation_amount_max_cents")
                    ats_url = it.get("url")
                    hits = list(find_ats(ats_url or ""))
                    j = make_job(id=f"gt-{cid}-{it.get('id')}", source=f"Getro ({cid})", url=ats_url, apply_url=ats_url,
                                 title=title, company=org.get("name"), company_slug=org.get("slug"),
                                 location="; ".join(locs) or None, country=infer_country("; ".join(locs)),
                                 work_model=wm_from_enum(it.get("work_mode")) or "unknown",
                                 salary=salary(it.get("compensation_currency"), mn and round(mn / 100),
                                               mx and round(mx / 100), it.get("compensation_period"))
                                 if it.get("compensation_public") and (mn or mx) else None,
                                 posted=iso_date(it.get("created_at")), ats=hits[0][0] if hits else None,
                                 tags=[it.get("seniority")] + list(it.get("skills") or [])[:4])
                    b.add(j, "", header=None)   # no text here: open the ATS url (or run collect_ats on it)
                if len(jobs) < 20:
                    break
    b.notes.append("no posting text: open the ATS link / add the company to targets.yaml")
    return "https://api.getro.com/api/v2/collections/<id>/search/jobs"


def b_consider(b):
    hosts = [re.sub(r"^https?://", "", x.strip()).rstrip("/") for x in (b.args.consider or "").split(",") if x.strip()]
    if not hosts:
        b.status = "skipped: needs --consider <board host> (see references/sources.md)"
        return "https://<board>/api-boards/search-jobs"
    cc = country_of(b.profile, b.args)
    locs = [x.strip() for x in (b.args.consider_locations or (COUNTRY_NAMES.get(cc) or "")).split(",") if x.strip()]
    for host in hosts:
        r = b.http.request(f"https://{host}/jobs", expect="html", min_bytes=2000, cache=False)
        m = re.search(r'"csrfToken":"([^"]+)"', r.text or "")
        bid = re.search(r'"board":\{"id":"([^"]+)","isParent":(true|false)', r.text or "")
        if not r.ok or not m or not bid:
            b.fail(r, host) if not r.ok else b.notes.append(f"{host}: no csrf/board id in page")
            continue
        seq = None
        for page in range(b.args.max_pages):
            q = {"promoteFeatured": True}
            if locs:
                q["locations"] = locs
            body = {"meta": {"size": 100}, "board": {"id": bid.group(1), "isParent": bid.group(2) == "true"},
                    "query": q}
            if seq:
                body["meta"]["sequence"] = seq
            r2, d = b.http.get_json(f"https://{host}/api-boards/search-jobs", method="POST", data=body,
                                    headers={"x-csrf-token": m.group(1), "Origin": f"https://{host}",
                                             "Referer": f"https://{host}/jobs"})
            if d is None:
                b.fail(r2, host)
                break
            jobs = d.get("jobs") or []
            for it in jobs:
                title = it.get("title") or ""
                if not b.keep(title):
                    continue
                loc_list = it.get("locations") or []
                loc = "; ".join(x if isinstance(x, str) else (x.get("label") or x.get("name") or "") for x in loc_list)
                url = it.get("url") or it.get("applyUrl")
                hits = list(find_ats(url or ""))
                sal = it.get("salary") if isinstance(it.get("salary"), dict) else {}
                val = (lambda v: v.get("value") if isinstance(v, dict) else v)
                j = make_job(id=f"cs-{slugify(bid.group(1), 20)}-{it.get('jobId') or it.get('id') or slugify(url)[:40]}",
                             source=f"Consider ({host})", url=url, apply_url=it.get("applyUrl") or url, title=title,
                             company=it.get("companyName"), company_slug=it.get("companySlug"),
                             location=loc or None, country=infer_country(loc),
                             work_model="remote" if it.get("remote") else "hybrid" if it.get("hybrid")
                             else infer_work_model(loc),
                             eligible_regions=", ".join(val(x) or "" for x in it.get("regions") or []) or None,
                             salary=salary(val(sal.get("currency")), sal.get("minValue"), sal.get("maxValue"),
                                           period_from_text(str(val(sal.get("period")) or "")),
                                           "as listed by the board" + ("" if sal.get("isOriginal") else
                                                                       " (converted by the board)"))
                             if sal.get("minValue") or sal.get("maxValue") else None,
                             posted=iso_date(it.get("timeStamp") or it.get("createdAt")),
                             ats=hits[0][0] if hits else None,
                             tags=list(it.get("departments") or [])[:2])
                b.add(j, "")
            seq = (d.get("meta") or {}).get("sequence")
            if len(jobs) < 100 or not seq:
                break
    b.notes.append("no posting text: open the ATS link / add the company to targets.yaml")
    return "https://<board>/api-boards/search-jobs"


BOARDS = {"himalayas": b_himalayas, "hn": b_hn, "remotive": b_remotive, "wwr": b_wwr, "gupy": b_gupy,
          "getonbrd": b_getonbrd, "getro": b_getro, "consider": b_consider}


def main(argv=None):
    utf8_stdout()
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--ws", default=".", help="candidate workspace (default: cwd)")
    ap.add_argument("--profile", help="profile path (default <ws>/profile.yaml)")
    ap.add_argument("--boards", help="comma list (default profile.search.boards or himalayas,hn,remotive,wwr)")
    ap.add_argument("--terms", help="comma list overriding profile.search.terms")
    ap.add_argument("--max-terms", type=int, default=12, help="max search terms per board")
    ap.add_argument("--country", help="ISO-2 country for boards with a country filter (default profile)")
    ap.add_argument("--max-pages", type=int, default=2)
    ap.add_argument("--hn-require", help="regex the HN post must match too (e.g. 'remote')")
    ap.add_argument("--wwr-categories", help="comma list of WWR category slugs")
    ap.add_argument("--getro", help="comma list of Getro collection ids")
    ap.add_argument("--consider", help="comma list of Consider board hosts")
    ap.add_argument("--consider-locations", help="comma list of location names for Consider (default: country)")
    ap.add_argument("--all-titles", action="store_true", help="no title filter")
    ap.add_argument("--budget-min", type=float, default=0, help="stop after N minutes (0 = no limit)")
    ap.add_argument("--interval", type=float, default=1.0, help="seconds between calls to the same host")
    ap.add_argument("--max-per-host", type=int, default=0, help="hard cap of network calls per host (tests)")
    ap.add_argument("--refresh", action="store_true", help="ignore today's raw cache")
    ap.add_argument("--offline", action="store_true", help="parse only today's raw cache (no network)")
    args = ap.parse_args(argv)
    ws = os.path.abspath(args.ws)
    profile = load_profile(ws, args.profile)
    matcher = TitleMatcher(profile, match_all=args.all_titles)
    names = [x.strip().lower() for x in (args.boards or ",".join(
        (profile.get("search") or {}).get("boards") or ["himalayas", "hn", "remotive", "wwr"])).split(",") if x.strip()]
    if args.getro and "getro" not in names:
        names.append("getro")
    if args.consider and "consider" not in names:
        names.append("consider")
    budget = Budget(args.budget_min)
    for name in names:
        if name not in BOARDS:
            print(f"unknown board '{name}' (known: {', '.join(BOARDS)})")
            continue
        if budget.expired():
            print(f"budget reached before {name}")
            o = JobsOut(ws, FILE_KEY.get(name, name), LABEL[name])
            o.gap(f"{LABEL[name]}: not reached (budget)")
            o.save()
            continue
        http = Http(ws, name, budget, interval=args.interval, refresh=args.refresh, max_tries=3,
                    base_wait=20, max_per_host=args.max_per_host, own_cookies=(name == "consider"),
                    offline=args.offline)
        b = Board(name, ws, http, matcher, args, profile)
        try:
            url = BOARDS[name](b)
        except Exception as e:  # one broken board must not stop the others
            b.status, url = f"error: parser {e.__class__.__name__}: {e}", name
        path = b.finish(url or name)
        print(f"{LABEL[name]}: seen {b.seen}, matched {b.matched}, {b.status} -> {os.path.relpath(path, ws)} "
              f"(net {http.stats['net']}, cache {http.stats['cache']})")
    return 0


if __name__ == "__main__":
    sys.exit(main())
