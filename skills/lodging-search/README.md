# lodging-search

Quote lodging for exact dates and guests across Airbnb, Booking.com, Expedia / Hotels.com / Vrbo, trivago, Google Hotels, Decolar / Despegar and Hostelworld, and return normalized quote records.

## Purpose

Lodging prices are easy to get wrong: per-night prices hide cleaning and service fees, wishlists quietly keep their own guest count, a free-looking calendar day refuses check-in, and a split stay is never "price per night x nights". This skill routes each site to its most reliable source (official MCP connector first, scraping last), quotes the exact window and guest count, and hands back comparable records with the source and the time each price was seen. It never books, pays, messages a host or edits the user's lists.

## Features

- **Route table per site** — Booking.com, Expedia and trivago official MCP connectors; Airbnb via the community openbnb MCP, `pyairbnb`, a read-only logged-in browser recipe, or pasted links; Google Hotels via SerpApi or `stays`; low-confidence routes for Vrbo, Decolar/Despegar and Hostelworld. Each with confidence and the date it was verified
- **Airbnb browser recipe** — room-page URL parameters as the quoting primitive, "Total:" anchored reads, room IDs from wishlists, month availability from day-button aria-labels (multilingual), past stays and the amount paid (user's own account, read-only)
- **Split stays** — find the preferred listing's blocked nights, probe its real check-in/checkout limits, fill the gap with another listing, re-quote every segment with its exact dates, present as segments
- **Comparison rules** — total with fees for the exact dates and guests, per-night average, cancellation, distance to the place that matters, rating with review count; drop rejected options
- **Quote records** — one shared schema (`kind: lodging`) with `seen_at`, `via` and `confidence`, ready for a trip planner
- **Gotchas and guardrails** — browser automation traps (blocked outputs with query strings, detached-on-navigation, viewport-dependent coordinates, shared tab groups), ToS-aware limits, freshness checklist

## Quick Start

```
"Quote my Airbnb favorites for 2 adults, check-in YYYY-MM-DD, check-out YYYY-MM-DD"
"How much would the places we stayed in last year cost for these dates?"
"My favorite is blocked for 4 nights in the middle - split the stay with another place"
"Find a hotel within 1 km of <venue> on Booking and trivago, free cancellation"
```

Optional connectors (install what you use):

```bash
claude mcp add trivago --transport http https://mcp.trivago.com/mcp
claude mcp add --transport http expedia https://www.expedia.com/mcp
claude mcp add airbnb -- npx -y @openbnb/mcp-server-airbnb
```

The Booking.com connector is documented for Claude web/desktop/mobile; see `references/connectors.md` for the Claude Code check.

## See Also

- [SKILL.md](SKILL.md) — route table, procedure, output schema, gotchas, freshness
- [references/airbnb.md](references/airbnb.md) — openbnb, pyairbnb and the browser recipe with JS snippets
- [references/connectors.md](references/connectors.md) — Booking.com, Expedia, trivago
- [references/google-hotels.md](references/google-hotels.md) — SerpApi and `stays`
- [references/other-sites.md](references/other-sites.md) — Vrbo, Decolar/Despegar, Hostelworld, ToS notes
- [references/split-stay.md](references/split-stay.md) — split-stay procedure and presentation
- [references/browser-gotchas.md](references/browser-gotchas.md) — browser automation traps
- Companion skills (optional): `trip-planner`, `bus-search`, `flight-search`, `award-search`
