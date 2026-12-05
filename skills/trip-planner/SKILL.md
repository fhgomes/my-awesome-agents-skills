---
name: trip-planner
description: >-
  Plan and price a trip end to end and decide between scenarios: stay straight through vs go and
  return several times vs a short stay, one listing vs a split stay across two listings, bus vs plane
  vs miles. Orchestrates the search skills (lodging-search, bus-search, flight-search, award-search)
  in parallel, normalizes every quote (same travellers, fees included, comparable class), checks the
  user's calendar and commitments, and turns it all into cost tables: transport + lodging = total,
  cost per night at the destination, marginal cost per extra night and the break-even nightly price.
  Ships scripts/trip_costs.py. Never books or pays. Use WHENEVER the user asks to "plan a trip",
  "quote a trip", "how much would it cost to stay from X to Y", "is it cheaper to stay or to go and
  come back", "compare scenarios", "should we take the bus or fly", "are miles worth it for this
  trip", "split the stay between two places", "check my calendar before we decide", "put it in a
  table with transport, lodging and total", or gives travel dates with a destination and asks what
  makes sense. Also triggers on the equivalent phrases in other languages.
---

# Trip planner

A trip decision is a comparison of **scenarios**, not a search. The user rarely asks "find me a
listing"; they ask "is it cheaper to stay for two weeks or to go twice?". This skill turns that
question into scenarios, sends the searches out in parallel, normalizes what comes back and answers
with a verdict and three small tables.

It does not search by itself. The searches live in four sibling skills, each usable on its own:

| Need | Skill | Typical sources (as of 2026-12) |
|---|---|---|
| Lodging | `lodging-search` | Booking.com, Expedia and trivago official MCP servers; Airbnb via community MCP, library or the user's browser |
| Intercity bus | `bus-search` | Buser AI pages, carrier sites and marketplaces in the user's browser |
| Cash flights | `flight-search` | Kiwi and Skiplagged MCP servers, Google Flights links |
| Miles and points | `award-search` | seats.aero MCP, airline program sites, value per 1,000 miles |

If a sibling skill is not installed, do the search with the same rules: official MCP or API first,
then the user's logged-in browser at human pace, then links the user opens and pastes back.

## 0. Ground rules

- **Never book, pay, hold a fare, redeem miles, message a host or edit the user's wishlists.** The
  deliverable is a comparison plus links. Say "nothing was booked" in every answer.
- **Prices are snapshots.** Every number carries its source and when it was seen. Say when a price
  was read before checkout ("fees may be added at payment").
- **A blank page is not "sold out".** Report `unknown` and the reason; never infer absence from a
  page that did not render.
- **Use what the user fixed.** A named carrier, class, listing or date range is a constraint, not a
  suggestion. When they say "discard that one", it leaves every table.
- **Parallel by default.** Each date, site and direction is an independent search. Fan out from the
  first message (section 4); people notice and complain when pages are opened one at a time.
- **Personal data stays out of searches.** Never put the traveller's name, document number or e-mail
  in a search box or URL. Logins are the user's own action.

## 1. Intake: eight variables

Fill them from the conversation, the user's notes and the calendar. Ask only for what is missing and
blocks the search; propose a default for the rest.

| Variable | Example | Default |
|---|---|---|
| Travellers | 2 adults | 1 adult |
| Origin and destination | home city -> destination city | — (ask) |
| Window | arrive on the 11th, leave by the 28th | — (ask) |
| Fixed points | "night bus after work on Thursday", "must be back on Monday night" | none |
| Fixed choices | carrier and class, a listing they liked, an airport | none |
| Rejections | "too expensive, drop it" | none |
| Goal | cheapest total, best value per day, least travel time, comfort | cheapest total, and show value per day too |
| Budget ceiling | R$ 4,000 for everything | none |

Model the trip as **nights**, not calendar days: nights at the destination plus nights on board (an
overnight bus or flight). "Bus Thursday night, check in Friday afternoon, check out Monday noon, bus
Monday night" is 3 lodging nights and 2 nights on board. Check-out day and the departure night are a
common gap: note where the travellers wait between check-out and an evening departure.

## 2. Calendar and commitments (before proposing dates)

When a calendar or events source is connected:

1. List events in the window plus a few days on each side. Large outputs get spilled to a file: parse
   them with a script (one line per event: start, end, recurring, title, location) instead of reading
   them whole.
2. Classify each event: **in person** (blocks travel or fixes a date), **online** (possible from the
   destination with internet), **personal date** (birthday, appointment) the user may want to be back for.
3. Flag **travel-day conflicts**: an online meeting on a check-out day with an evening departure needs
   a place with internet between check-out and departure.
4. If the user tracks talks or events elsewhere (a CFP tracker, a notes vault), check for confirmed
   commitments in the window.
5. Report it in three lines: what blocks, what moves online, what sits close to the trip.

## 3. Scenarios

Write scenarios explicitly, numbered, with every leg and stay dated. Common templates:

| Template | Shape | When it wins |
|---|---|---|
| Stay straight | out -> one long stay -> back | cheap nights; transport is the expensive part |
| Go and return N times | out -> stay -> back -> (home) -> out -> stay -> back | expensive nights, or the user must be home in the middle |
| Short stay | out -> stay only around the key dates -> back | the goal is a date (a holiday), not the whole window |
| Split stay | one window, two listings | the preferred listing is blocked on some nights, or a cheaper one covers the expensive nights |
| Mixed transport | bus one way, plane the other | a fixed time on one side (work, a meeting) |

For a split stay, ask `lodging-search` for the preferred listing's blocked nights first, then fill
only those nights with a second listing, quoted with its own exact dates.

## 4. Fan out the searches

Send independent searches at the same time, as background subagents (one per source or per
direction) and parallel browser tabs inside each.

- Give each subagent: the exact dates and directions, traveller count, fixed carrier or class, the
  quote-record format (section 5), and the rules: no login, no forms, no purchase, close only the tabs
  you created.
- **Shared browser:** a browser subagent may share the parent's tab group. Do not close your tabs
  while a browser subagent is still running; let each side create and close only its own tabs; at the
  end, list any tab you could not close so the user can close it.
- Prefer subagents that need no browser (official MCP servers, plain HTTP pages) while the parent is
  using the browser.
- When the user asks for status mid-way, answer with what has arrived ("bus fares are in, miles still
  running") instead of waiting for everything.

## 5. Normalize the quotes

Every search returns quote records (`kind`, `source`, `via`, `title`, `link`, `seen_at`, `start`,
`end`, `pax`, `price {amount, currency, scope, includes_fees}`, `award`, `availability`, `class`,
`notes`, `confidence`; full schema in `references/quote-record.md`). Before comparing:

- **Same travellers.** Convert `per_person` to the group total. A wishlist or search page may be
  saved with a different guest count than the trip: re-quote with the right one.
- **Fees in.** Lodging totals for the exact dates, cleaning and service fees included. Never multiply
  a nightly price by nights: minimum stays, weekly discounts and fixed fees make prices non-linear.
- **Like with like.** Same transport class across options (a sleeper bed is not a semi-sleeper seat).
  Same direction and date.
- **Door to door.** Add transfers that one option needs and another does not: a distant airport, a
  stop at a gas station instead of the terminal, a taxi at 5 a.m.
- **Miles.** Value a redemption against the cheapest real alternative for that leg (often the bus),
  not only against the cash flight (see `award-search`).

## 6. Compute

Put the normalized numbers in a JSON file and run the bundled calculator:

```bash
python scripts/trip_costs.py scenarios.json          # Markdown tables
python scripts/trip_costs.py scenarios.json --json   # for further processing
```

Input format: `references/scenarios-example.json` (three scenarios, one of them a split stay). It
prints, per scenario and lodging option: transport, lodging, total, nights, cost per night at the
destination and the gap to the cheapest; then the cheapest total, the best value per night, the
marginal cost per extra night between scenarios and, for scenarios over the same window, the
**break-even nightly price**: the extra round trip only pays off when a night costs more than
(extra transport / nights avoided). That one line usually settles "stay or go twice".

## 7. Present

Order of the answer:

1. **Verdict in bold, first line.** "Staying straight through is the cheapest per day; the short stay
   is the cheapest total."
2. **Transport table:** leg, date, price per person, which scenarios use it, totals for the group.
3. **Lodging table:** listing (short human name, rating), total for each window with fees, for N guests.
4. **Totals table:** scenario x lodging option -> transport + lodging = total, per night, vs cheapest.
5. **One-line insights:** break-even price, marginal cost per extra night, the cheapest option per
   scenario.
6. **Caveats inline:** price not seen at checkout, guest count, a distant airport, bag not included, a
   look-alike listing name, scarcity ("2 seats left").
7. **Calendar summary** (section 2) if dates were in question.
8. "Nothing was booked." plus the links.

Use human names for listings and carriers in the chat, never internal IDs. Keep at most three
options per decision with their tradeoffs; a top-10 list is not a decision.

When the user keeps notes, save the result as dated update sections, newest first, with the current
one marked as current; earlier sections stay as history.

## 8. Iterate

Users refine in short messages: "it's this carrier", "use the places we actually stayed", "drop the
expensive one", "what about the plane?", "add a third scenario". Each one changes the inputs, not the
method: update the scenarios file, re-run only the searches whose inputs changed, re-run the
calculator, present again with the verdict first.

## 9. Gotchas

| Symptom | Cause | Fix |
|---|---|---|
| Totals look too low | nightly price x nights, or per-person fare not multiplied | use exact-date totals with fees; convert per person to group |
| Split stay misses a night | segments compared by calendar days | segment `to` of one = `from` of the next; the calculator warns on gaps and overlaps |
| "Go twice" looks cheap | the nights at home were not counted as the goal | compare over the same window; read the break-even line |
| A listing "has no availability" | the page did not render | re-check; report unknown |
| Miles "worth it" but bus is cheaper | redemption valued only against the cash flight | value against the cheapest real alternative |
| Subagent lost its tabs | parent closed tabs in the shared group | close tabs only after browser subagents finish |
| Calendar output too big to read | MCP output spilled to a file | parse the file with a script |

## 10. Hand-off

Finish with links the user can open to book, the date and time the prices were seen, and what to
re-check before paying (fees at checkout, seat class, cancellation terms). Booking is the user's.
