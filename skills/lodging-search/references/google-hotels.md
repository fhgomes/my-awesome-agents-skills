# Google Hotels

Google has no public consumer API for hotel prices (Hotel Center and Ads APIs are for hotel
advertisers). Two workable routes, as of 2026-12. Google Hotels is most useful as a **cross-OTA
price check**: for one property and one date range it lists the price on Booking, Expedia,
Hotels.com, Trip.com and the hotel's own site.

## Route 1: SerpApi (paid service, free tier)

- Official SerpApi MCP (`github.com/serpapi/serpapi-mcp`, hosted or self-hosted) or plain HTTPS to
  `https://serpapi.com/search` with an API key from the user's environment (e.g. `SERPAPI_API_KEY`).
  Never print or commit the key.
- Free plan: 250 searches/month, 50/hour (verified 2026-12). Count searches; one property detail is
  one search.
- Engine `google_hotels`. Main parameters: `q` (destination or "hotels near <place>"),
  `check_in_date`, `check_out_date` (YYYY-MM-DD), `adults`, `children`, `currency`, `gl` (country),
  `hl` (language). A result's `property_token` fetches that property's details and per-provider
  prices. Related engines: `google_hotels_autocomplete`, `google_hotels_reviews`.
- Record: `source: "google-hotels"`, `via: "api:serpapi"`. Keep the provider name of each price in
  `notes` ("cheapest on Booking"), and the link to the provider's page, not to SerpApi.

## Route 2: `stays` (open source, no key)

- Python package `stays` (MIT). Calls Google's internal RPC with browser TLS impersonation;
  reverse-engineered, small and young project: expect breakage when Google changes the RPC.
- Tools/functions: `search_hotels`, `get_hotel_details` (per-provider rate plans, cancellation,
  deep links), `search_hotels_with_details`.
- It allows bursts far above what this skill permits: keep to one request every few seconds.
- Record `via: "http"`, `confidence: "medium"`.

## Route 3: browser

Open `https://www.google.com/travel/hotels` in the user's browser, enter destination, dates and
guests in the page, wait ~5 s, and read the result cards' text. Low volume only. If a consent page
appears, choose the option that rejects non-essential cookies.

## Reading the numbers

- Google shows nightly or total prices depending on the user's setting and region; the label says
  which. Record the scope you saw; do not convert nightly to total.
- "Includes taxes and fees" varies by country. Copy the flag into `includes_fees`.
- Vacation rentals appear in a separate tab/section and may come from Vrbo or other partners; treat
  them like any OTA price and name the partner in `notes`.
