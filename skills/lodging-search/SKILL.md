---
name: lodging-search
description: >-
  Find and quote lodging for exact dates and guests across Airbnb, Booking.com, Expedia / Hotels.com
  / Vrbo, trivago, Google Hotels, Decolar / Despegar and Hostelworld, routing each site to the most
  reliable source (official MCP connector -> community MCP -> library over HTTP -> the user's
  logged-in browser, read-only -> links the user pastes), and returning normalized quote records
  (total for the stay with fees, per-night average, cancellation, rating, distance, link, seen_at).
  Covers split stays across two listings when the preferred one is blocked for part of the trip,
  Airbnb wishlists and past stays as the candidate set, month availability maps, and why a total is
  never "price per night x nights". Use WHENEVER the user asks to "find a place to stay", "quote
  these Airbnbs for these dates", "check my Airbnb favorites/wishlist", "how much would the place we
  stayed last time cost now", "is this listing free on these dates", "compare Airbnb and Booking",
  "find a hotel near X", "split the stay between two places", "which nights is it blocked", "what
  did we pay last time", or pastes listing links and asks for prices. Never books, pays, messages a
  host or edits wishlists. Also triggers on the equivalent phrases in other languages.
---

# Lodging search

Quote lodging the way a careful person would: the exact dates, the exact number of guests, the
total with fees, from the source that is least likely to be wrong, with the time it was seen.
The output is a list of quote records that a trip planner (or the user) can compare side by side.

## 0. Ground rules

- **Never book, pay, request to book, hold, message a host, or save/alter wishlists, dates on a
  wishlist, or any account data.** Hand off with a clean link. Setting dates on an Airbnb wishlist
  through its picker *saves them on the list*: do not do it (section 3).
- **A blank page, a challenge page, a login wall or an empty result is not "no availability".**
  Report `availability: "unknown"` with the reason. Only an explicit "dates not available" message
  or a blocked calendar day is `unavailable`.
- **Prices are snapshots.** Every record carries `seen_at` and `source`/`via`. Say when the price
  was not seen at checkout (taxes or service fees may be added there).
- **Human pace, low volume.** One request every few seconds per site; personal-scale searches only;
  no bulk crawling, no caching or redistribution of listings. Never bypass a CAPTCHA, WAF or bot
  challenge; no residential-proxy rotation; respect robots.txt where the tool offers it.
- **Never import or export cookies, never read browser profile files on disk, never type a
  password.** The logged-in browser route reads pages the user is already signed in to; if a page
  needs login, report "needs login".
- **Prefer official sources.** All of these sites restrict automated access in their terms; use an
  official MCP when one exists and scrape only for the user's own search.
- **Past stays and amounts paid are read-only and only from the user's own account**, on request.
  Never show reservation codes, host names or host contact data in the answer.
- **Work in parallel.** Each (listing x date window) or (site x query) is independent: run them in
  parallel tabs or subagents. Each worker creates and closes only its own tabs; never close tabs
  while a browser subagent is still running.
- **Browser JS outputs with query strings may be blocked** by the browser tool. Return IDs,
  pathnames and text, never full URLs with `?...`.

## 1. Route table (as of 2026-12)

Pick the first route that is installed and answers; record which one produced each number (`via`).

| Site | Route, in order | Confidence | Notes |
|---|---|---|---|
| **Booking.com** | 1. Official connector `https://demandapi-mcp.booking.com/v1/mcp/8132308` (tool `accommodations_search`, no sign-in) · 2. logged-out browser read of the search/hotel page · 3. user-pasted links | High (connector exists, verified 2026-12); **open check** for Claude Code | Docs say the connector is for Claude web/desktop/mobile and "not supported on Claude Code"; it is plain streamable HTTP, so `claude mcp add --transport http booking <url>` may work — test before relying on it. Max 10 results per call. Plain HTTP scraping gets a WAF challenge: do not try. |
| **Expedia / Hotels.com** | 1. Official connector `https://www.expedia.com/mcp` (`search_hotels`, `get_hotel_pdp_offers`, no sign-in) · 2. trivago or Google Hotels (they show Expedia/Hotels.com prices) · 3. user-pasted links | High for Expedia; medium for Hotels.com coverage | One report says the connector serves US users only; verify from the user's region. Scraping blocked by bot management: do not try. |
| **Vrbo** | Expedia connector if it exposes Vrbo (unverified) -> Google Hotels -> user-pasted links | Low | |
| **trivago** | Official MCP `https://mcp.trivago.com/mcp` (`trivago-accommodation-search`, `trivago-accommodation-radius-search`, `trivago-destination-price-trends`) | High (verified 2026-12) | Metasearch: one call covers many OTAs. Price trends are monthly forecasts, not live availability. Install: `claude mcp add trivago --transport http https://mcp.trivago.com/mcp` |
| **Airbnb** | 1. Community MCP `@openbnb/mcp-server-airbnb` (`airbnb_search`, `airbnb_listing_details`) · 2. `pyairbnb` over HTTP · 3. logged-in browser recipe (`references/airbnb.md`) · 4. user pastes room links | Medium (no official API or MCP exists; verified 2026-12) | openbnb respects robots.txt by default (keep it on) and has an open issue where non-US IPs get a domain-handoff stub; then go to route 2 or 3. The browser route is the only one for **wishlists, past stays and amounts paid**. |
| **Google Hotels** | 1. SerpApi (official SerpApi MCP or HTTP, engine `google_hotels`; free tier 250 searches/month) · 2. open-source `stays` (no key, reverse-engineered, may break) · 3. browser read | Medium-high (SerpApi) / medium (`stays`) | Returns per-provider prices (Booking, Expedia, Hotels.com, direct) for the dates: a good cross-check. `references/google-hotels.md` |
| **Decolar / Despegar** | Logged-out browser read of the public search page, or use trivago/Google Hotels as a price proxy | Low-medium | The official API/MCP is B2B (agencies) only. |
| **Hostelworld** | Logged-out browser read of the public page; trivago/Google Hotels index some hostels | Low | No official API or MCP. |

Partner APIs (Booking Demand API, Expedia Rapid, Despegar B2B, Airbnb's invite-only API) are not
available to individuals: do not suggest applying for them. If an official MCP is missing, print the
one-line install command for the user instead of falling back to scraping that site.

Details per source: `references/connectors.md` (Booking, Expedia, trivago),
`references/airbnb.md`, `references/google-hotels.md`, `references/other-sites.md`.

## 2. Procedure

1. **Normalize the request.** Destination and the place that matters (venue, family address,
   station), check-in and check-out dates, adults/children/infants/pets, rooms, budget and currency,
   must-haves (entire place, beds, kitchen, parking, free cancellation), and sites to include or
   exclude. If the trip is modelled as nights (night bus in, night bus out), convert to check-in and
   check-out dates first and confirm check-in/check-out hours fit the arrivals.
2. **Build the candidate set.**
   - Open search: fan out to the official MCPs (trivago, Booking, Expedia) and the Airbnb route in
     parallel.
   - The user's own short list: Airbnb wishlists, listings stayed in before, or pasted links. When
     the user says "the places we stayed", use past stays, not every favorite.
3. **Quote each candidate for the exact window and guest count.** On Airbnb, the room page with
   dates and guests in the URL is the source of truth (side-effect free); wishlist card prices use
   the list's own saved guest count and dates, so treat them as hints only.
4. **When a favorite is blocked for part of the window, consider a split stay** (section 2.1).
5. **Normalize to quote records** (section 4), dedupe the same property seen on several sites
   (keep each price, mark the cheapest), and drop the options the user rejected.
6. **Compare and present** (section 2.2). State: nothing was booked, guest count used, the time
   prices were seen, and which prices were not seen at checkout.
7. **Close your own tabs** in one final batch, after any browser subagent has finished. List any
   tab you could not close so the user can close it.

### 2.1 Split stay across two listings

Use when the preferred listing A is free for only part of the trip.

1. **Map A's blocked nights.** Read the month availability map (`references/airbnb.md`, section 4)
   to find the first blocked night after check-in, or the last blocked night before it.
2. **Probe A's real limits with exact windows.** A day that looks free can still refuse check-in or
   checkout (check-in weekdays, minimum nights, turnover days). Quote the longest plausible windows
   (`d1->dX`, `d1->dX+1`, `d0->dX`) and keep the ones that return a total.
3. **Fill the gap with B.** Quote only the remaining window on every candidate B, in parallel.
   Report candidates that fail it and why ("free only until dX", "dY blocked").
4. **Re-quote each segment with its exact dates.** Never prorate: a total is not linear in nights
   (cleaning fee charged once per stay, minimum-night rules, weekly/monthly discounts, weekend
   rates). Segment A + segment B can cost more or less than the same nights in one listing.
5. **Check the move day.** Same-day swap works when A's checkout is before B's check-in (e.g. 11:00
   and 15:00); add the transfer between them (time and cost) and any luggage gap.
6. **Present as segments**: one row per segment (listing, dates, nights, total) plus the combined
   total and the per-night average, next to the best single-listing option.

Details and a worked example with generic numbers: `references/split-stay.md`.

### 2.2 Comparing options

Compare like with like, in this order:

- **Total for the exact dates and guests, fees included** (cleaning, service, taxes when shown).
  If one site shows pre-tax and another all-in, say so in `notes` and do not rank them blindly.
- **Per-night average** = total / nights (a derived column, never the input).
- **Cancellation policy** (free until when; non-refundable discounts).
- **Distance or travel time to the place that matters**, not to the city center.
- **Rating with the number of reviews** (4.9 from 7 reviews is not 4.8 from 600).
- Must-haves and deal-breakers (beds, stairs, parking, workspace and internet if the user works).
- Flags: original vs discounted price, scarcity ("only N left"), look-alike listing names (a
  similarly named place is not the one stayed in before), a guest-count mismatch.

Lead with the verdict in one sentence, then a table with short human names (never raw IDs in the
chat). Drop options the user rejects and do not bring them back in later rounds.

## 3. Site recipes (summary)

**Airbnb (browser).** Full recipe with JS snippets: `references/airbnb.md`. Key facts:

- Room page with dates is the quoting primitive:
  `https://www.airbnb.<tld>/rooms/<room-id>?adults=N&check_in=YYYY-MM-DD&check_out=YYYY-MM-DD`.
  The parameters are honored on room pages. Read the text after `Total:` (or the localized
  "dates not available" message), never the first currency value on the page: the "more places
  nearby" carousel also has prices.
- **Wishlist pages ignore date parameters in the URL** and keep their own guest count. Take the room
  IDs from the wishlist and quote them on room pages. Do not set dates through the wishlist picker
  (it saves them on the user's list).
- Month availability: day buttons carry the status in their `aria-label` (mixed-language labels are
  normal, e.g. English month names with Portuguese status words). No `data-testid` for days.
- Past stays: `/trips` -> "show more" -> trip page -> reservation detail -> amount paid. Read-only.
- Use the user's local Airbnb domain (e.g. `airbnb.co.uk`, `airbnb.com.br`) so currency and locale
  match; do not mix domains within one comparison.
- Batch it: N tabs, one batch with N navigates, one wait (~4 s), N JS reads. Put `document.title` in
  each output so you know which listing a result belongs to.

**Booking / Expedia / trivago (connectors).** `references/connectors.md`: install lines, tool
arguments, what each returns (per-night vs total, taxes), result limits, and the logged-out browser
fallback for Booking.

**Google Hotels.** `references/google-hotels.md`: SerpApi parameters, `stays` tools, and how to use
it as a cross-OTA price check.

**Decolar, Hostelworld, Vrbo and others.** `references/other-sites.md`.

**Browser automation traps** (any site): `references/browser-gotchas.md`.

## 4. Output: quote records

Return a list of records (JSON or a table with the same columns). `kind` is always `lodging`;
`origin`, `destination` and `award` are omitted.

```json
{
  "kind": "lodging",
  "source": "airbnb",
  "via": "browser",
  "title": "Loft with balcony near the old town (4.92, 180 reviews)",
  "link": "https://www.airbnb.com/rooms/<room-id>",
  "seen_at": "2026-01-31T14:05:00-03:00",
  "start": "YYYY-MM-DD",
  "end": "YYYY-MM-DD",
  "pax": 2,
  "price": {"amount": 1234.56, "currency": "USD", "scope": "total", "includes_fees": true},
  "availability": "ok",
  "class": "entire place",
  "notes": "7 nights, 176.37/night avg; discounted from 1410.00; free cancellation until 5 days before; 1.2 km to venue; not seen at checkout",
  "confidence": "high"
}
```

Rules for the fields:

- `via`: `mcp:trivago`, `mcp:booking`, `mcp:expedia`, `mcp:openbnb`, `api:serpapi`, `http` (pyairbnb,
  `stays`), `browser`, `user-pasted`.
- `link`: canonical, no tracking or session parameters. Dates may be re-added for the user's
  convenience only if they are the quoted dates.
- `price.scope`: prefer `total`. If a source only gives per-night, keep `per_night`, set
  `includes_fees: false`, and lower `confidence`; do not multiply it into a fake total.
- When a page shows original and discounted totals, `amount` is the discounted one; put the
  original in `notes`.
- `availability`: `ok` (total shown for the window), `partial` (some nights free; a split candidate),
  `unavailable` (explicit message or blocked days), `unknown` (blank, challenge, login wall, error).
- `confidence`: `high` = total for the exact window and guests read from the site or official MCP;
  `medium` = community MCP or library, or a total whose fee coverage is unclear; `low` = per-night
  only, card-level wishlist price, or a price proxy from another site.

## 5. Gotchas

| Symptom | Cause | Fix |
|---|---|---|
| Wishlist still says "add dates" after adding `?check_in=...` | Wishlist pages ignore date URL params | Take room IDs and quote on room pages |
| A whole wishlist quoted for 1 guest | Each wishlist keeps its own guest count | Ignore card prices; re-quote finalists with `adults=N` on room pages |
| A price far below the others | Regex caught a "places nearby" carousel price | Anchor on `Total:` / the not-available message; output `document.title` with it |
| Two prices on one card or panel | Original and discounted price | Use the last (discounted); note the original |
| A day looks free but the window is refused | Check-in or checkout rule, minimum nights | Probe neighbouring windows with exact dates |
| Split-stay total off by a cleaning fee | Prorated a longer quote | Re-quote each segment with its exact dates |
| openbnb returns a stub or nothing from outside the US | Domain-handoff redirect for non-US IPs | Switch to `pyairbnb` or the browser route; record `unknown`, not `unavailable` |
| Booking connector missing in Claude Code | Docs list Claude Code as unsupported | Try `claude mcp add --transport http`; otherwise trivago/Google Hotels for Booking prices, or the user's browser |
| Plain HTTP to Booking/Expedia returns 202/403 with no content | WAF / bot management | Do not retry or bypass; use the connector |
| JS result replaced by `[BLOCKED: ...query string...]` | Tool filters outputs containing URLs with `?` | Return IDs, `location.pathname`, titles |
| "Detached while handling command" | JS clicked a link that navigated, then kept reading | Click in one call, read in the next, or guard on `location.pathname` |
| Page text empty right after navigate | SPA not rendered yet | Wait 3-4 s in the same batch, then read |
| Clicks land on listing cards and open tabs | A popover closed the date picker; stale coordinates | Avoid wishlist pickers; if clicking is needed, screenshot first in this viewport |
| Coordinates that worked in one tab miss in another | Viewport height differs between tabs/sessions | New screenshot per tab; prefer element references |

More, with browser specifics: `references/browser-gotchas.md`.

## 6. Freshness

Facts here are as of 2026-12; re-verify the ones that drive routing before trusting them:

- Booking.com connector: added to the Claude directory 2026-04; Claude Code support undocumented
  (open check). Max 10 results per call.
- Expedia connector: added 2026-05; regional availability (reported US-only) unverified.
- trivago MCP: connector since 2025-11; tool names verified 2026-12.
- openbnb Airbnb MCP: community, MIT; non-US IP issue open as of 2026-08.
- `pyairbnb`: actively maintained (release 2026-12); the internal search hash it fetches changes over
  time, so a failure usually means "update the package".
- SerpApi free tier: 250 searches/month (verified 2026-12). `stays`: young project, reverse-engineered.
- Airbnb page behaviors (URL params on room pages, wishlist ignoring dates, aria-label calendar, past
  trips path): observed in a 2026-12 session on a Portuguese-language UI; English labels in the
  snippets are expected equivalents — confirm on first use with a `find` for the calendar buttons.
- Prices and availability: valid only at `seen_at`. Re-quote before the user books, and re-quote any
  record older than a day when presenting a final decision.

## See also

- `trip-planner` (scenarios, transport + lodging totals, break-even), `bus-search`, `flight-search`,
  `award-search` — optional companions that consume these quote records.
