# Other programs (generic notes)

The Brazilian recipes are the detailed part of this skill. For any other program, the same rules
and the same valuation apply; only the data source changes.

## Where to look, in order

1. **seats.aero MCP** — covers a few dozen programs (US, Canadian, European, Asian, Middle
   Eastern, Australian). Cached within 60 days without an account; Pro for the full horizon.
   See [seats-aero.md](seats-aero.md).
2. **The program's own award search**, in the user's browser, read-only. Many require login:
   hand the link to the user and let them log in or paste the result.
3. **User-pasted price**: miles, taxes and fees, carrier, flight numbers, fare rules.

## Valuation in cents

Programs priced against USD/EUR are usually valued in **cents per point (cpp)**:

```
cpp = (cash fare - taxes and fees) / points x 100
```

`scripts/miles_value.py` works in any currency: pass amounts in that currency and `--currency`
as a label; `--acq` in the same currency per 1,000 points (1.5 cpp = 15 per 1,000).

Compare with a published valuation **that carries a date** (several travel sites publish monthly
tables, often as a floor and a ceiling). Do not hard-code one without its date; they move.

## Traps common outside Brazil

- **Carrier-imposed surcharges** ("fuel surcharges") can make the cash part of an award hundreds
  of dollars; always include them in `taxes`.
- **Transfers from card points are usually instant but irreversible.** Never transfer; tell the
  user to confirm the seat on the airline's own site first.
- **Holds**: some programs let members hold an award for a few days. Placing a hold is the user's
  action, not the agent's.
- **Partner awards** may be visible on one program's site and not on another's, at very different
  prices for the same seat; compare programs when the user holds several currencies.
- **Dynamic vs fixed charts**: on dynamic programs the value per 1,000 tracks the cash fare; on
  fixed charts it swings, and the best values are where cash is expensive.
