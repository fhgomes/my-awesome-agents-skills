# bus-search

Find, compare and quote intercity bus trips — Brazil first, with notes for Latin America, Europe and the US — without buying anything.

## Purpose

Bus fares live on marketplaces that mostly block bots, carrier storefronts that only render in a real browser, and partner-only APIs. This skill picks a ToS-respecting route per source, proves which date each fare belongs to, normalizes seat classes to the ANTT comfort levels so a sleeper is never compared with a basic seat, and returns dated quote records (one per person, date and direction) that a trip planner can add up. It also weighs an overnight sleeper bus against a hotel night.

## Features

- **Route table** — Buser agent Markdown and dated route pages over plain HTTP, ClickBus by deep link only (its ToS forbids extraction), carrier storefronts in the user's browser at human pace, 403-only marketplaces, and partner APIs/MCP (Distribusion, Busbud, Flix, Omio) when the user brings a key; with confidence and verification dates
- **Carrier-site recipe** — date in the URL, render wait, split the page per trip card, read the applied date back (sites may show another date without warning), parallel per-date collection
- **Seat-class normalization** — ANTT levels A–E with recline and pitch minimums, a marketing-name map with confidence, `solo` and `double_deck` flags
- **Overnight bus as a saved hotel night** — when it counts (sleeper class, usable arrival time, safe boarding and arrival points) and the comparison formula
- **Fare behavior** — free pricing, dynamic pricing, the 30-day minimum sales window, holiday peaks; sourced items separated from assumptions
- **Passenger rules (Brazil)** — baggage, refunds, rebooking, delay rights and gratuities from the ANTT passenger guide
- **Guardrails** — never buy, never store passenger documents, no bulk scraping, no disallowed `/api/` paths, charter (fretamento) trips labeled
- **Gotchas and freshness** — symptom → cause → fix table and the facts to re-verify

## Quick Start

```
"Find an overnight sleeper bus from Curitiba to Florianópolis on the 12th and back on the 18th, 2 people"
"Is the night bus worth it instead of paying a hotel night?"
"Compare the sleeper fares of these three dates on Buser and the carrier's site"
```

The agent maps the route's terminals and operators, collects each date and direction in parallel (Buser over HTTP, carrier sites in the user's browser), verifies every list's date, normalizes classes, and returns a table of quote records with deep links. Nothing is booked.

## Layout

```
SKILL.md                              ground rules, route table, procedure, comparison, output, gotchas, freshness
references/buser.md                   agent Markdown, dated route pages, charter labeling
references/carrier-sites.md           real-browser recipe and parser, notes per carrier group
references/marketplaces-brazil.md     ClickBus, Quero Passagem, DeÔnibus, Buson, CheckMyBus
references/seat-classes.md            ANTT levels, older spec, marketing-name map, comparison rules
references/passenger-rules-brazil.md  ANTT passenger guide summary
references/fares-and-timing.md        fare behavior and the overnight-vs-hotel heuristic
references/outside-brazil.md          Flix, Busbud, Omio, Distribusion, Wanderu, EU 181/2011
```

## See Also

- [SKILL.md](SKILL.md) — full procedure
- `trip-planner`, `lodging-search`, `flight-search`, `award-search` — the rest of the travel suite
