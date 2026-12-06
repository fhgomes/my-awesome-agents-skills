#!/usr/bin/env python3
"""Collect LinkedIn postings through the public guest API (jobs-guest): no login, no session, no cookies.

Usage:
  python collect_linkedin_guest.py --ws <workspace>                    # search + details, from profile.yaml
  python collect_linkedin_guest.py --ws <ws> --phase search --budget-min 20
  python collect_linkedin_guest.py --ws <ws> --phase details --max-details 200
  python collect_linkedin_guest.py --ws <ws> --ids data/raw/linkedin/ui-ids.json   # ids from the logged-in UI

Plan: profile.search.terms[] = {q, scopes:[BR, LATAM, ...]}; each scope is a key of
profile.search.linkedin.geo_ids; pages per search = profile.search.linkedin.max_pages (10 cards a page).
Without search.terms, every role_families[].titles is searched in every geo. Titles are filtered with the
profile (target.role_families[].titles, title_include_regex, title_exclude_regex).

What the guest API does NOT give (references/linkedin.md): the work model (f_WT is ignored, so it is not
sent; work_model stays "unknown" unless --ids brings it from the logged-in UI), the external apply link,
reliable eligibility. It throttles after ~500 calls and may answer 429 from the first call; this script
waits 15 s x attempt, gives up after 3 attempts, and stops the phase after 2 throttled requests in a row
(it never hammers). State is resumable: data/raw/linkedin/cards.json, details.json (never re-fetched),
searches-<YYYYMMDD>.json. Output: data/jobs/linkedin-<YYYYMMDD>.json + data/jd/li-<id>.md.
"""
import argparse
import html
import os
import re
import sys
import time
import urllib.parse

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from collect_ats import (Budget, Http, JobsOut, TitleMatcher, clean, html_to_text, infer_country,  # noqa: E402
                         infer_work_model, iso_date, load_profile, make_job, read_json, salary_from_text,
                         today, utf8_stdout, write_jd, write_json, wm_from_enum)

BASE = "https://www.linkedin.com/jobs-guest/jobs/api/"
DEFAULT_GEOS = {"BR": 106057199, "LATAM": 91000011, "WORLD": 92000000}
POSTED = {"day": "r86400", "week": "r604800", "month": "r2592000"}


def parse_cards(body):
    out = []
    for li in (body or "").split("<li")[1:]:
        m = re.search(r"jobPosting:(\d+)", li)
        if not m:
            continue
        t = re.search(r'base-search-card__title[^>]*>(.*?)</h3>', li, re.S)
        c = re.search(r'base-search-card__subtitle[^>]*>(.*?)</h4>', li, re.S)
        slug = re.search(r"linkedin\.com/company/([^?\"/]+)", c.group(1)) if c else None
        loc = re.search(r'job-search-card__location[^>]*>(.*?)</span>', li, re.S)
        d = re.search(r'<time[^>]*datetime="([^"]+)"', li)
        sal = re.search(r'job-search-card__salary-info[^>]*>(.*?)</span>', li, re.S)
        out.append({"id": m.group(1), "title": clean(t.group(1)) if t else "",
                    "company": clean(c.group(1)) if c else "", "slug": slug.group(1) if slug else "",
                    "loc": clean(loc.group(1)) if loc else "", "date": d.group(1) if d else "",
                    "salary": clean(sal.group(1)) if sal else ""})
    return out


def parse_detail(body):
    d = {"closed": bool(re.search(r"No longer accepting applications|closed-job", body))}
    m = re.search(r'show-more-less-html__markup[^>]*>(.*?)</div>', body, re.S)
    d["desc"] = html_to_text(m.group(1)) if m else ""
    d["criteria"] = {clean(k): clean(v) for k, v in re.findall(
        r'description__job-criteria-subheader">(.*?)</h3>\s*<span[^>]*>(.*?)</span>', body, re.S)}
    m = re.search(r'<code id="applyUrl"[^>]*><!--"(.*?)"-->', body, re.S)
    apply_url = ""
    if m:
        u = html.unescape(m.group(1))
        q = urllib.parse.parse_qs(urllib.parse.urlparse(u).query)
        apply_url = q.get("url", [u])[0]
    d["apply"] = apply_url
    m = re.search(r'topcard__org-name-link[^>]*href="[^"]*linkedin\.com/company/([^?"/]+)', body)
    d["slug"] = m.group(1) if m else ""
    m = re.search(r'topcard__org-name-link[^>]*>(.*?)</a>', body, re.S)
    d["company"] = clean(m.group(1)) if m else ""
    m = re.search(r'top-card-layout__title[^>]*>(.*?)</h', body, re.S)
    d["title"] = clean(m.group(1)) if m else ""
    m = re.search(r'topcard__flavor topcard__flavor--bullet">(.*?)</span>', body, re.S)
    d["loc"] = clean(m.group(1)) if m else ""
    m = re.search(r'posted-time-ago__text[^>]*>(.*?)</span>', body, re.S)
    d["posted_rel"] = clean(m.group(1)) if m else ""
    m = re.search(r'num-applicants__caption[^>]*>(.*?)</', body, re.S)
    d["applicants"] = clean(m.group(1)) if m else ""
    m = re.search(r'compensation__salary[^>]*>(.*?)</div>', body, re.S)
    d["salary"] = clean(m.group(1)) if m else ""
    return d


def build_plan(profile, args):
    s = (profile.get("search") or {})
    li = s.get("linkedin") or {}
    geos = {str(k).upper(): str(v) for k, v in (li.get("geo_ids") or DEFAULT_GEOS).items()}
    maxp = args.max_pages or int(li.get("max_pages") or 5)
    terms = s.get("terms") or []
    if args.terms:
        terms = [{"q": t.strip()} for t in args.terms.split(",") if t.strip()]
    if not terms:
        titles = []
        for fam in ((profile.get("target") or {}).get("role_families") or []):
            titles += fam.get("search_terms") or fam.get("titles") or []
        terms = [{"q": t} for t in dict.fromkeys(titles)]
    only = {x.strip().upper() for x in args.scopes.split(",")} if args.scopes else None
    plan = []
    for t in terms:
        q = t.get("q") if isinstance(t, dict) else str(t)
        scopes = (t.get("scopes") if isinstance(t, dict) else None) or list(geos)
        for sc in scopes:
            sc = str(sc).upper()
            if sc not in geos or (only and sc not in only):
                continue
            plan.append((sc, q, geos[sc], maxp))
    return plan


def do_search(ws, http, matcher, plan, args, raw):
    cards_p, done_p = os.path.join(raw, "cards.json"), os.path.join(raw, f"searches-{today()}.json")
    cards, done = read_json(cards_p, {}) or {}, read_json(done_p, {}) or {}
    tpr = POSTED.get(args.posted or "", args.posted or "")
    status, streak = "ok", 0
    for n, (scope, term, geo, maxp) in enumerate(plan):
        key = f"{scope}|{term}|{tpr}"
        if key in done:
            continue
        if http.budget.expired():
            status = "budget"
            print(f"budget reached at search {n}/{len(plan)}", flush=True)
            break
        seen = rel = 0
        stopped = None
        for page in range(maxp):
            q = {"keywords": term, "geoId": geo, "start": page * 10}
            if tpr:
                q["f_TPR"] = tpr
            r = http.request(BASE + "seeMoreJobPostings/search?" + urllib.parse.urlencode(q), expect="fragment",
                             cache=True, ext="html")
            if r.blocked or r.status not in (200,):
                stopped = r.blocked or r.error or f"HTTP {r.status}"
                break
            cs = parse_cards(r.text)
            if not cs:
                break
            page_rel = 0
            for c in cs:
                seen += 1
                ok = matcher.match(c["title"])
                page_rel += ok
                e = cards.setdefault(c["id"], {**c, "hits": [], "rel": ok, "first_seen": today()})
                e["last_seen"], e["rel"] = today(), ok
                if key not in e["hits"]:
                    e["hits"].append(key)
            rel += page_rel
            if page >= 1 and page_rel < 2:
                break
        write_json(cards_p, cards)
        if stopped:
            streak += 1
            print(f"[{n + 1}/{len(plan)}] {key}: stopped ({stopped})", flush=True)
            if streak >= 2 or "skipped" in stopped:
                status = f"blocked: {stopped}"
                break
            continue
        streak = 0
        done[key] = [seen, rel]
        write_json(done_p, done)
        print(f"[{n + 1}/{len(plan)}] {key}: {seen} seen, {rel} relevant, {len(cards)} cards total", flush=True)
    return status, cards, done


def do_details(ws, http, cards, args, raw, extra_ids):
    det_p = os.path.join(raw, "details.json")
    det = read_json(det_p, {}) or {}
    ids = list(extra_ids) + [i for i, c in cards.items() if c.get("rel") and c.get("last_seen") == today()]
    ids = [i for i in dict.fromkeys(ids) if i not in det or det[i].get("error")]
    if args.max_details is not None:
        ids = ids[:args.max_details]
    print(f"{len(ids)} postings to fetch", flush=True)
    status, streak = "ok", 0
    for n, i in enumerate(ids):
        if http.budget.expired():
            status = "budget"
            break
        r = http.request(BASE + "jobPosting/" + i, expect="html", min_bytes=1500, cache=False)
        if r.ok:
            d = parse_detail(r.text)
            d["fetched"] = today()
            det[i] = d
            streak = 0
        else:
            reason = r.blocked or r.error or f"HTTP {r.status}"
            if r.status == 404:
                det[i] = {"error": 404, "closed": True, "fetched": today()}
            else:
                streak += 1
                print(f"  {i}: {reason}", flush=True)
                if streak >= 2 or "skipped" in reason:
                    status = f"blocked: {reason}"
                    break
        if n % 20 == 19:
            write_json(det_p, det)
            print(f"[{n + 1}/{len(ids)}]", flush=True)
    write_json(det_p, det)
    return status, det


def main(argv=None):
    utf8_stdout()
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--ws", default=".", help="candidate workspace (default: cwd)")
    ap.add_argument("--profile", help="profile path (default <ws>/profile.yaml)")
    ap.add_argument("--phase", choices=["search", "details", "all", "build"], default="all",
                    help="build = only rewrite the jobs file from the saved state (no network)")
    ap.add_argument("--terms", help="comma list overriding profile.search.terms (all geos)")
    ap.add_argument("--scopes", help="comma list of geo keys to run (e.g. BR,LATAM)")
    ap.add_argument("--max-pages", type=int, help="pages per search (default profile.search.linkedin.max_pages or 5)")
    ap.add_argument("--posted", help="day | week | month (f_TPR); default: any time")
    ap.add_argument("--max-details", type=int, default=None, help="cap posting fetches in this run")
    ap.add_argument("--ids", help="JSON list of ids, or {id: {work_model, ...}} from the logged-in UI recipe")
    ap.add_argument("--all-titles", action="store_true", help="no title filter")
    ap.add_argument("--budget-min", type=float, default=0, help="stop after N minutes (0 = no limit)")
    ap.add_argument("--interval", type=float, default=1.2, help="seconds between calls (keep >= 1)")
    ap.add_argument("--max-per-host", type=int, default=0, help="hard cap of network calls (tests)")
    args = ap.parse_args(argv)
    ws = os.path.abspath(args.ws)
    profile = load_profile(ws, args.profile)
    matcher = TitleMatcher(profile, match_all=args.all_titles)
    raw = os.path.join(ws, "data", "raw", "linkedin")
    os.makedirs(raw, exist_ok=True)
    http = Http(ws, "linkedin", Budget(args.budget_min), interval=max(1.0, args.interval), max_tries=3,
                base_wait=15, max_per_host=args.max_per_host)
    out = JobsOut(ws, "linkedin", "LinkedIn")
    extra = {}
    if args.ids:
        x = read_json(args.ids if os.path.isabs(args.ids) else os.path.join(ws, args.ids), [])
        extra = {str(i): {} for i in x} if isinstance(x, list) else {str(k): (v or {}) for k, v in (x or {}).items()}

    cards = read_json(os.path.join(raw, "cards.json"), {}) or {}
    s_status = d_status = "not run"
    plan = build_plan(profile, args)
    if args.phase in ("search", "all"):
        print(f"{len(plan)} searches planned", flush=True)
        s_status, cards, done = do_search(ws, http, matcher, plan, args, raw)
    det = read_json(os.path.join(raw, "details.json"), {}) or {}
    if args.phase in ("details", "all") and not s_status.startswith("blocked"):
        d_status, det = do_details(ws, http, cards, args, raw, extra)

    done = read_json(os.path.join(raw, f"searches-{today()}.json"), {}) or {}
    ids = [i for i, c in cards.items() if c.get("rel") and c.get("last_seen") == today()] + list(extra)
    for i in dict.fromkeys(ids):
        c, d = cards.get(i, {}), det.get(i, {})
        if d.get("error") == 404:
            continue
        loc = d.get("loc") or c.get("loc") or ""
        tag = re.search(r"\((Remote|Hybrid|On-site)\)", loc)   # present only when the UI recipe filled `loc`
        wm = wm_from_enum((extra.get(i) or {}).get("work_model")) or (infer_work_model(tag.group(1)) if tag
                                                                        else "unknown")
        crit = d.get("criteria") or {}
        j = make_job(id=f"li-{i}", source="LinkedIn", url=f"https://www.linkedin.com/jobs/view/{i}/",
                     apply_url=d.get("apply") or None, title=d.get("title") or c.get("title"),
                     company=d.get("company") or c.get("company"), company_slug=d.get("slug") or c.get("slug") or None,
                     location=loc or None, country=infer_country(loc), work_model=wm,
                     salary=salary_from_text(d.get("salary") or c.get("salary")),
                     posted=iso_date(c.get("date")), applicants=d.get("applicants") or None,
                     closed=bool(d.get("closed")), ats=None,
                     tags=[crit.get("Seniority level"), crit.get("Employment type"), crit.get("Job function")]
                     + (["ui:" + (extra.get(i) or {}).get("work_model")] if (extra.get(i) or {}).get("work_model") else []))
        if j["title"] is None:
            continue
        header = {"criteria": "; ".join(f"{k}: {v}" for k, v in crit.items()), "posted (relative)": d.get("posted_rel"),
                  "applicants": d.get("applicants"), "searches": ", ".join(c.get("hits", [])[:4])}
        write_jd(ws, j, d.get("desc", ""), header, complete=bool(d.get("desc")))
        out.add(j)
    s_done = len(done)
    out.source({"source": "LinkedIn guest search", "url": BASE + "seeMoreJobPostings/search",
                "verdict": "blocked" if s_status.startswith("blocked") else "worth",
                "note": f"{s_done}/{len(plan)} searches done today; status {s_status}; work model not available "
                        f"from guest (use the logged-in UI recipe)"})
    out.source({"source": "LinkedIn guest posting", "url": BASE + "jobPosting/<id>",
                "verdict": "blocked" if d_status.startswith("blocked") else "worth",
                "note": f"{sum(1 for i in ids if i in det and not det[i].get('error'))}/{len(set(ids))} postings read;"
                        f" status {d_status}"})
    if s_status.startswith("blocked") or s_status == "budget":
        out.gap(f"LinkedIn guest search: {len(plan) - s_done} searches not run ({s_status}); re-run later, "
                f"from another network, or use the logged-in UI recipe")
    missing = [i for i in set(ids) if i not in det or det[i].get("error")]
    if missing:
        out.gap(f"LinkedIn: {len(missing)} postings without text ({d_status})")
    path = out.save()
    print(f"wrote {os.path.relpath(path, ws)} ({len(out.jobs)} jobs); network={http.stats['net']} "
          f"cache={http.stats['cache']} blocked={http.stats['blocked']}; search={s_status} details={d_status}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
