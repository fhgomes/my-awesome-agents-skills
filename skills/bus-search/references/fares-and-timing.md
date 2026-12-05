# Fare behavior and timing (Brazil, as of 2026-12)

Guidance for the advice an agent gives around quotes. Each item is marked **[sourced]** (public
regulation or press report, 2024-2026) or **[assumption]** (reasonable but not verified with
data). Present assumptions as such.

## Regulation

- **[sourced]** Since 2024-02 (Res. ANTT 6.033/2023), interstate fares are free-priced under
  authorization; the old coefficient-indexed ceiling is gone. Dynamic pricing has been allowed since
  2019.
- **[sourced]** Carriers may price differently by seat, time, section and point of sale on the same
  trip (ANTT passenger guide).
- **[sourced]** Sales must open **at least 30 days** before the trip (ANTT booklets; the wording
  varies between "30 days" and "30 business days" across documents). There is no regulated maximum.
- **[assumption]** In practice many carriers open 60-180 days ahead. Check the carrier's calendar:
  a date with no trips at all may simply not be on sale yet (`unknown`, not `unavailable`).

## Dynamic pricing

- **[sourced]** Large groups price by lead time, load factor, seasonality and competition between
  intermediate stops; at least one major group moved to machine-learning pricing in 2026-11.
- **[sourced]** ANTT reported average interstate fares up ~3% and short routes up ~22% in 2026 while
  operator revenue fell.
- Consequence for the skill: **quote every date separately**. A holiday surge can start on one
  specific day, and the same sleeper can jump from one day to the next while another operator's
  barely moves.

## Lead time and holidays

- **[sourced]** Carriers advertise up to ~50% off for early purchase; in the Nov/Dec high season the
  average purchase lead time grew sharply (marketplace data).
- **[sourced, older dataset]** Around Christmas and New Year, the days just **before** the holiday
  are the most searched and the scarcest; fares **on Dec 24 and Dec 31 themselves** averaged ~30%
  lower in one historical dataset because people travel earlier.
- **[assumption]** For holiday peaks, buy outbound and return as soon as sales open; sleeper seats
  sell out first. Last-minute dips exist but are not reliable.

## Day of week

- **[assumption]** The usual pattern (Friday and Sunday evenings expensive, Tuesday/Wednesday cheap)
  has no public Brazilian dataset behind it. If the user is flexible, quote ±1-2 days and let the
  numbers speak.

## Promotions

- **[sourced]** Flash sales are frequent (new-line launches at R$ 9.99-49.99, customer-day sales at
  50% with a per-CPF ticket limit). Some groups run opaque "outlet" fares (carrier or time revealed
  only after purchase).
- Mention a live promo if seen; do not hunt for promos with repeated searches.

## Overnight sleeper vs hotel night

**[assumption — design heuristic]**

```
saving = (cheapest acceptable daytime fare + hotel night + value of the lost day) - sleeper fare
```

Valid only when: class is sleeper or sleeper-bed; departure around 21:00 or later; arrival not
before ~05:30-06:00 or there is a place to go at that hour; boarding and arrival points are safe at
those hours. A 22:40 departure on a ~6 h route arrives around 05:00: flag it as "too early" unless
the user has early check-in. Compute per person and for the group; lodging is often priced per room,
so a hotel night saved is worth more per person when traveling alone.

## Plane as a comparator

- **[sourced]** High airfares in 2025-26 pushed demand to buses; some bus sellers now list flights
  next to buses. On short and medium routes compare door-to-door time and the bag allowance, not
  only the fare.
