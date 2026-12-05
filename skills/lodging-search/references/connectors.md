# Official connectors: Booking.com, Expedia, trivago

Three large OTAs ship free, no-sign-in remote MCP servers (streamable HTTP). They are the first
route for hotels and most apartments. None of them books or takes payment in chat; each returns
deep links to finish on the site. Facts as of 2026-12.

Check at runtime which ones are installed (list the MCP tools). If one is missing, give the user
the one-line install command and move on with the others; do not scrape that site instead.

## Booking.com

- Consumer connector URL: `https://demandapi-mcp.booking.com/v1/mcp/8132308` (listed in the Claude
  connector directory since 2026-04, publisher Booking.com).
- Tool: `accommodations_search` — destination, check-in, check-out, guests, rooms, filters (property
  type, facilities, stars, meal plan, review score). **Max 10 results per call**: narrow with filters
  or split by area instead of paging.
- **Open check (2026-12):** Booking's docs list Claude web, desktop, mobile and Cowork, and say the
  connector is not supported on Claude Code. It is plain streamable HTTP, so this may still work:

  ```bash
  claude mcp add --transport http booking https://demandapi-mcp.booking.com/v1/mcp/8132308
  ```

  Test with one search. If it fails, say so and use trivago or Google Hotels (both list Booking
  prices), or the browser fallback below.
- A separate partner MCP exists for approved affiliates only (affiliate ID + Demand API key). An
  individual cannot get it; do not suggest it.
- Browser fallback (logged out is enough): open the search results or hotel page with dates and
  guests set in the page's own search box, wait for render, read the price text per property. Plain
  HTTP requests get a WAF challenge (HTTP 202 with a script, no content): do not retry or bypass.
- Record: `source: "booking"`, `via: "mcp:booking"` (or `browser`). Check whether the price shown
  includes taxes and charges ("includes taxes and charges" vs "+ taxes and charges") and set
  `includes_fees` accordingly.

## Expedia (and Hotels.com)

- URL: `https://www.expedia.com/mcp` (Claude connector directory since 2026-05).

  ```bash
  claude mcp add --transport http expedia https://www.expedia.com/mcp
  ```

- Tools: `search_hotels`, `get_hotel_pdp_offers` (room/rate offers for one property), and
  `search_flights` (not used here).
- One source reports the connector serves US users only; verify from the user's region with one
  search. Whether Hotels.com and Vrbo inventory are exposed separately is unverified; treat
  Hotels.com prices as covered by Expedia and by the metasearch routes.
- Scraping is blocked by bot management; the partner API (Rapid) requires a commercial agreement.
- Record: `source: "expedia"`, `via: "mcp:expedia"`. Use `get_hotel_pdp_offers` to get the total
  for the stay and the cancellation terms of the specific rate, not only the headline price.

## trivago (metasearch)

- URL: `https://mcp.trivago.com/mcp` (connector since 2025-11), no sign-in.

  ```bash
  claude mcp add trivago --transport http https://mcp.trivago.com/mcp
  ```

- Tools (verified 2026-12):
  - `trivago-accommodation-search` — destination or point of interest, `check_in`, `check_out`,
    guests, rooms, stars, rating, amenities.
  - `trivago-accommodation-radius-search` — latitude/longitude + radius: the best tool for "near
    the venue".
  - `trivago-destination-price-trends` — monthly average/min/max forecast. A context signal ("is
    this a normal price for that month?"), **not** live availability. Never record it as a quote.
  - Some listings also show `trivago-search-suggestions` (resolve a place name).
- Returns a per-night price aggregated across OTAs, rating, amenities and a deep link. Convert to
  a total only if the output states the stay total; otherwise record `scope: "per_night"`,
  `includes_fees: false`, `confidence: "medium"`, and name the OTA that offered it in `notes`.
- Rate limits are undocumented: keep calls few and purposeful.

## Using them together

1. Run trivago (wide net, many OTAs) and Booking (10 best matches with filters) in parallel; add
   Expedia when available.
2. Dedupe by property name + address/coordinates. Keep every site's price in its own record and
   mark the cheapest total in the presentation.
3. For finalists, get the stay total with the rate's cancellation terms from the site that will
   take the booking (Booking result details, Expedia `get_hotel_pdp_offers`, or the OTA page).
4. Pass the user's currency and language where the tool accepts them; never convert currencies
   yourself without saying so.
