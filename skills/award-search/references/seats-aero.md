# seats.aero MCP

Official MCP of seats.aero, an award-availability search covering a few dozen loyalty programs,
including **Smiles** (`smiles`) and **Azul Fidelidade** (`azul`). **LATAM Pass is not covered.**
Verified 2026-12 from seats.aero/mcp and seats.aero/skill.md (v1.1.0).

## Install (Claude Code)

```bash
claude mcp add --transport http --scope user seats-aero https://seats.aero/mcp
# optional, for Pro features (opens the user's browser for OAuth; the user signs in):
claude mcp login seats-aero
```

Other agents: any MCP client that supports Streamable HTTP at `https://seats.aero/mcp`.

## Tiers

| Tier | Account | Coverage | Limits |
|---|---|---|---|
| Public | none | **cached** award availability for departures within **60 days** | about 1,000 requests per IP per day |
| Pro | paid subscription, OAuth through the MCP | full booking horizon, live search, alerts | was US$9.99/month; reported as US$12.99/month from 2026-11 (unconfirmed) |

The MCP has a capabilities tool that reports the current tier and limits: call it first instead
of trusting this table.

## How to use it

- List the server's tools before calling them; names change between versions. Expected tools:
  award search (by route, dates, cabin, program), a points-price comparison across programs,
  airports/routes/transfer-partner lookups, and alerts (Pro).
- Search a **whole month per route** at once; results come back as one summary per day, route
  and program. That is the award calendar.
- Each result is cached: record `via: "mcp:seats-aero"`, `confidence: "medium"` and "cached, seen
  by seats.aero at <time>" in `notes` when the result says when it was cached.
- If a result lacks taxes, take them from the program site (Smiles shows them without login) or
  mark them estimated.
- Confirm the dates that matter on the program's own site before the user acts. Tell the user
  not to transfer points into a program until the seat is confirmed there: transfers are usually
  one-way and irreversible.
- Alerts are a Pro feature and are created only when the user asks for one; creating an alert is
  a change to the user's account.

## Partner API (for reference)

Pro includes an API key (sent in a `Partner-Authorization` header), about 1,000 calls per day,
non-commercial use. Endpoints include a cached search, bulk availability per program, trip
details and routes. Live search through the API needs a commercial agreement. The MCP is the
simpler route for an agent; never ask the user to paste the key into chat.
