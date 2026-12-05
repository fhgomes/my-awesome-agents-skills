---
name: award-search
description: >-
  Find award (miles / points) prices for flights and judge whether redeeming is worth it: seats.aero
  MCP for cached award availability, manual read-only recipes for the Brazilian programs Smiles
  (GOL), Azul Fidelidade and LATAM Pass, deep links plus a user-pasted miles price as the fallback,
  and a valuation per 1,000 miles measured against the cash fare AND the cheapest real alternative
  for the same trip (bus, car, another flight), against the cost of acquiring the miles, with club
  discounts, taxes, balances and expiry taken into account. Use WHENEVER the user asks "how many
  miles to fly X to Y", "is it worth using my miles", "should I pay with points or cash", "how much
  is my milheiro worth", "value per 1,000 miles", "cents per point", "search award seats", "check
  Smiles / Azul / LATAM Pass prices", "award availability", "seats.aero", "is this redemption
  good", or compares a miles price with a ticket price. Returns quote records (kind award) and a
  verdict; never buys miles, transfers points, holds or issues tickets. Also triggers on the
  equivalent phrases in other languages.
---

# Award search and miles valuation

Two jobs: (1) find what a flight costs in miles or points, plus the cash paid on top, and (2) say
whether spending miles on it beats paying cash, measured against what the trip would really cost
without miles. The second job matters more: a redemption that looks great against an expensive
flight can be bad when the traveler would otherwise take a cheap bus.

Facts are as of 2026-12 unless a line says otherwise. Program sites change often; section 6 lists
what to re-verify.

## 0. Ground rules

- **Never** buy miles, transfer points between programs, join a club, hold an award, issue a
  ticket, or change anything in the user's loyalty account. Hand off with a link and the numbers.
- **Never log in for the user and never type a password.** Logging in is the user's own action,
  in their own browser. If the user is already logged in and asks, the agent may read award prices
  on that page; it does not open account, profile or statement pages unless the user asks for them.
- Ask the user for balances, expiry dates and club membership; do not go looking for them.
- A blank page, a login redirect, a challenge page or an empty list is **not** "no award space":
  record `availability: "unknown"` with the reason.
- Prices are snapshots. Every quote carries `seen_at` and `source`; cached sources (seats.aero
  public tier) say "cached". Award taxes not seen on the page are marked as estimates.
- Human pace (one request every few seconds), low volume, no CAPTCHA or WAF bypass, no cookie
  export/import, never read browser profile files on disk. Prefer the official MCP; browse program
  sites only at personal scale for the user's own search.
- Work in parallel: each date and each program is an independent search (separate tabs or
  subagents). Each worker creates and closes only its own tabs; never close tabs while a browser
  subagent is still running.
- Browser JS outputs that contain query strings may be blocked by the browser tool: return text,
  numbers and paths, not full URLs with query strings.
- No personalized financial advice: the verdict is arithmetic on the user's own numbers, not a
  recommendation to buy or sell miles.

## 1. Route table

| Need | Source | Login | Confidence | Verified |
|---|---|---|---|---|
| Award availability, many dates at once | **seats.aero MCP** ([references/seats-aero.md](references/seats-aero.md)), public tier: no account, **cached** results, departures within **60 days**, about 1,000 requests per IP per day | none | high for "space existed when cached"; re-check before acting | 2026-12 |
| Same, beyond 60 days, live search, alerts | seats.aero **Pro** (paid, OAuth via the MCP login) | user's own subscription | high | 2026-12 |
| Smiles (GOL and partners) | seats.aero (covers `smiles`) or the manual recipe in [references/smiles.md](references/smiles.md) | **not needed** to see GOL award prices, the cash price next to them, the neighbour-days strip and the boarding tax | high for GOL flights; partner airlines may need login | 2026-12 |
| Azul Fidelidade | seats.aero (covers `azul`) or [references/azul-fidelidade.md](references/azul-fidelidade.md) | **not needed** for points prices (`cc=PTS`) and cash prices (`cc=BRL`); boarding tax needs login | high for points; tax is an estimate | 2026-12 |
| LATAM Pass | [references/latam-pass.md](references/latam-pass.md): **login required**; seats.aero does **not** cover it | the user logs in, or pastes the price | medium (depends on the user) | 2026-12 |
| Any program, no tool works | Deep link for the user plus a **user-pasted** miles price and taxes; the agent computes the value | user | as good as what is pasted | - |
| Other programs (US/EU/Asia) | seats.aero first (it covers a few dozen programs); else the program's own site, same rules | varies | see [references/other-programs.md](references/other-programs.md) | 2026-12 |
| Valuation | `scripts/miles_value.py` plus [references/valuation.md](references/valuation.md) | none | the formula is exact; thresholds are rules of thumb | 2026-12 |

Avoid: paid third-party scrapers for Brazilian programs (several marked deprecated), any route that
needs the user's session cookies outside their browser, and "alerts" promised for programs with no
alert feature (only seats.aero Pro offers award alerts through the MCP).

## 2. Procedure

1. **Intake.** Origin and destination (city or airport; a city code such as `SAO` covers every
   airport of that city), dates and flexibility, passengers, cabin, bags. Then ask, in one message:
   - Which programs do you hold, with what balance, and **when do they expire**?
   - Are you in a paid club (Clube Smiles, Clube Azul, Clube LATAM Pass)? Clubs can show lower
     award prices and lower the cost of acquiring miles.
   - Were the miles **earned or already sitting there** (sunk), or would you **buy or transfer**
     miles for this trip? If buying, what would 1,000 miles cost you?
   - What is the **real alternative** for this trip if not this award: the cash flight, or a bus,
     a car, a different airport? Use the cheapest option the user would actually take.
2. **Cash references.** Get the cash fare of the same flight (same date, cabin and bag rules).
   Smiles and Azul show it on the same search (section 3). Otherwise use the cash-fare skill
   (see also `flight-search`) or ask. Get the cost of the real alternative door to door (see also
   `bus-search`, `trip-planner`).
3. **Award search.**
   - seats.aero first when the dates are within 60 days or the user has Pro: query a whole month
     per route rather than day by day. Record each day and program as a quote with
     `via: "mcp:seats-aero"` and note "cached".
   - Then confirm on the program site the dates that matter (the recipes below), in parallel tabs:
     one tab per program and date. Cached availability is a lead, not a fact.
   - LATAM Pass: give the user the search link and ask them to log in themselves and paste the
     miles price and taxes, or read the page if they ask you to after logging in.
4. **Value it.** For each candidate, run the script with the same scope for every number (all per
   person, or all for the whole party):
   ```bash
   python scripts/miles_value.py --cash <cash fare> --taxes <award cash part> --miles <miles> \
       [--alt <cheapest real alternative>] [--acq <cost per 1,000> | --program smiles|azul|latam] \
       [--expiring] [--json]
   ```
   It prints value per 1,000 against the cash fare and against the alternative, takes the lower
   one as the value actually captured, and compares it with the acquisition cost.
5. **Present.** Verdict first in one line, then the quote table (section 4), then the caveats:
   cached vs live, estimated taxes, club vs regular price used, whose miles (account holder
   discounts), and "nothing was redeemed or booked". Offer cheaper neighbour days when the program
   shows them.

## 3. Site recipes (summary)

Full recipes, URL patterns and traps are in `references/`. Wait times are typical for a real
browser; most browser tools cap a single wait at 10 s, so chain waits.

| Program | Search URL pattern | Date format | Load | What the page gives without login |
|---|---|---|---|---|
| Smiles | `https://www.smiles.com.br/mfe/emissao-passagem/?adults=N&...&departureDate=<EPOCH_MS>&tripType=2&originAirport=XXX&destinationAirport=YYY...` | epoch **milliseconds** of the date at **12:00 local** (Brazil, UTC-3) | ~8 s | miles per fare, the cash price on the same card, club vs regular miles, a strip with neighbour days, boarding tax after a confirm step |
| Azul Fidelidade | `https://www.voeazul.com.br/br/pt/home/selecao-voo?c[0].ds=XXX&c[0].std=MM/DD/YYYY&c[0].as=YYY&p[0].t=ADT&p[0].c=N&p[0].cp=false&f.dl=3&f.dr=3&cc=PTS` | **MM/DD/YYYY** | 10-15 s | points per person with `cc=PTS`; the same search with `cc=BRL` gives cash |
| LATAM Pass | `https://www.latamairlines.com/br/pt/oferta-voos?origin=XXX&outbound=YYYY-MM-DDT15:00:00.000Z&destination=YYY&inbound=null&adt=N&chd=0&inf=0&trip=OW&cabin=Economy&redemption=true&sort=RECOMMENDED` | ISO timestamp | - | nothing: redirects to the login page |

Key traps (details in the references):

- **Smiles date off by one.** Compute the epoch for 12:00 at UTC-3, then **read the date in the
  results header** before trusting any number. A wrong epoch shows the next or previous day with no warning.
- Smiles: the generic page-text tool can return only a banner; read `document.body.innerText` and
  slice between the filter area and the trip-taxes block.
- Smiles boarding tax: select a fare, confirm the selection, decline the fare-upgrade offer; the
  taxes block then shows miles and cash for the whole party.
- Azul: run the same URL twice, `cc=PTS` and `cc=BRL`, to get points and cash for the same flights.
  A page still showing `@cidade - @aeroporto` placeholders has not loaded: re-navigate and wait.
- Cookie banners: essential cookies only, never "accept all".

## 4. Output

Every award quote is a record of the shared quote schema. In `award`, miles and taxes use the
same passenger scope as `price`; say which in `notes`. `price` holds the **cash fare of the same
flight** when it was seen (it feeds the valuation); otherwise leave `price` null.

```json
{
  "kind": "award",
  "source": "smiles",
  "via": "browser",
  "title": "GOL 1234, direct, economy",
  "link": "https://www.smiles.com.br/mfe/emissao-passagem/",
  "seen_at": "2027-01-20T10:15:00-03:00",
  "start": "2027-03-15T08:10",
  "end": "2027-03-15T09:15",
  "origin": "CGH",
  "destination": "SDU",
  "pax": 2,
  "price": {"amount": 1300.0, "currency": "BRL", "scope": "total", "includes_fees": false},
  "award": {"program": "smiles", "miles": 70000, "taxes": 120.0, "currency": "BRL"},
  "availability": "ok",
  "class": "economy",
  "notes": "regular (non-club) miles; taxes seen after confirm step; value 16.9 BRL/1,000 vs cash, 7.1 vs bus; verdict: pay cash",
  "confidence": "high"
}
```

Rules for the table shown to the user: one row per flight and program with miles, taxes, cash
fare, value per 1,000 vs cash, value vs the real alternative, verdict. Flag cached rows, estimated
taxes, club prices, and the airport (a cheap award from a far airport needs the transfer added to
the alternative side of the comparison too).

Valuation thresholds and acquisition costs, with dates and sources, are in
[references/valuation.md](references/valuation.md). In short (rules of thumb, BRL, mid-2026):

| Value captured per 1,000 miles | Reading |
|---|---|
| below the acquisition cost of that program (about 14-16 for Smiles/Azul, about 26 for LATAM Pass) | pay cash |
| from the acquisition cost to about 1.5x it | marginal: only with idle miles and no better use |
| about 25-35 | fine |
| above about 35 | good |
| above about 50 | excellent |

## 5. Gotchas

| Symptom | Cause | Fix |
|---|---|---|
| Smiles results look plausible but are for the wrong day | `departureDate` epoch off by one day (time zone or midnight instead of noon) | Epoch for 12:00 at UTC-3; read the header date back every time |
| Page-text tool returns only a credit-card banner on Smiles | it picked the wrong element | Read `document.body.innerText`, slice the results block |
| Azul page shows `@cidade - @aeroporto` or an error dialog | still loading (10-15 s) or a transient error | Dismiss, re-navigate, chain two waits |
| Azul boarding tax missing | selecting a fare opens a login modal | Report taxes as an estimate (domestic economy is usually tens of BRL) and say so, or ask the user |
| LATAM search lands on an auth page | LATAM Pass award search requires login | `availability: "unknown"`, reason "login required"; hand the link to the user |
| Screenshot or JS fails with "Cannot access a chrome-extension:// URL of different extension" | another extension injected a frame after a login redirect | Navigate the tab to the site's home, then back to the search URL |
| Redemption looks great but the user would take a bus | valued only against the flight | Always pass `--alt`; the captured value is against the cheaper reference |
| Points price looks half the cash fare's worth | points are **per person**, cash was the party total (or the reverse) | Put every number in one scope before dividing |
| Value differs between club and regular prices | the page shows both (club miles first) | Use the price the user actually gets; state which |
| Azul total slightly lower than computed | account-holder discount applies only when the holder flies | Say whether the holder is on the trip |
| Miles price tracks the cash fare every day | dynamic award pricing (GOL, Azul): value per 1,000 stays near a market rate | Look for outliers (promotions) across dates instead of re-checking one date |
| seats.aero shows space the site does not | cached data | Re-check on the program site; tell the user not to transfer points until confirmed there |
| Cheap award, but from a far airport | city codes cover several airports | Add the ground transfer to the award side and compare door to door |
| Cash fare without a bag vs award with a bag | different fare rules | Add the bag fee to the cash side, or compare like with like |

## 6. Freshness

Re-verify before relying on these (all checked 2026-12 unless noted):

- seats.aero: public tier limits (60 days, cached, ~1,000 requests/IP/day), the program list
  (`smiles` and `azul` yes, LATAM Pass no), Pro price (was US$9.99/mo; reported US$12.99/mo from
  2026-11, not confirmed on the terms page). The MCP's capabilities tool reports current limits.
- Smiles and Azul award prices visible without login; Smiles boarding tax via the confirm step;
  Azul tax behind login; LATAM Pass behind login.
- URL parameter names and date formats of all three program sites.
- Acquisition costs and thresholds in [references/valuation.md](references/valuation.md): dated
  mid-2026, they move with bonus-transfer promotions, club prices and program devaluations. Treat
  them as stale after about 3 months and ask the user for their own cost.
