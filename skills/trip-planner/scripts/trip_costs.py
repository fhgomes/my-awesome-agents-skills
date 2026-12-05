#!/usr/bin/env python3
"""Compare trip scenarios: transport + lodging = total, cost per night, break-even.

Stdlib only. Reads a JSON file that describes the scenarios and the lodging
options quoted for each, and prints Markdown tables (or JSON with --json).

Input shape (see ../references/scenarios-example.json for a full example):

{
  "currency": "BRL",
  "pax": 2,
  "scenarios": [
    {
      "name": "Stay straight",
      "transport": [
        {"label": "Night bus out", "per_person": 320.00, "overnight": true},
        {"label": "Night bus back", "per_person": 350.00, "overnight": true}
      ],
      "extras": [{"label": "Taxi to the terminal", "total": 60}],
      "lodging_options": [
        {"name": "Studio A", "segments": [
          {"label": "Studio A", "from": "2027-03-05", "to": "2027-03-22", "total": 2100}
        ]},
        {"name": "Split A + B", "segments": [
          {"label": "Studio A", "from": "2027-03-05", "to": "2027-03-15", "total": 1650},
          {"label": "Room B",   "from": "2027-03-15", "to": "2027-03-22", "total": 720}
        ]}
      ]
    }
  ]
}

A scenario that goes home between stays sets "gaps_expected": true so the
gap between its segments is not reported as missing lodging.

Prices: transport legs take "per_person" (multiplied by pax) or "total".
Lodging segments take "total" for the exact dates and guest count, fees
included (a nightly price times nights is NOT the same: cleaning fees,
minimum nights and weekly discounts make prices non-linear).

Outputs, per scenario and lodging option: transport, lodging, total, nights
at the destination, nights on board (overnight legs), cost per night at the
destination, and the gap to the cheapest. Across scenarios: the cheapest
total, the best cost per night, the marginal cost per extra night, and the
break-even nightly price at which fewer nights plus more transport wins.

Usage:
  python trip_costs.py scenarios.json
  python trip_costs.py scenarios.json --json
"""
from __future__ import annotations

import argparse
import json
import sys
from datetime import date


def _money(v: float, cur: str) -> str:
    s = f"{v:,.2f}"
    return f"{cur} {s}"


def _nights(seg: dict) -> int:
    d1 = date.fromisoformat(seg["from"])
    d2 = date.fromisoformat(seg["to"])
    n = (d2 - d1).days
    if n <= 0:
        raise ValueError(f"segment {seg.get('label')!r}: 'to' must be after 'from'")
    return n


def _check_gaps(segments: list[dict]) -> list[str]:
    """Warn when consecutive segments leave a gap or overlap."""
    warns = []
    segs = sorted(segments, key=lambda s: s["from"])
    for a, b in zip(segs, segs[1:]):
        if a["to"] < b["from"]:
            warns.append(f"gap: no lodging between {a['to']} and {b['from']}")
        elif a["to"] > b["from"]:
            warns.append(f"overlap: {a.get('label')} and {b.get('label')} both cover {b['from']}..{a['to']}")
    return warns


def _transport_total(sc: dict, pax: int) -> tuple[float, int]:
    total, on_board = 0.0, 0
    for leg in sc.get("transport", []):
        if "total" in leg:
            total += float(leg["total"])
        elif "per_person" in leg:
            total += float(leg["per_person"]) * pax
        else:
            raise ValueError(f"transport leg {leg.get('label')!r} needs 'per_person' or 'total'")
        if leg.get("overnight"):
            on_board += 1
    for ex in sc.get("extras", []):
        total += float(ex["total"])
    return total, on_board


def evaluate(data: dict) -> dict:
    pax = int(data.get("pax", 1))
    rows = []
    for sc in data["scenarios"]:
        t_total, on_board = _transport_total(sc, pax)
        for opt in sc.get("lodging_options", []):
            segs = opt["segments"]
            span = (min(x["from"] for x in segs), max(x["to"] for x in segs))
            lodging = sum(float(s["total"]) for s in segs)
            nights = sum(_nights(s) for s in segs)
            total = t_total + lodging
            rows.append({
                "scenario": sc["name"],
                "lodging_option": opt["name"],
                "transport": round(t_total, 2),
                "lodging": round(lodging, 2),
                "total": round(total, 2),
                "nights": nights,
                "nights_on_board": on_board,
                "per_night": round(total / nights, 2),
                "lodging_per_night": round(lodging / nights, 2),
                "span": span,
                "warnings": [] if sc.get("gaps_expected") else _check_gaps(segs),
            })
    if not rows:
        raise ValueError("no scenario has lodging_options")
    cheapest = min(r["total"] for r in rows)
    for r in rows:
        r["vs_cheapest"] = round(r["total"] - cheapest, 2)

    # Best row per scenario (cheapest lodging option) for the cross-scenario view.
    best: dict[str, dict] = {}
    for r in rows:
        if r["scenario"] not in best or r["total"] < best[r["scenario"]]["total"]:
            best[r["scenario"]] = r

    pairs = []
    scs = list(best.values())
    for a in scs:
        for b in scs:
            if a is b:
                continue
            extra_nights = a["nights"] - b["nights"]
            if extra_nights <= 0:
                continue
            extra_transport = b["transport"] - a["transport"]
            pair = {
                "more_nights": a["scenario"],
                "fewer_nights": b["scenario"],
                "extra_nights": extra_nights,
                "marginal_cost_per_extra_night": round((a["total"] - b["total"]) / extra_nights, 2),
            }
            if extra_transport > 0 and a["span"] == b["span"]:
                # Same overall window: the extra round trip replaces nights at the
                # destination, so fewer nights wins only if a night costs more than this.
                pair["break_even_night_price"] = round(extra_transport / extra_nights, 2)
            pairs.append(pair)

    return {
        "currency": data.get("currency", ""),
        "pax": pax,
        "rows": rows,
        "best_per_scenario": list(best.values()),
        "cheapest_total": min(rows, key=lambda r: r["total"]),
        "best_per_night": min(rows, key=lambda r: r["per_night"]),
        "pairs": pairs,
    }


def to_markdown(res: dict) -> str:
    cur = res["currency"]
    m = lambda v: _money(v, cur)  # noqa: E731
    out = []
    out.append(f"Prices for {res['pax']} traveller(s), fees included as quoted.\n")
    out.append("| Scenario | Lodging | Transport | Lodging total | **Total** | Nights | Per night at destination | vs cheapest |")
    out.append("|---|---|---:|---:|---:|---:|---:|---:|")
    for r in sorted(res["rows"], key=lambda r: (r["scenario"], r["total"])):
        out.append(
            f"| {r['scenario']} | {r['lodging_option']} | {m(r['transport'])} | {m(r['lodging'])} | "
            f"**{m(r['total'])}** | {r['nights']} | {m(r['per_night'])} | "
            f"{'cheapest' if r['vs_cheapest'] == 0 else '+' + m(r['vs_cheapest'])} |"
        )
    out.append("")
    out.append("**Side by side (cheapest lodging per scenario)**\n")
    out.append("| Scenario | Total | Nights | Nights on board | Per night |")
    out.append("|---|---:|---:|---:|---:|")
    for r in sorted(res["best_per_scenario"], key=lambda r: r["total"]):
        out.append(f"| {r['scenario']} ({r['lodging_option']}) | {m(r['total'])} | {r['nights']} | "
                   f"{r['nights_on_board']} | {m(r['per_night'])} |")
    out.append("")
    c, p = res["cheapest_total"], res["best_per_night"]
    out.append(f"- Cheapest total: **{c['scenario']} / {c['lodging_option']}** at {m(c['total'])}.")
    out.append(f"- Best value per night at the destination: **{p['scenario']} / {p['lodging_option']}** "
               f"at {m(p['per_night'])} per night.")
    for pr in res["pairs"]:
        mc = pr["marginal_cost_per_extra_night"]
        if mc < 0:
            line = (f"- {pr['more_nights']} gives {pr['extra_nights']} more night(s) than {pr['fewer_nights']} "
                    f"and is still cheaper overall")
        else:
            line = (f"- {pr['more_nights']} gives {pr['extra_nights']} more night(s) than {pr['fewer_nights']} "
                    f"for {m(mc)} per extra night")
        if "break_even_night_price" in pr:
            line += (f"; {pr['fewer_nights']} only pays off when a night costs more than "
                     f"{m(pr['break_even_night_price'])}")
        out.append(line + ".")
    warns = [(r["scenario"], r["lodging_option"], w) for r in res["rows"] for w in r["warnings"]]
    if warns:
        out.append("")
        out.append("**Warnings**")
        for s, o, w in warns:
            out.append(f"- {s} / {o}: {w}")
    return "\n".join(out)


def main() -> int:
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    ap.add_argument("file", help="scenarios JSON file ('-' for stdin)")
    ap.add_argument("--json", action="store_true", help="print JSON instead of Markdown")
    a = ap.parse_args()
    raw = sys.stdin.read() if a.file == "-" else open(a.file, encoding="utf-8").read()
    try:
        res = evaluate(json.loads(raw))
    except (ValueError, KeyError) as e:
        print(f"error: {e}", file=sys.stderr)
        return 2
    print(json.dumps(res, indent=2, ensure_ascii=False) if a.json else to_markdown(res))
    return 0


if __name__ == "__main__":
    sys.exit(main())
