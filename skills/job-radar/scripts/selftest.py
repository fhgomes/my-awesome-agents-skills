#!/usr/bin/env python3
"""Self-test for the job-radar build: runs the scripts on copies of examples/demo-workspace and asserts invariants.

Usage:
  python selftest.py [--keep] [--no-scale] [--no-refresh]

What it checks (on temporary copies):
  1. demo build: rubric, build --today 2026-12-06, stats exit 0; counts, dedupe (same apply URL with utm_* merges,
     a different query string does not), every exclusion (closed, open=false, drop, avoid, title), overrides win,
     the ok rule on every job, hard flags (lang_block, far, below, gig, talent-pool, consultancy 2, eligible no,
     requires_core_stack), years cap, not_gaps, work_model exception, practice family, breakdown format;
  2. privacy: the build never opens private/; no value of private/forms.yaml and no private key reaches out/ or
     rubric.md;
  3. radar.html: no __DATA__ left, the embedded JSON parses, the inline script passes `node --check` (skipped
     when node is not installed);
  4. make_batches: batches exactly the unread eligible jobs; a re-run adds nothing;
  5. templates/profile.example.yaml + the demo data builds (needs PyYAML; skipped otherwise);
  6. scale: 700 synthetic jobs -> radar.html size (target ~400 KB);
  7. template guards: `[hidden]{display:none` is kept (views stack otherwise) and no `location.hash=` write lives
     outside go() (hash links do not fire hashchange in some iframes).
Then, only when everything passed, it refreshes the shipped demo IN PLACE (rubric.md + out/, --today 2026-12-06)
so the committed examples/demo-workspace/out never goes stale; --no-refresh skips that.
Exit code 0 when everything passes.
"""
import argparse
import builtins
import io
import json
import os
import random
import re
import shutil
import subprocess
import sys
import tempfile
from contextlib import redirect_stdout

HERE = os.path.dirname(os.path.abspath(__file__))
SKILL = os.path.dirname(HERE)
DEMO = os.path.join(SKILL, "examples", "demo-workspace")
sys.path.insert(0, HERE)
from common import utf8_stdout  # noqa: E402
import build_radar  # noqa: E402

TODAY = "2026-12-06"
FAILS = []
PASSES = [0]


def check(cond, msg):
    if cond:
        PASSES[0] += 1
    else:
        FAILS.append(msg)
        print("  FAIL:", msg)


def run(script, *args):
    p = subprocess.run([sys.executable, os.path.join(HERE, script)] + list(args), capture_output=True, text=True,
                       encoding="utf-8", errors="replace")
    if p.returncode != 0:
        print(p.stdout[-2000:], p.stderr[-2000:])
    return p


def copy_demo(dst):
    shutil.copytree(DEMO, dst, ignore=shutil.ignore_patterns("out", "rubric.md"))
    for f in os.listdir(os.path.join(dst, "data", "batches")):
        if f != "batch-01.json":
            os.remove(os.path.join(dst, "data", "batches", f))


def radar_blob(html):
    i = html.find("const D=")
    check(i >= 0, "radar.html has `const D=`")
    data, _ = json.JSONDecoder().raw_decode(html, i + len("const D="))
    jk = data.get("jk") or {}
    check(len(set(jk.values())) == len(jk) and not (set(jk) & set(jk.values())), "short job keys are unambiguous")
    data["jobs"] = [{jk.get(k, k): v for k, v in o.items()} for o in data.get("jobs", [])]
    return data


def inline_scripts(html):
    return [m.group(1) for m in re.finditer(r"<script(?![^>]*\bsrc=)[^>]*>(.*?)</script>", html, re.S)]


def walk_keys(o, acc):
    if isinstance(o, dict):
        for k, v in o.items():
            acc.add(str(k).lower())
            walk_keys(v, acc)
    elif isinstance(o, list):
        for v in o:
            walk_keys(v, acc)
    return acc


PRIVATE_KEYS = {"email", "phone", "address", "street", "postal_code", "birth_date", "date_of_birth", "cpf", "ssn",
                "school", "schools", "proof_links", "compensation_current", "salary_current", "gender", "ethnicity",
                "disability", "full_name"}


def private_values(ws):
    """Leaf strings of private/forms.yaml (parsed without PyYAML: `key: value` lines and `{ k: v }` maps)."""
    vals = set()
    with open(os.path.join(ws, "private", "forms.yaml"), encoding="utf-8") as f:
        for line in f:
            line = line.split("#", 1)[0]
            for m in re.finditer(r"(\w+)\s*:\s*\"?([^\",{}\n]+?)\"?\s*(?=,|}|$)", line):
                v = m.group(2).strip()
                if len(v) >= 5 and not re.fullmatch(r"[A-Za-z_]+", v):
                    vals.add(v)
                elif m.group(1) in ("full_name",) and v:
                    vals.add(v)
    return vals


# ---------------------------------------------------------------------------------------------------------------

def test_demo(tmp):
    print("[1] demo build")
    ws = os.path.join(tmp, "demo")
    copy_demo(ws)
    for args in (("rubric", ws), ("build", ws, "--today", TODAY), ("stats", ws, "--today", TODAY)):
        p = run("build_radar.py", *args)
        check(p.returncode == 0, f"build_radar.py {args[0]} exits 0")
    with open(os.path.join(ws, "out", "jobs-final.json"), encoding="utf-8") as f:
        J = json.load(f)
    by = {j["id"]: j for j in J}
    all_ids = {i for j in J for i in j["ids"]}

    check(len(J) == 24, f"24 final jobs (got {len(J)})")
    for gone, why in (("gh-closedco-6001", "closed"), ("hm-goneco-95", "open=false in fit"),
                      ("li-0000000115", "overrides.drop"), ("li-0000000107", "companies.avoid"),
                      ("li-0000000111", "title_exclude_regex")):
        check(gone not in all_ids, f"{gone} removed ({why})")
    # dedupe
    check("li-0000000101" in by.get("gh-exemploai-1001", {}).get("ids", []), "company+title dedupe (Inc. stripped)")
    check("hm-nuvemdev-77" in by.get("li-0000000102", {}).get("ids", []), "same apply URL + utm_* merges")
    check("hm-exemplopay-31" in by and "hm-exemplopay-32" in by, "different query string (?id=31/32) stays apart")
    check(len(all_ids) == len(J) + 2, "exactly 2 duplicates merged")
    # overrides win
    j = by["hm-exemplopay-31"]
    check(j["verdict"] == "good" and j.get("verdict_by") == "you", "overrides.fit beats the analyst (weak -> good)")
    check(by["li-0000000109"].get("status") == "applied", "overrides.status applied")
    check(by["gh-spcorp-3001"].get("status") == "discarded" and by["gh-spcorp-3001"].get("reason"),
          "overrides.status discarded + reason")
    check(by["gh-exemplopay-2002"].get("posted") == "2026-12-05", "overrides.patch")
    check(by["gh-exemploai-1001"].get("note"), "overrides.notes")
    # the ok rule, on every job
    for x in J:
        exp = (x.get("verdict") in ("strong", "good") and x.get("eligible") != "no"
               and not any(x.get(k) for k in build_radar.HARD_FLAGS) and x.get("consultancy") != 2)
        check(bool(x["ok"]) == exp, f"ok rule holds for {x['id']}")
        check(0 <= x["score"] <= 100, f"score in 0..100 for {x['id']}")
        bd = x.get("score_breakdown") or ""
        check(bool(re.search(r"(=|→) " + str(x["score"]) + r"$", bd)), f"breakdown ends with the score ({x['id']})")
    check([x["score"] for x in J] == sorted((x["score"] for x in J), reverse=True), "sorted by score")
    ok = {x["id"] for x in J if x["ok"]}
    check(ok == {"hm-rotalog-93", "gh-exemploai-1001", "li-0000000102", "li-0000000108", "gh-bigco-5001",
                 "hm-exemplopay-31", "gh-exemplopay-2001", "li-0000000109", "li-0000000105", "li-0000000112",
                 "gh-exemplopay-2002"}, f"ok set (got {sorted(ok)})")
    # hard rules and flags
    check(by["li-0000000110"].get("lang_block") == ["es"], "lang_block for a language at level none")
    check(by["gh-spcorp-3001"].get("far"), "far: hybrid outside the metro")
    check(not by["li-0000000112"].get("far"), "on-site inside the metro is not far")
    check(by["gh-lowpayco-4001"].get("below"), "below the floor")
    check(by["li-0000000104"].get("consultancy") == 2 and by["li-0000000105"].get("consultancy") == 1,
          "consultancy 2 vs strong brand 1")
    check(by["li-0000000106"].get("gig") and by["hm-poolco-91"].get("gig"), "gig platform and talent-pool tag")
    check(by["hm-poolco-91"].get("via") == "Jobgether", "via:<aggregator> tag")
    check(by["li-0000000113"]["eligible"] == "no" and not by["li-0000000113"]["ok"], "eligible no is never ok")
    check(by["li-0000000103"]["verdict"] == "no", "requires_core_stack caps a stack-no DevRel to no")
    j = by["gh-exemploai-1002"]
    check(j["verdict"] == "weak" and any("1" in g and ("year" in g or "ano" in g) for g in j.get("gaps", [])),
          "years_rules: 3+ years of LLMs caps to weak and notes the years you have")
    check(not any("bachelor" in g.lower() for g in by["gh-exemploai-1001"].get("gaps", [])), "not_gaps removed")
    j = by["gh-bigco-5001"]
    check(j.get("cond") and not j.get("far") and not j.get("below") and j["ok"], "work_model exception lifts far")
    j = by["gh-exemplopay-2002"]
    check(j.get("practice") and not j.get("level_low"), "practice family: tagged, no level_low")
    check(by["li-0000000108"].get("hold") and by["li-0000000109"].get("hist"), "hold and in-process notes")
    check(by["hm-openroles-94"].get("nostack"), "unread posting without the core stack -> nostack")
    check(by["hm-cargonet-92"].get("stack") == "core", "unread keyword guess: core stack")
    check(by["gh-exemploai-1001"].get("recommendation") == "apply_now", "recommendation carried from fit")
    check(by["li-0000000114"].get("verdict") == "unread" and by["li-0000000114"].get("unread_reason", "").startswith(
        "challenge"), "unread fit with unread_reason")
    return ws


def test_privacy_and_html(ws):
    print("[2] privacy  [3] radar.html")
    # the build never opens private/
    opened = []
    real_open = builtins.open

    def spy(file, *a, **k):
        opened.append(str(file))
        return real_open(file, *a, **k)
    builtins.open = spy
    try:
        with redirect_stdout(io.StringIO()):
            build_radar.main(["build", ws, "--today", TODAY, "--quiet"])
    finally:
        builtins.open = real_open
    check(not [p for p in opened if re.search(r"[\\/]private([\\/]|$)", p)], "build never opens private/")
    check(any(p.endswith("jobs-final.json") or "jobs" in p for p in opened), "spy saw the build's reads")

    vals = private_values(ws)
    check(len(vals) >= 4, f"parsed private values ({len(vals)})")
    outs = [os.path.join(ws, "rubric.md")] + [os.path.join(ws, "out", f) for f in os.listdir(os.path.join(ws, "out"))]
    for p in outs:
        with open(p, encoding="utf-8") as f:
            txt = f.read()
        leaked = [v for v in vals if v in txt]
        check(not leaked, f"no private value in {os.path.basename(p)} ({leaked})")
    with open(os.path.join(ws, "out", "radar.html"), encoding="utf-8") as f:
        html = f.read()
    check("__DATA__" not in html, "no __DATA__ left in radar.html")
    D = radar_blob(html)
    keys = walk_keys(D, set())
    with open(os.path.join(ws, "out", "jobs-final.json"), encoding="utf-8") as f:
        keys |= walk_keys(json.load(f), set())
    check(not (keys & PRIVATE_KEYS), f"no private keys in radar data ({sorted(keys & PRIVATE_KEYS)})")
    check(len(D["jobs"]) == 24 and D["meta"]["today"] == TODAY, "radar data: 24 jobs, meta.today")
    for x in D["jobs"]:
        txt, _, raw = x.get("sb", "").partition("=")
        tot = sum(int(m.group(1)) for m in re.finditer(r" ([+-]\d+)(?:\||$)", txt))
        check(tot == (int(raw) if raw else x["score"]), f"compact breakdown adds up for {x['id']} ({x.get('sb')})")
    check(all("jd" not in j and "jd_text" not in j for j in D["jobs"]), "no JD text in radar data")
    check(set(("meta", "profile_summary", "jobs", "companies", "method")) <= set(D), "radar data sections")
    ps = D["profile_summary"]
    check(ps.get("mode") == "mentee" and any(f.get("purpose") == "practice" for f in ps.get("families", [])),
          "profile summary: mode and practice family")
    check(not any(h.get("company") == "OldHoldCo" for h in ps.get("hold", [])), "expired hold (until) dropped")
    cos = {c["key"]: c for c in D["companies"]}
    check("exemploai" in cos and "[check before citing]" in json.dumps(cos["exemploai"], ensure_ascii=False),
          "dossier with [check before citing] reaches the radar")
    check("RotaLog" in D["method"] and "reviews.example" in D["method"], "coverage browser_queue in the Method tab")
    scripts = inline_scripts(html)
    check(len(scripts) >= 1, "radar.html has an inline script")
    node = shutil.which("node")
    if node:
        js = os.path.join(ws, "radar-inline.js")
        with open(js, "w", encoding="utf-8") as f:
            f.write("\n;\n".join(scripts))
        p = subprocess.run([node, "--check", js], capture_output=True, text=True)
        check(p.returncode == 0, "node --check on the inline script: " + (p.stderr.strip()[:400] or "ok"))
        os.remove(js)
    else:
        print("  skip: node not installed (node --check)")
    with open(os.path.join(ws, "out", "shortlist.md"), encoding="utf-8") as f:
        sl = f.read()
    check("ExemploAI" in sl and "RotaLog" in sl and "SPCorp" not in sl and "Consult A" not in sl,
          "shortlist lists ok jobs and leaves discarded / not-ok out")


def test_batches(ws):
    print("[4] make_batches")
    p = run("make_batches.py", ws, "--today", TODAY)
    check(p.returncode == 0, "make_batches exits 0")
    bdir = os.path.join(ws, "data", "batches")
    files = sorted(os.listdir(bdir))
    check(files == ["batch-01.json", "batch-02.json"], f"one new batch numbered after batch-01/fit-01 ({files})")
    with open(os.path.join(bdir, "batch-02.json"), encoding="utf-8") as f:
        b = json.load(f)
    ids = {x["id"] for x in b["jobs"]}
    check(ids == {"hm-cargonet-92", "hm-exemplopay-32", "hm-openroles-94"}, f"batched the unread eligible jobs ({ids})")
    check(b.get("rubric") == "rubric.md" and all("jd_path" in x for x in b["jobs"]), "batch shape")
    p = run("make_batches.py", ws, "--today", TODAY)
    check(p.returncode == 0 and sorted(os.listdir(bdir)) == files, "re-run adds nothing")


def test_profile_example(tmp):
    print("[5] templates/profile.example.yaml + demo data")
    try:
        import yaml  # noqa: F401
    except ImportError:
        print("  skip: PyYAML not installed")
        return
    ws = os.path.join(tmp, "example")
    copy_demo(ws)
    os.remove(os.path.join(ws, "profile.json"))
    shutil.copy(os.path.join(SKILL, "templates", "profile.example.yaml"), os.path.join(ws, "profile.yaml"))
    for args in (("rubric", ws), ("build", ws, "--today", TODAY)):
        p = run("build_radar.py", *args)
        check(p.returncode == 0, f"profile.example: {args[0]} exits 0")
    with open(os.path.join(ws, "out", "radar.html"), encoding="utf-8") as f:
        html = f.read()
    D = radar_blob(html)
    check("__DATA__" not in html and isinstance(D.get("jobs"), list), "profile.example: radar data parses")
    check(D["meta"]["alias"] == "candidate-a", "profile.example: its alias is used")
    for x in D["jobs"]:
        exp = (x.get("verdict") in ("strong", "good") and x.get("eligible") != "no"
               and not any(x.get(k) for k in build_radar.HARD_FLAGS) and x.get("consultancy") != 2)
        check(bool(x["ok"]) == exp, f"profile.example: ok rule for {x['id']}")
    print(f"  profile.example: {len(D['jobs'])} jobs, {sum(1 for x in D['jobs'] if x['ok'])} ok")


def test_scale(tmp, n=700):
    print(f"[6] scale: {n} synthetic jobs")
    ws = os.path.join(tmp, "scale")
    os.makedirs(os.path.join(ws, "data", "jobs"))
    os.makedirs(os.path.join(ws, "data", "fit"))
    for f in ("profile.yaml", "profile.json"):
        shutil.copy(os.path.join(DEMO, f), os.path.join(ws, f))
    rnd = random.Random(7)
    titles = ["Staff Software Engineer", "Staff Engineer", "Principal Engineer", "Developer Advocate",
              "Forward Deployed Engineer", "Tech Lead", "Staff Backend Engineer", "Applied AI Engineer"]
    locs = [("Remote - Brazil", "remote"), ("Remote - LATAM", "remote"), ("Belo Horizonte, MG", "hybrid"),
            ("São Paulo, SP", "hybrid"), ("Worldwide", "remote"), ("Remote - United States", "remote")]
    jobs, fit = [], []
    for i in range(n):
        loc, wm = rnd.choice(locs)
        jid = f"syn-{i:04d}"
        jobs.append({"id": jid, "source": "Synthetic", "url": f"https://boards.example-ats.com/company{i % 350:03d}/jobs/{4000000 + i}", "apply_url": None,
                     "title": titles[i % 8] + ("" if i % 3 else ", Platform"),
                     "company": f"Company {i % 350:03d}", "location": loc, "country": None, "work_model": wm,
                     "salary": None, "posted": f"2026-11-{1 + i % 28:02d}", "jd_path": None, "jd_complete": False,
                     "ats": None, "tags": ["Python", "AWS", "Kubernetes", "LLM"][: 1 + i % 4], "closed": False})
        if i % 20 < 9:   # ~45% read: analysts only get eligible postings without hard flags
            fit.append({"id": jid, "read": True, "open": True,
                        "verdict": rnd.choice(["strong", "good", "good", "weak", "no"]),
                        "stack": rnd.choice(["central", "accepted", "no"]), "ai": rnd.choice(["applied", "none"]),
                        "level": "staff+", "work_model": wm, "eligible": "yes", "languages_required": [],
                        "connects": ["Python is the team's main language",
                                     "staff scope with cross-team architecture", "applied AI in production"],
                        "gaps": ["Kubernetes in production (nice to have)", "experience with Kafka"],
                        "why": "The job puts Python at the center and asks for someone who drives architecture decisions "
                               "across teams; the posting mentions AI agents in production.",
                        "recommendation": "apply_now"})
    with open(os.path.join(ws, "data", "jobs", "synthetic-20261201.json"), "w", encoding="utf-8") as f:
        json.dump({"source": "synthetic", "collected_at": "2026-12-01T00:00:00Z", "jobs": jobs}, f)
    with open(os.path.join(ws, "data", "fit", "fit-01.json"), "w", encoding="utf-8") as f:
        json.dump(fit, f)
    p = run("build_radar.py", "build", ws, "--today", TODAY, "--quiet")
    check(p.returncode == 0, "scale build exits 0")
    size = os.path.getsize(os.path.join(ws, "out", "radar.html"))
    with open(os.path.join(ws, "out", "radar.html"), encoding="utf-8") as f:
        D = radar_blob(f.read())
    print(f"  radar.html {size // 1024} KB for {len(D['jobs'])} jobs")
    check(len(D["jobs"]) == n, f"scale: all {n} jobs kept ({len(D['jobs'])})")
    check(size <= 420 * 1024, f"scale: radar.html <= ~400 KB ({size // 1024} KB)")


def test_template():
    print("[7] template guards")
    with open(build_radar.TEMPLATE, encoding="utf-8") as f:
        tpl = f.read()
    check("[hidden]{display:none" in tpl.replace(" ", ""), "template keeps [hidden]{display:none} (views must hide)")
    outside = [ln.strip()[:80] for ln in tpl.splitlines()
               if re.search(r"location\.hash\s*=(?!=)", ln) and not re.search(r"function go\(", ln)]
    check(not outside, f"no location.hash= write outside go() ({outside})")
    check(re.search(r"function go\(", tpl) is not None, "template has go() for in-page navigation")


def refresh_demo():
    print("[refresh] examples/demo-workspace: rubric.md + out/ rebuilt in place (--today %s)" % TODAY)
    for args in (("rubric", DEMO), ("build", DEMO, "--today", TODAY, "--quiet")):
        p = run("build_radar.py", *args)
        check(p.returncode == 0, f"refresh demo: {args[0]} exits 0")


def main(argv=None):
    utf8_stdout()
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--keep", action="store_true", help="keep the temporary workspaces and print their path")
    ap.add_argument("--no-scale", action="store_true", help="skip the 700-job size test")
    ap.add_argument("--no-refresh", action="store_true",
                    help="do not rebuild examples/demo-workspace (rubric.md + out/) in place after a green run")
    a = ap.parse_args(argv)
    tmp = tempfile.mkdtemp(prefix="job-radar-selftest-")
    try:
        ws = test_demo(tmp)
        test_privacy_and_html(ws)
        test_batches(ws)
        test_profile_example(tmp)
        if not a.no_scale:
            test_scale(tmp)
        test_template()
    finally:
        if a.keep:
            print("kept:", tmp)
        else:
            shutil.rmtree(tmp, ignore_errors=True)
    if not FAILS and not a.no_refresh:
        refresh_demo()
    print(f"\n{PASSES[0]} checks passed, {len(FAILS)} failed")
    for m in FAILS:
        print("  -", m)
    return 1 if FAILS else 0


if __name__ == "__main__":
    sys.exit(main())
