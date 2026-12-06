#!/usr/bin/env python3
"""Split the postings that still need a reading into analyst batches: data/batches/batch-NN.json.

Usage:
  python make_batches.py <ws> [--size N] [--today YYYY-MM-DD] [--all] [--redo-pending] [--dry-run]

Which jobs go into a batch (same merge/dedupe as build_radar.py, so ids match the radar):
  - not read yet: no fit entry for any of the job's merged ids (re-runs only ADD batches);
  - not already waiting in an existing batch file (use --redo-pending to re-batch jobs whose batch never got
    a fit file back);
  - eligible != "no", not discarded/rejected by the candidate;
  - without a hard flag that reading cannot change: below the floor (posted range), far, gig, consultancy
    without a strong brand, plain lower-level title (--all keeps them too).
Order: provisional score descending, so the best candidates are read first.
Batch size: --size, else profile.volume.batch_size, else 40. Numbering continues after the highest existing
batch-NN / fit-NN. Each batch: {"batch": "NN", "rubric": "rubric.md", "jobs": [{id, title, company, url,
location, work_model, salary, jd_path, jd_complete}]} (CONTRACT §5).
"""
import argparse
import os
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from common import batch_files, fit_files, load_profile, pget, read_json, today_date, utf8_stdout, write_json, ws_arg  # noqa: E402
import build_radar  # noqa: E402

SKIP_FLAGS = ("below", "far", "gig", "level_low")


def main(argv=None):
    utf8_stdout()
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("ws")
    ap.add_argument("--size", type=int)
    ap.add_argument("--today")
    ap.add_argument("--all", action="store_true", help="also batch jobs with hard flags (far, below, gig, level)")
    ap.add_argument("--redo-pending", action="store_true", help="re-batch jobs whose batch has no fit file yet")
    ap.add_argument("--dry-run", action="store_true")
    a = ap.parse_args(argv)
    ws = ws_arg(a.ws)
    profile = load_profile(ws)
    size = a.size or int(pget(profile, "volume.batch_size", 40) or 40)
    A = build_radar.assemble(ws, profile, today_date(a.today))
    fitted = set(A["fit"].keys())

    nums = [0]
    for f in batch_files(ws) + fit_files(ws):
        m = re.search(r"-(\d+)\.json$", os.path.basename(f))
        if m:
            nums.append(int(m.group(1)))
    fit_nums = {int(m.group(1)) for f in fit_files(ws) for m in [re.search(r"-(\d+)\.json$", os.path.basename(f))] if m}
    pending = set()
    for f in batch_files(ws):
        m = re.search(r"-(\d+)\.json$", os.path.basename(f))
        has_fit = bool(m and int(m.group(1)) in fit_nums)
        for x in (read_json(f, {}) or {}).get("jobs") or []:
            if x.get("id") and (not a.redo_pending or has_fit):
                pending.add(str(x["id"]))

    todo, skipped = [], {"read": 0, "pending": 0, "not_eligible": 0, "status": 0, "flags": 0}
    for j in A["jobs"]:   # already sorted by score
        ids = set(j["ids"])
        if ids & fitted:
            skipped["read"] += 1
            continue
        if ids & pending:
            skipped["pending"] += 1
            continue
        if j["eligible"] == "no":
            skipped["not_eligible"] += 1
            continue
        if j.get("status") in ("discarded", "rejected"):
            skipped["status"] += 1
            continue
        if not a.all and (any(j.get(k) for k in SKIP_FLAGS) or j.get("consultancy") == 2):
            skipped["flags"] += 1
            continue
        todo.append({"id": j["id"], "title": j["title"], "company": j["company"], "url": j["url"],
                     "location": j.get("location"), "work_model": j.get("work_model"), "salary": j.get("salary"),
                     "jd_path": j.get("jd_path"), "jd_complete": bool(j.get("jd_complete"))})
    n0 = max(nums) + 1
    batches = [todo[i:i + size] for i in range(0, len(todo), size)]
    width = max(2, len(str(n0 + len(batches))))
    for k, chunk in enumerate(batches):
        nn = str(n0 + k).zfill(width)
        path = os.path.join(ws, "data", "batches", f"batch-{nn}.json")
        if not a.dry_run:
            write_json(path, {"batch": nn, "rubric": "rubric.md", "jobs": chunk})
        print(f"{'would write' if a.dry_run else 'wrote'} data/batches/batch-{nn}.json ({len(chunk)} jobs)")
    print(f"to read: {len(todo)} in {len(batches)} batch(es) of up to {size} | skipped: "
          + ", ".join(f"{k} {v}" for k, v in skipped.items()))
    if not os.path.exists(os.path.join(ws, "rubric.md")):
        print("note: rubric.md is missing; run `build_radar.py rubric <ws>` before briefing analysts")


if __name__ == "__main__":
    main()
