# award-search

Find what a flight costs in miles or points, and decide whether redeeming beats paying cash, measured against what the trip would really cost without miles.

## Purpose

Award calculators usually stop at "miles vs the airline's cash fare". That misleads when the traveler would otherwise take a bus, drive, or fly from another airport. This skill finds award prices (seats.aero MCP, or read-only recipes for Smiles, Azul Fidelidade and LATAM Pass), then values each redemption per 1,000 miles against both the cash fare and the cheapest real alternative, and compares the result with what the miles cost to acquire. It returns quote records and a verdict; it never buys miles, transfers points or issues tickets.

## Features

- **Route table** — seats.aero MCP (keyless cached tier within 60 days, covers Smiles and Azul; Pro for live search and alerts), manual recipes per Brazilian program, deep links plus a user-pasted price as the fallback, notes for other programs
- **Program recipes** — Smiles (epoch-millisecond date at local noon and how to verify it, cash price on the same card, neighbour-days strip, boarding tax after a confirm step), Azul Fidelidade (MM/DD/YYYY, `cc=PTS` vs `cc=BRL` for points and cash), LATAM Pass (login is the user's own action)
- **Valuation** — value per 1,000 against the cash flight and the real alternative, acquisition-cost references dated mid-2026, rule-of-thumb thresholds with sources, sunk vs bought miles, expiry, club prices
- **`scripts/miles_value.py`** — stdlib calculator: cash, taxes, miles, optional alternative and acquisition cost in, values and a verdict out (text or JSON)
- **Gotchas and freshness** — off-by-one dates, per-person vs per-party scopes, cached data, login walls, what to re-verify and when

## Quick Start

```
"Is it worth using 30,000 Azul points for this flight, or should I take the bus?"
"Search Smiles and Azul award prices for these dates and tell me which ones are good"
"How much is each 1,000 miles worth on this redemption?"
```

```bash
python scripts/miles_value.py --cash 650 --taxes 40 --miles 30000 --alt 260 --acq 16
python scripts/miles_value.py --cash 1200 --taxes 60 --miles 50000 --program smiles --json
python scripts/miles_value.py --help
```

## See Also

- [SKILL.md](SKILL.md) — ground rules, route table, procedure, output, gotchas
- [references/](references/) — seats.aero, Smiles, Azul Fidelidade, LATAM Pass, valuation, other programs
- `flight-search` (cash fares), `bus-search` (the cheap alternative), `trip-planner` (whole-trip scenarios), when installed
