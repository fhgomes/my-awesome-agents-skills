# trip-planner

Plan and price a trip by comparing scenarios — stay straight vs go and return several times vs a short stay, one listing vs a split stay, bus vs plane vs miles — and answer with a verdict and cost tables.

## Purpose

Travel questions are rarely "find me a place"; they are "is it cheaper to stay two weeks or to go twice?". This skill turns the question into dated scenarios, fans the searches out in parallel to the search skills, normalizes every quote (same travellers, fees included, comparable class, door to door) and computes the answer. It never books.

## Features

- **Intake in eight variables** and a nights-based model (nights at the destination + nights on board)
- **Calendar check** — in-person vs online commitments, travel-day conflicts, personal dates
- **Scenario templates** — stay straight, go and return N times, short stay, split stay, mixed transport
- **Parallel fan-out** — subagents and browser tabs, with the shared-browser rules that avoid lost tabs
- **Normalization rules** — group totals, fees in, like-with-like class, transfers, miles against the real alternative
- **`scripts/trip_costs.py`** — stdlib calculator: totals, cost per night, marginal cost per extra night, break-even nightly price, gap/overlap warnings
- **Presentation contract** — verdict first, three tables, inline caveats, "nothing was booked"

## Quick Start

```
"Is it cheaper to stay from the 11th to the 28th or to go twice?"
"Quote the trip with the night bus and the two places we liked, and check my calendar"
"Are miles worth it for this trip or is the bus better?"
```

```bash
python scripts/trip_costs.py references/scenarios-example.json
```

## See Also

- [SKILL.md](SKILL.md) — full procedure
- [lodging-search](../lodging-search/), [bus-search](../bus-search/), [flight-search](../flight-search/), [award-search](../award-search/) — the search skills it orchestrates (each works on its own)
