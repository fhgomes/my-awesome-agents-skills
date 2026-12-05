# Other sites: Vrbo, Decolar / Despegar, Hostelworld, and what to skip

Low-confidence routes as of 2026-12. Use them when the user names the site, or when the official
connectors leave a gap (hostels, regional OTAs). Always try a metasearch (trivago, Google Hotels)
first: they index many of these properties and give a price without touching the site.

## Vrbo (Expedia Group)

- No dedicated route. The Expedia connector may expose Vrbo inventory (unverified); Google Hotels'
  vacation-rental section lists some Vrbo homes.
- Scraping is blocked by bot management. Fallback: the user pastes the property link and reads the
  stay total for the dates; record `via: "user-pasted"`.
- Confidence: low.

## Decolar / Despegar (Latin America)

- The official API and MCP are B2B (agencies and resellers, API key + mutual TLS): not for
  individuals.
- Route: a logged-out browser read of the public hotel search for the dates and guests (set them in
  the page's own search box), low volume, or use trivago/Google Hotels as a price proxy for the same
  property. Packages (flight + hotel) are priced differently from hotel-only; do not mix them.
- Record `source: "decolar"` (or `"despegar"`), `confidence: "low"` unless the stay total and taxes
  are explicit on the page.

## Hostelworld

- No official API or MCP. Paid scraping actors exist; this skill does not use them.
- Route: a logged-out browser read of the public property page with dates; trivago/Google Hotels
  list some hostels. Note bed type (dorm bed vs private room) in `class`: a dorm bed price is per
  person, so set `scope: "per_person"`.
- Confidence: low.

## Skip or warn

- Sites of operators in judicial recovery or reported unpaid-customer crises: do not quote them as
  options; if the user asks, say what was reported and when, and suggest verifying before paying.
- Paid scraping APIs and residential-proxy services: out of scope for a personal search skill.
- Kayak / Skyscanner hotels: no official MCP; the metasearch need is covered by trivago and Google
  Hotels.

## Terms of service

Airbnb, Booking.com and Expedia Group terms all prohibit automated access without permission.
Court outcomes on scraping vary and remain contested. This skill therefore prefers official MCPs,
limits any page reading to the user's own personal search at human pace, never bypasses
challenges, never logs in for the user, and never stores or redistributes listings.
