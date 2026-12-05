# flight-search

Find and compare cash airfares and return them as dated, sourced quote records. Never books.

## Purpose

Answer "how much does it cost to fly, and which option is really cheapest door to door" without
wasting time on data sources that no longer work. The skill routes each need (specific dates,
flexible dates, what Google shows) to the best keyless or free source available in 2026, adds the
costs that fare lists hide (bags, transfers to secondary airports, one-way vs round-trip shape,
per-person vs total), and hands the user a link to check the result themselves.

## Features

- **Route table** — Kiwi.com MCP, Skiplagged MCP price calendars, Google Flights `?q=` links, fli
  per-date sweeps, SerpApi `google_flights` free tier, Travelpayouts cached month calendars, Duffel
- **What died in 2026** — Amadeus Self-Service (shut down 2026-07-17), Google Flights calendar
  endpoints over plain HTTP (signed header since 2026-08), Kiwi Tequila (invitation-only)
- **Procedure** — airports per city with ground transfer cost and time in the total, date
  flexibility, direct vs connecting, departure-time fit, bags, per person vs total, one-way vs
  round trip
- **Logged-in browser fallback** — Google Flights in parallel tabs, prices read from page text,
  applied dates and passengers verified before quoting
- **Risk labelling** — self-transfer and hidden-city itineraries are shown with their risks and
  never recommended by default
- **Quote records** — one JSON shape shared with the other travel skills, with `seen_at`, source,
  scope and confidence
- **Gotchas and freshness** — symptom/cause/fix table and dated facts to re-verify

## Quick Start

```
"Find the cheapest flight from Lisbon to Barcelona on March 10, evening only, for 2 adults"
"Which week in April is cheapest to fly London to Milan and back?"
"Is there a direct flight, and is it worth it with a checked bag?"
```

The agent queries the MCP/API sources in parallel, adds bags and airport transfers, and returns a
short verdict, a comparison table and quote records with links.

## Layout

```
SKILL.md                         # ground rules, route table, procedure, output, gotchas, freshness
references/sources.md            # per-source parameters, limits, traps, dead sources
references/google-flights-browser.md  # logged-in browser fallback and page-text parsing
references/comparing-fares.md    # bags, transfers, one-way vs round trip, self-transfer, hidden city
```

## See Also

- [SKILL.md](SKILL.md) — full procedure
- `award-search` — miles and points, value per 1,000 miles against the real alternative
- `trip-planner` — whole-trip scenarios and cost tables
- `bus-search` — intercity buses
