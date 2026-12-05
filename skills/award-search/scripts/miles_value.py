#!/usr/bin/env python3
"""Value a miles/points redemption per 1,000 miles and give a verdict.

    value per 1,000 = (reference cash cost - cash paid on the award) / miles * 1000

The reference is computed twice:
  * against the cash fare of the same flight (what the airline would charge), and
  * against the cheapest REAL alternative for the same trip (bus, car, another
    flight), when --alt is given. The lower of the two is the value you actually
    capture, because the miles only replace what you would otherwise have paid.

The verdict compares that captured value with what 1,000 miles cost you to
acquire (--acq), or with a dated default for a few programs (--program).

All money arguments must share one currency and one scope (all per person, or
all for the whole party). "taxes" means every cash amount paid on the award:
boarding tax, fees, and the cash part of a miles+money fare.

Examples:
    python miles_value.py --cash 650 --taxes 40 --miles 30000
    python miles_value.py --cash 650 --taxes 40 --miles 30000 --alt 260 --acq 16
    python miles_value.py --cash 1200 --taxes 60 --miles 70000 --program smiles --json
    python miles_value.py --cash 500 --taxes 45 --miles 40000 --acq 16 --expiring

Exit code 0 = verdict printed, 2 = bad input. Standard library only.
"""

import argparse
import json
import sys

# Acquisition-cost references per 1,000 miles, in BRL, as of mid-2026.
# They move with bonus-transfer promotions and club membership: pass --acq with
# the user's real cost whenever it is known. Sources: references/valuation.md.
DEFAULT_ACQ = {
    "smiles": 16.0,
    "azul": 14.0,
    "latam": 26.0,
}
DEFAULT_ACQ_NOTE = "default acquisition cost (BRL per 1,000, as of mid-2026); pass --acq to override"


def per_thousand(reference, taxes, miles):
    return (reference - taxes) / miles * 1000.0


def verdict(captured, acq, good_ratio, expiring):
    if captured <= 0:
        return "pay cash", "the cash paid on the award already meets or exceeds the reference cost"
    if expiring:
        return "redeem", "the miles would expire unused; any positive value beats losing them"
    if acq is None:
        return "undetermined", "no acquisition cost given (use --acq or --program)"
    if captured < acq:
        return "pay cash", f"captured value {captured:.2f} is below the acquisition cost {acq:.2f}"
    if captured < acq * good_ratio:
        return ("marginal", f"captured value {captured:.2f} is between the acquisition cost {acq:.2f} "
                f"and {good_ratio:.2f}x it; redeem only with idle miles and no better use in sight")
    return "redeem", f"captured value {captured:.2f} is at least {good_ratio:.2f}x the acquisition cost {acq:.2f}"


def build_parser():
    p = argparse.ArgumentParser(
        description="Value a miles/points redemption per 1,000 miles against the cash fare, "
                    "the cheapest real alternative, and the cost of acquiring the miles.")
    p.add_argument("--cash", type=float, required=True,
                   help="cash fare of the same flight (same cabin, date, bag rules)")
    p.add_argument("--taxes", type=float, default=0.0,
                   help="all cash paid on the award: taxes, fees, cash part of miles+money (default 0)")
    p.add_argument("--miles", type=float, required=True, help="miles or points required")
    p.add_argument("--alt", type=float,
                   help="cost of the cheapest real alternative for the same trip (bus, car, other flight)")
    p.add_argument("--acq", type=float,
                   help="what 1,000 miles cost the user to acquire (buy, transfer, club)")
    p.add_argument("--program", choices=sorted(DEFAULT_ACQ),
                   help="use a dated default acquisition cost (BRL) when --acq is not given")
    p.add_argument("--good-ratio", type=float, default=1.5,
                   help="captured value must reach acq x this to count as a clear 'redeem' (default 1.5)")
    p.add_argument("--expiring", action="store_true",
                   help="the miles expire before any other planned use (their alternative value is zero)")
    p.add_argument("--currency", default="BRL", help="label only; no conversion is done (default BRL)")
    p.add_argument("--json", action="store_true", help="print a JSON object instead of text")
    return p


def main(argv=None):
    args = build_parser().parse_args(argv)
    if args.miles <= 0:
        print("error: --miles must be positive", file=sys.stderr)
        return 2
    if args.cash < 0 or args.taxes < 0 or (args.alt is not None and args.alt < 0):
        print("error: money amounts cannot be negative", file=sys.stderr)
        return 2

    acq, acq_source = args.acq, "user" if args.acq is not None else None
    if acq is None and args.program:
        acq, acq_source = DEFAULT_ACQ[args.program], DEFAULT_ACQ_NOTE
        if args.currency.upper() != "BRL":
            print("warning: program defaults are in BRL; pass --acq for other currencies", file=sys.stderr)

    vs_cash = per_thousand(args.cash, args.taxes, args.miles)
    vs_alt = per_thousand(args.alt, args.taxes, args.miles) if args.alt is not None else None
    if vs_alt is not None and vs_alt < vs_cash:
        captured, binding = vs_alt, "alternative"
    else:
        captured, binding = vs_cash, "cash fare"

    word, reason = verdict(captured, acq, args.good_ratio, args.expiring)
    result = {
        "currency": args.currency,
        "value_per_1000_vs_cash": round(vs_cash, 2),
        "value_per_1000_vs_alternative": None if vs_alt is None else round(vs_alt, 2),
        "captured_value_per_1000": round(captured, 2),
        "binding_reference": binding,
        "acquisition_cost_per_1000": acq,
        "acquisition_cost_source": acq_source,
        "cash_saved": round((args.alt if binding == "alternative" else args.cash) - args.taxes, 2),
        "verdict": word,
        "reason": reason,
    }

    if args.json:
        print(json.dumps(result, indent=2))
        return 0

    c = args.currency
    print(f"Value per 1,000 vs cash fare       : {vs_cash:8.2f} {c}")
    if vs_alt is not None:
        print(f"Value per 1,000 vs real alternative: {vs_alt:8.2f} {c}")
    print(f"Captured value per 1,000           : {captured:8.2f} {c}  (binding reference: {binding})")
    if acq is not None:
        print(f"Acquisition cost per 1,000         : {acq:8.2f} {c}  ({acq_source})")
    print(f"Cash actually saved                : {result['cash_saved']:8.2f} {c}")
    print(f"Verdict: {word.upper()} - {reason}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
