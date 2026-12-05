# Split stay across two listings

When the listing the user prefers (A) is free for only part of the trip, the stay can be split:
A for the nights it is free, another listing (B) for the rest. Airbnb's own split-stay suggestions
are not exposed through any MCP, so build it by hand. Works the same across sites (A on Airbnb,
B on Booking is fine).

## Procedure

1. **Fix the window in nights.** Trip check-in date `d0`, check-out date `dN`. If transport arrives
   or leaves at night, the lodging window is the check-in/check-out dates, not the calendar days of
   the trip.
2. **Find A's blocked nights.** Run the month availability map on A (`airbnb.md`, section 3.3) for
   every month the window touches. Note the first blocked night after `d0` (or the last blocked
   night before `dN`).
3. **Probe A's real limits.** Quote A for exact windows around the boundary, in parallel tabs:
   - `d0 -> dX` (up to the first blocked night),
   - `d0 -> dX+1` (in case the blocked day is checkout-allowed),
   - `d0+1 -> dX` (in case `d0` refuses check-in).
   A free-looking day can refuse check-in or checkout (check-in weekdays, minimum nights, turnover
   days). Keep the longest window that returns a total.
4. **Quote B for the remainder.** For every candidate B, quote exactly the leftover window
   (`dX -> dN`, plus `dX+1 -> dN` if A's best window ended one day later). Run all candidates in
   parallel. Report the ones that fail and why ("free only until dY", "night dZ blocked",
   "minimum 7 nights").
5. **Never prorate.** Re-quote each segment with its own dates. Totals are not linear in nights:
   - the cleaning fee is charged once per stay, so two segments pay it twice;
   - minimum-night rules can reject a short segment entirely;
   - weekly or monthly discounts disappear when a stay is cut below the threshold;
   - weekend and holiday nights cost more than weekdays.
6. **Check the move day.** A's checkout hour must be before B's check-in hour (e.g. checkout 11:00,
   check-in 15:00); note the hours in between (luggage, working from somewhere if the user works).
   Add the transfer between A and B (time, cost) if they are not walking distance.
7. **Compare against the alternatives**: the best single listing for the whole window, and the
   split with each viable B.

## Presentation

One row per segment, then the combined line, next to the best single-listing option:

| Option | Segment | Dates | Nights | Total (fees incl.) |
|---|---|---|---|---|
| Split A + B1 | A: Garden studio (4.9, 210) | YYYY-MM-DD -> YYYY-MM-DD | 9 | 1,350 |
| | B1: Flat near the station (4.8, 95) | YYYY-MM-DD -> YYYY-MM-DD | 5 | 980 |
| | **Combined** + transfer 25 | | **14** | **2,355 (168/night)** |
| Single listing | C: Two-bedroom apartment (4.7, 60) | YYYY-MM-DD -> YYYY-MM-DD | 14 | 2,600 (186/night) |

(Generic example numbers.) State the move day and hours under the table, and list the B candidates
that dropped out with the reason.

## Quote records

Emit one record per segment, each with its own `start`, `end` and total, and put the pairing in
`notes` ("split with <other title>, segment 1 of 2"). Use `availability: "partial"` on A's record
for the full window and `ok` on each segment record that returned a total.
