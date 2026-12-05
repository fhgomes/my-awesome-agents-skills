# LATAM Pass — login required

Verified 2026-12: the award search redirects to the LATAM login page. There is no public API and
seats.aero does not cover LATAM Pass. The official redemption guide (updated 2026-02) also says
to log in before searching with miles, and that the best miles+money offers only appear when
logged in.

## What the agent does

1. Build the search link and give it to the user:
   ```
   https://www.latamairlines.com/br/pt/oferta-voos?origin=<ORIG>&outbound=<YYYY-MM-DD>T15:00:00.000Z&destination=<DEST>&inbound=null&adt=<N>&chd=0&inf=0&trip=OW&cabin=Economy&redemption=true&sort=RECOMMENDED
   ```
   `outbound` is an ISO timestamp; 15:00 UTC is noon in Brazil. The same link with
   `redemption=false` gives the cash fares for the same flights.
2. Ask the user to **log in themselves** in their own browser. The agent never types the
   password, never handles one-time codes, never stores the session.
3. Then either:
   - the user pastes, per flight: flight number and times, miles per person, taxes, fare brand,
     and the cash price of the same flight; or
   - the user asks the agent to read the page in their logged-in browser. Read the results list
     only; do not open the account, the balance page or the fare-selection steps.
4. Record quotes with `via: "user-pasted"` or `via: "browser"` and value them as usual.

If nothing can be read: `availability: "unknown"`, reason "login required".

## Notes

- Miles cannot pay the taxes on a LATAM Pass award; taxes are always cash.
- LATAM Pass miles are the most expensive of the three Brazilian programs to acquire (about
  R$ 25-26 per 1,000 as of mid-2026), so the bar for a good redemption is higher than for Smiles
  or Azul. See [valuation.md](valuation.md).
- Fixed-table award prices were raised during 2025-2026; do not reuse an old miles price.
- After a login redirect, a tab can start failing screenshots and scripts with "Cannot access a
  chrome-extension:// URL of different extension". Navigate the tab to the site's home and back.
