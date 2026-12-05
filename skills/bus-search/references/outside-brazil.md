# Outside Brazil: Latin America, Europe, US (as of 2026-12)

Same tiering everywhere: **official API or MCP (only with the user's own credentials) → content the
site publishes for agents or renders server-side → the user's own browser at human pace → deep
link**. No public, ToS-clean bus fare API was found for any region; most distribution APIs are
partner contracts.

## Distribution APIs and MCP servers

| Provider | What | Access | Coverage | Notes |
|---|---|---|---|---|
| **Distribusion** Retailer MCP | Official MCP (streamable HTTP): location search, connections, vacancy, seat map, price calendar, checkout link, reservations, carrier terms | Enterprise; `api-key` header from a partnership manager; server-to-server | EU, LatAm (200+ BR carriers; owns the dominant BR ticketing back end since 2026-10) | Use only if the user already has a key. Even then, stop at the checkout link. |
| **Flix** (FlixBus, Greyhound, FlixTrain) | Partner API (developer portal) | Distribution agreement | EU, US, BR | Unofficial mobile-app JSON endpoints exist and community libraries use them; their authors say to ask Flix for permission. Treat as **experimental, user-enabled only**, very low rate, never as the default. |
| **Busbud** | Distribution API, white label, affiliate program | Partner contract | Global; owns Buson (BR) and Recorrido (CL/PE) | — |
| **Omio** | Meta-search API + booking API (B2B), affiliate | Partner | EU mainly | Third-party "Omio MCP" servers return checkout links; check who runs one before trusting it. |
| **Wanderu** | Private API / white label | Partner | US | — |
| **Rome2Rio** | Public API (routes + indicative prices) | Key (historically free) | Global | Planning only; no live fares. |
| **CheckMyBus** | Meta-search with direct operator integrations | Partner | EU, BR, others | HTTP pages useful for route discovery. |

## Europe

- Flix dominates long-distance coaches; BlaBlaCar Bus and ALSA run their own sites; Omio and
  Distribusion aggregate.
- Passenger rights: **EU Regulation 181/2011** (bus and coach passengers; the full set of rights
  applies to regular services of 250 km or more): delay/cancellation assistance, re-routing or
  refund, rights for passengers with reduced mobility.
- Classes are mostly uniform (one seat type); compare by operator, duration, number of changes and
  luggage allowance instead of seat class. Night coaches exist but rarely offer flat beds.

## United States

- Greyhound is part of Flix (same API family). Wanderu is the meta-search; Busbud also covers it.
- Terminal vs curbside stop matters a lot (many low-cost operators use curbside stops): record it in
  `notes`.

## Latin America

- **Busbud** (Recorrido in Chile/Peru), **redBus** (strong in Peru and Colombia), Quero Passagem's
  sister sites in Mexico and Costa Rica, and Plataforma10 in Argentina (status not verified).
- Many countries have **sleeper classes** comparable to Brazil's (names such as "cama", "semi-cama",
  "cama ejecutivo", "suite"): normalize with the same rank logic (see seat-classes.md) and lower the
  confidence, since there is no single regulator spec.
- No public APIs found; same tiering as Brazil.

## Recording

- `source`: the seller (`flix`, `busbud`, `omio`, `<carrier>`); `via`: `api:<name>` / `mcp:<server>`
  / `http` / `browser`.
- `currency`: the currency shown; do not convert silently. If converting for comparison, add the
  rate and its date in `notes`.
