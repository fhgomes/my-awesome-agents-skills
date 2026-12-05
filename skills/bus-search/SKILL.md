---
name: bus-search
description: >-
  Find, compare and quote intercity bus trips, Brazil first (Buser, ClickBus, Quero Passagem,
  DeÔnibus, Buson and the carriers' own sites), with notes for the rest of Latin America, Europe and
  the US (Flix, Busbud, Omio, Distribusion, Wanderu). Normalizes seat classes to the ANTT comfort
  levels so a sleeper is never compared with a basic seat, weighs an overnight sleeper bus as a saved
  hotel night, and returns dated quote records (one per person, date and direction) with the source,
  boarding and arrival points, and confidence. Use WHENEVER the user asks to "find a bus from X to
  Y", "how much is the bus", "bus fares for these dates", "overnight bus", "night bus", "sleeper
  bus", "is the night bus worth it instead of a hotel", "compare bus companies", "which bus terminal
  does it leave from", "cheapest bus on the 20th or the 21st", "check ClickBus / Buser / FlixBus /
  Busbud / Omio", "bus vs plane", or hands over a bus route as part of trip planning. Never buys a
  ticket. Also triggers on the equivalent phrases in other languages.
---

# Intercity bus search

A bus quote is only useful when it names the date it belongs to, the seat class in a comparable
vocabulary, the real boarding and arrival points, and when it was seen. This skill gets those four
things from sources that tolerate an agent, and says plainly where it could not.

## 0. Ground rules

- **Never buy, hold a seat, log in for the user, or fill a passenger form.** Hand off with a link to
  the trip or route page. The human pays.
- **Never ask for, type or store passenger documents.** Brazilian tickets are nominal and need a
  CPF (or another ID); the user types it at checkout. Do not keep it in notes, files or memory.
- **A blank page, a challenge page, a "loading" shell or an empty list is not "no availability".**
  Report `availability: unknown` with the reason.
- **Prices are snapshots.** Every quote carries `seen_at` and the source. Say "listing price, not
  seen at checkout" unless you actually reached the payment summary (you normally do not): boarding
  fees and service fees may be added there.
- **Low volume, human pace.** One page every few seconds, one user-initiated search, then stop. No
  price-monitoring loops, no bulk scraping, no proxies or stealth headless browsers, no CAPTCHA or WAF
  bypass, no cookie export/import, never read browser profile files on disk.
- **Respect robots.txt and ToS.** Never call `/api/`, `/reserva` or other paths a site disallows,
  even if they would return JSON. Prefer official MCP/API, then published agent-friendly content,
  then the user's own browser. ClickBus ToS forbids automated extraction: deep link only, or one
  lookup in the user's browser at human pace.
- **Label charter trips.** A trip sold as "fretamento" (charter via a platform, e.g. many Buser trips)
  is not a regular line: different refund rules, boarding often at a private point, and exposed to
  regulatory disputes. Say so in `notes`.
- **Work in parallel.** Each date and each site is independent: run them in parallel tabs or
  subagents. Each worker creates and closes only its own tabs; never close tabs while a browser
  subagent is still running.
- Browser JS outputs that contain query strings may be blocked by the browser tool: return text,
  IDs and paths, never full URLs with `?...`.

## 1. Route table (as of 2026-12)

Which source for which question. Confidence refers to the access route, not to price accuracy.

| Source | What it gives | Route for an agent | Confidence | Verified |
|---|---|---|---|---|
| **Buser** `/ai/onibus/{o}/{d}.md` + `/llms.txt` | Markdown list of real trips: date, time, operator, class, price, seats left, boarding point, trip link. Only the next ~2-3 days. | Plain HTTP. Published for agents (content signal allows search and AI input, not training). | High | 2026-12 |
| **Buser** route page `/onibus/{o}/{d}?ida=YYYY-MM-DD` | Server-rendered table for the requested date: operator, departure, boarding point, arrival, duration, class, price, seats left. Covers Buser's charter trips and its marketplace of regular carriers. | Plain HTTP. Always confirm which date the list refers to. Recipe: [references/buser.md](references/buser.md). | High | 2026-12 |
| **ClickBus** (largest BR marketplace, 300+ carriers) | Route pages exist, but the trip list is rendered client-side. | **Deep link the user**, or one lookup in the user's real browser. ToS clause 2.5 forbids automated extraction. No public API (B2B contracts; its AI channels are closed partnerships). | High | 2026-12 |
| **Carrier sites** (white-label storefronts, JCA group, Águia Branca, Guanabara group, Eucatur, ...) | Full fare list per date, including carriers absent from Buser. | **User's real browser** (logged out is enough), human pace, date in the URL where supported, read the applied date back. Recipe: [references/carrier-sites.md](references/carrier-sites.md). | Medium-High | 2026-12 |
| **Quero Passagem**, **DeÔnibus**, **Buson** | Marketplaces with 300+ carriers each. | Plain HTTP gets 403 (DeÔnibus, Buson) or no trips (Quero Passagem). User's browser or deep link. Never bypass the 403. [references/marketplaces-brazil.md](references/marketplaces-brazil.md). | Medium | 2026-12 |
| **CheckMyBus** | Meta-search; operator and terminal list per route. Dates near today only, prices in USD. | Plain HTTP worked; use it to discover which operators and terminals serve a route, not for fares. | Medium | 2026-12 |
| **Distribusion Retailer MCP** | Official MCP: locations, connections, vacancy, seat map, price calendar, checkout link. 200+ BR carriers; owns the dominant BR ticketing back end since 2026-10. | Only if the user already has a partner `api-key`. Enterprise, server-to-server. | High (exists) | 2026-12 |
| **Busbud API**, **Flix partner API**, **Omio B2B API** | Distribution APIs (Busbud also owns Buson in BR and Recorrido in CL/PE). | Only with the user's own partner credentials. See [references/outside-brazil.md](references/outside-brazil.md). | High (exist) | 2026-12 |
| **Rome2Rio** | Routes and *indicative* prices, no live fares. | Planning only ("is there a bus at all, roughly how much"). | Medium | 2026-12 |

Naming facts that trip agents up:

- **"Brasil By Bus" is DeÔnibus's old name** (renamed 2014), not a carrier group.
- **Real Expresso is part of Grupo Guanabara**; its site redirects to the Guanabara storefront.
- **Guichê Virtual is now Buson** (owned by Busbud since 2024-03); the old domain redirects.
- **Itapemirim** lines have changed operators since its bankruptcy; final status as of 2026-12 is
  unverified. Show the operating company the seller shows, not the brand the user remembers.
- One storefront often sells several brands of the same group, and a listing can say "operated by"
  another company. Record the operator, not only the storefront.

Default tier order for a Brazilian route and date:

1. Date within ~3 days: Buser `/ai/` Markdown.
2. Any date: Buser route page with `?ida=` over plain HTTP.
3. Carrier(s) the user names, or the main carriers of the route (from CheckMyBus or the Buser and
   ClickBus route pages): their own site in the user's browser.
4. Deep links to ClickBus / Quero Passagem for the user to check the rest.
5. Partner API or MCP only if the user brings a key.

## 2. Procedure

1. **Intake.** Origin and destination cities (and any terminal preference), dates per direction
   (flexibility, ±1-2 days?), number of passengers and whether any is entitled to a gratuity,
   time window (overnight? daytime?), class floor ("sleeper only"), fixed carrier if the user has
   one, and what the bus competes with (hotel night, flight). If the user names a carrier and class,
   quote that first and keep cheaper alternatives in a separate, clearly labeled block.
2. **Map the route.** Which terminals serve it in each city (a big city can have several; all
   evening departures of one route may leave from the smaller one), which operators run it, regular
   line vs charter. Check intrastate vs interstate: interstate follows ANTT rules, intrastate follows
   the state agency.
3. **Collect fares per date and direction, in parallel.** One worker or tab per (source × date ×
   direction). Use the recipe of each source. For each trip read: operator, departure and arrival
   time, duration, boarding point, arrival point, carrier class label, price (current, not the
   crossed-out one), seats-left signal.
4. **Verify the date.** Every list must prove which date it shows (date input, page header, the
   trip's own date). A list that cannot be tied to the requested date is discarded, not guessed.
5. **Normalize classes** (section 3) and filter by the user's floor. Compare like with like.
6. **Overnight check** (section 3.2) when the user is weighing a night bus against a hotel night.
7. **Build quote records** (section 4): one per person, per date, per direction, per trip worth
   showing (cheapest per normalized class, plus the user's named carrier).
8. **Present.** Verdict first, then a table per direction: date | operator | dep → arr |
   boarding → arrival point | class (normalized + label) | price per person | seats left | source.
   State: nothing was booked, listing prices not seen at checkout, pax count, `seen_at`, and every
   source that returned `unknown` and why. Add deep links for the user to finish.

## 3. Comparing trips

### 3.1 Seat classes (normalize before comparing)

ANTT comfort levels for interstate service (Res. ANTT 6.033/2023; the class must be printed on the
ticket). Full mapping of marketing names and the older, more detailed spec:
[references/seat-classes.md](references/seat-classes.md).

| Normalized | ANTT level | Min. recline from vertical | Min. distance to seat ahead | Typical marketing names |
|---|---|---|---|---|
| `sleeper-bed` | A (cama) | 80° (near flat) | — | Cama, Cama Premium, Leito Cama, Cabine Cama |
| `sleeper` | B (leito) | 50° | 48 cm | Leito, Leito Individual, Leito Total |
| `semi-sleeper` | C (semileito) | 45° | 37 cm | Semileito, Semi-leito, Semi - Leito |
| `executive` | D (executiva) | 40° | 28 cm | Executivo, Executiva |
| `basic` | E (básica) | — | 26 cm | Convencional; also any seat on a bus with no A/C or no toilet |

Rules:

- Add flags: `solo` ("individual": the single seat of a 2+1 row, no neighbor) and `double_deck`
  (decks with different classes: the class belongs to the seat, not the bus).
- The same product has different names per company. A user saying "leito-cama" may mean A or B:
  include both, label each, and ask if it matters.
- Labels are not always honest (semileito sold as "executivo"). When in doubt, read the bus spec
  or photo on the listing and lower `confidence`.
- Never call a `basic` fare "the cheapest" next to a `sleeper-bed` fare without saying so. Premium
  classes are sometimes cheaper than lower ones on the same day: report it, it happens.

### 3.2 Overnight bus as a saved hotel night

A design heuristic, not sourced data. An overnight bus replaces a hotel night only when:

- the class is `sleeper` or `sleeper-bed` (semi-sleeper sleep is poor);
- departure is late enough to use the evening (around 21:00 or later) and **arrival is usable**
  (not before ~05:30-06:00, or there is somewhere to go at that hour: a lodging that allows early
  check-in, a station with a lounge);
- the boarding and arrival points are safe and reachable at those hours. Record them in `notes`:
  city terminal vs the operator's own lounge vs a roadside stop. Some operators arrive at a gas
  station on the city edge instead of the terminal; that changes the plan for a family with luggage.

Compare: `sleeper fare` vs `cheapest acceptable daytime fare + one hotel night + the daytime lost
in transit`. Say which side wins and by how much, per person and for the group.

### 3.3 Fare behavior (guidance, not law)

Details and sources: [references/fares-and-timing.md](references/fares-and-timing.md).

- Interstate fares are free-priced since 2024 and dynamic pricing is mainstream (lead time, load,
  season, competition). Quote **each date**; never reuse one date's fare for another.
- ANTT requires sales to open **at least 30 days** before the trip; carriers often open earlier
  (unverified per carrier). For holiday peaks, buy both directions as soon as sales open; sleeper
  seats sell out first.
- Around Christmas and New Year, the days before the holiday are scarce and expensive, and the
  holiday day itself has historically been cheaper (older dataset; treat as a hypothesis).
- Day-of-week effects in Brazil are an **unverified assumption**: if the user is flexible, quote
  ±1-2 days instead of asserting a pattern.
- Flash sales and opaque "outlet" fares exist; mention them, do not chase them.

### 3.4 Passenger rules (Brazil, interstate)

Summary in [references/passenger-rules-brazil.md](references/passenger-rules-brazil.md): baggage
allowance (30 kg / 300 dm³ in the hold, 5 kg on the rack), refunds (up to 3 h before departure,
up to 5% retained; full refund within 7 days of an online purchase), rebooking within the ticket's
1-year validity, delay rights, and the gratuities (seniors, low-income youth, people with
disabilities) that apply only on trips offering basic service. Charter and intrastate trips follow
other rules.

## 4. Output: quote records

Every search returns a list of records (JSON, or a table with the same columns). **One record per
person, per date, per direction**: with `pax: 2`, use `scope: per_person` and let the planner
multiply; never mix directions or dates in one record.

```json
{
  "kind": "bus",
  "source": "buser | clickbus | <carrier storefront> | distribusion | flix | busbud | omio",
  "via": "http | browser | mcp:<server> | api:<name> | user-pasted",
  "title": "<operator> - <carrier class label>",
  "link": "https://<site>/<route-or-trip-path> (no tracking or session parameters)",
  "seen_at": "2026-01-31T14:05:00-03:00",
  "start": "YYYY-MM-DDTHH:MM",
  "end": "YYYY-MM-DDTHH:MM",
  "origin": "<city> - <terminal or boarding point>",
  "destination": "<city> - <terminal or arrival point>",
  "pax": 1,
  "price": {"amount": 0.0, "currency": "BRL", "scope": "per_person", "includes_fees": false},
  "availability": "ok | partial | unavailable | unknown",
  "class": "sleeper-bed solo (ANTT A; label: Cama Individual)",
  "notes": "regular line | charter (fretamento); arrives at a roadside stop, not the terminal; last 3 seats; listing price, not seen at checkout",
  "confidence": "high | medium | low"
}
```

- `end` must cross midnight correctly for overnight trips (arrival date = next day).
- `availability: partial` = some seats left in a lower class only, or "last N seats".
- `confidence: low` when the date could not be read back, the class label is ambiguous, or the
  price came from a "from" teaser instead of a trip row.
- Omit the `award` field (not used for bus).

## 5. Gotchas

| Symptom | Cause | Fix |
|---|---|---|
| Plain fetch returns "Searching trips..." / "Loading" / an empty trip list | Client-rendered site | Real browser, or deep link |
| A fetch returned trip rows but no date | Default "next departures" view | Discard; never attribute undated rows to a date |
| Browser shows trips, but for another day | The site fell back to another date without saying so (sold out, past date, bad parameter) | Read the applied date from the date input or header; mismatch = `unknown` |
| 403 on DeÔnibus, Buson, Omio | Anti-bot | User's browser or skip. Never bypass |
| 404 on a guessed route URL | Wrong slug (terminal vs city, `-todos`, `-para-`) | Open the route once from the site's own search and reuse that path |
| Buser list shows several days | No `?ida=` parameter | Add `?ida=YYYY-MM-DD`; ask the fetch to state the date |
| Two prices on one row | Crossed-out list price + current price | Use the last (current) one |
| "Cheapest" is a basic seat, user wants a sleeper | Classes not normalized | Filter by normalized class; show the cheaper class separately |
| Arrival point is a gas station, a lounge or a street corner | Operator-specific stop | Put it in `notes`; it changes the overnight verdict |
| Same fare reused across dates looks wrong | Dynamic pricing / holiday surge started on a specific day | Quote every date |
| Brand the user names is not on sale | Operator changed (bankruptcy, merger, lease) | Show the operating company; note the change |
| `get_page_text` empty right after navigation | SPA not rendered yet | Wait 3-6 s in the same batch (some tools cap one wait at 10 s; chain two) |
| JS result replaced by a "blocked: query string" message | Output contained full URLs | Return text, IDs and paths only |
| Trip sold via a platform is cancelled or contested | Charter (fretamento) regulatory dispute | Label charter trips; mention the regular-line alternative |

## 6. Freshness

Facts verified 2026-12; re-check before relying on them:

- Buser `/ai/` Markdown, `llms.txt`, content signal and the `?ida=` parameter (formats change).
- ClickBus ToS clause numbering and its AI-agent stance; any new public API from a BR marketplace.
- 403 behavior of DeÔnibus and Buson (single probes).
- Ownership: Distribusion + the BR ticketing back end (2026-10), Busbud + Buson (2024-03), Itapemirim
  lines (unresolved in 2026), other carrier-group mergers.
- Buser charter legal status (court cases pending at the STF as of 2026-08).
- ANTT rules: Res. 6.033/2023 (comfort levels, refunds, baggage, gratuities); the senior 50% advance
  limit was struck down by a court in 2026-08.
- Dynamic-pricing adoption by large groups (one moved to ML pricing in 2026-11).
- Every price: valid only at `seen_at`.

## See also

- `trip-planner` (orchestrates scenarios and cost tables), `lodging-search` (the hotel night the
  overnight bus may replace), `flight-search` and `award-search` (the plane as a comparator).
