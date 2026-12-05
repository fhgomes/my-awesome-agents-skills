# Comparing fares fairly

A fare is only comparable with another (or with a bus, or with a miles redemption) once both are
expressed as **door-to-door cost and time for the whole party**. This file is the checklist.

## 1. The comparison line

For each option, compute:

```
total = fare (whole party, both directions if round trip)
      + bag fees not included in the fare (per person, per direction)
      + seat fees only if the user requires seats together and the fare does not include them
      + ground transfer to the departure airport (both trips if round trip)
      + ground transfer from the arrival airport (both trips if round trip)
      + parking at the airport, if driving
door_to_door_time = transfer to airport + check-in buffer + flight time (incl. connections)
                  + transfer from airport
```

Show the fare and the extras in separate columns so the user can see what moved the total.
Label estimates (bag fees from the airline's published table, transfer from a routing tool) as
estimates.

## 2. Airports and ground transfers

- Many cities have a main hub, a city/domestic airport and secondary low-cost airports 1-2 h away
  (for example London, New York, Paris, Milan, Tokyo). Search the metro code where supported.
- Transfer modes: train/metro/bus (priced per person), taxi/rideshare (per vehicle), own car
  (fuel plus parking per day). Night arrivals may have no public transport: check the last service.
- A far airport also shifts the time window: a 20:00 departure from an airport 90 min away needs
  the user to leave around 17:00.
- If a routing tool is not available, state the assumption ("about 60 min and about X by train,
  from the airport's published information").

## 3. Bags

- Basic economy and most low-cost fares include only a personal item. Some include a cabin bag;
  few include a checked bag.
- Fare brands (basic / standard / flex) on the same flight differ mainly in bags and change rules.
  Compare the cheapest brand **that meets the user's bag need**, not the cheapest brand overall.
- Bag fees are per person and per direction, often cheaper when added online at booking than at
  the airport. Quote the online fee as an estimate and say so.

## 4. One-way vs round trip

- Quote both shapes when the market is mixed: round trip on one ticket, and the best one-way per
  direction (possibly different airlines and airports).
- Two one-ways give flexibility (change one direction without touching the other) but no
  protection across them.
- Round-trip records and one-way records are different kinds: compare like with like, and when
  summing two one-ways, show that it is a sum.

## 5. Per person vs total

- Store `price.scope` as the source states it (`per_person` or `total`).
- Normalize only in the presentation layer: "per person" and "for N" columns side by side.
- A party of N can price higher than N x the single-seat fare when only a few seats remain in the
  cheapest bucket. Search with the real passenger count before giving a final number.
- Children and infants: some sources return fewer or no rows; flag it rather than quoting adult
  fares for children.

## 6. Self-transfer (separate tickets)

Itineraries built from separate tickets (virtual interlining, or two one-ways the user combines):

- A delayed first flight that makes you miss the second is **your** problem: the second airline
  owes nothing, unless the seller offers its own guarantee (read its terms).
- Checked bags usually must be collected and re-checked, so the connection needs leaving and
  re-entering security, and possibly immigration.
- A transit visa may be required to pass immigration at the connecting airport.
- Leave a long buffer (several hours) or avoid it for critical trips.

Label these `notes: "self-transfer, separate tickets"` and keep `confidence` no higher than medium.

## 7. Hidden-city

A hidden-city ticket is booked to a farther destination with a connection in the city the traveller
actually wants, and the traveller leaves at the connection. It can be much cheaper. Risks, which
must be stated every time such a fare is shown:

- **Checked bags** go to the ticketed final destination: carry-on only, and even carry-on may be
  gate-checked on a full flight.
- **Only for one-way trips** (or the last leg): skipping a segment usually cancels every remaining
  segment of the booking, including the return.
- The airline can **reroute** the itinerary (schedule change, irregular operations) through a
  different connection, and the traveller no longer passes through the intended city.
- Most airlines' conditions of carriage prohibit it. Consequences reported include loyalty
  account penalties, removed miles, or a demand for the fare difference.
- Do not attach a loyalty account to such a booking if the user wants to avoid account action.

Skill behaviour: never present a hidden-city fare as the recommendation by default. Show it in a
separate "risky alternatives" line with the risks above, and only include it in the main
comparison if the user explicitly asks after reading them.

## 8. Cached vs live prices

| Source type | Example | How to treat |
|---|---|---|
| Live search | Kiwi, fli, SerpApi, browser page | `confidence: high` for the party searched |
| Indicative cache | Travelpayouts calendar, calendar summaries | Use to choose dates; confirm on a live source before quoting |
| User-reported | pasted text or screenshot | `via: "user-pasted"`; confidence depends on detail |

## 9. Against other modes and miles

- Against a bus or a train: compare door to door, including the night saved by an overnight bus,
  and the transfer to a far airport.
- Against miles: the cash fare from this skill is the input for award-search's value per 1,000
  miles; give it the same flight, date and cabin, and also the cheapest **other** transport, since
  a redemption that replaces a cheap bus is worth much less than one that replaces a flight.
