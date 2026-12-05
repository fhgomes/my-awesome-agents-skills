# Seat classes: ANTT levels and marketing names (as of 2026-12)

Compare like with like. Every quote gets a normalized class, the carrier's exact label, and two
flags: `solo` and `double_deck`.

## 1. Current ANTT comfort levels (Res. ANTT 6.033/2023)

The class must be printed on the ticket. Minimums from the ANTT passenger guide:

| Level | Name | Min. final recline from vertical | Min. distance to the seat ahead | Normalized | Rank |
|---|---|---|---|---|---|
| A | cama | 80° | — | `sleeper-bed` | 5 |
| B | leito | 50° | 48 cm | `sleeper` | 4 |
| C | semileito | 45° | 37 cm | `semi-sleeper` | 3 |
| D | executiva | 40° | 28 cm | `executive` | 2 |
| E | básica (convencional) | — | 26 cm | `basic` | 1 |

Any seat on a bus **without air conditioning or without a toilet** counts as level E, whatever the
label says.

## 2. Older, more detailed spec (Res. ANTT 5.368/2017, Annex III)

Superseded as the rule, but it still describes much of the fleet and explains the labels.
Medium confidence as a description of today's buses.

| Class | Recline | Recline stages | Seat width | Leg rest | Layout |
|---|---|---|---|---|---|
| Convencional | 32° | 2 | 43 cm | no | 2+2 |
| Executivo | 40° | 3 | 45 cm | no | 2+2 |
| Semileito | 45° | 4 | 45 cm | yes | 2+2 |
| Leito | 50° | 4 | 50 cm | yes | max 3 per row (2+1) |
| Cama | 80° | 7 | 50 cm | extends to horizontal | 2+1 or 1+1+1 |

## 3. Marketing names → normalized class

| Label seen on sellers | Normalized | Flags | Confidence |
|---|---|---|---|
| Convencional, Básica | `basic` | — | High |
| Executivo, Executiva | `executive` | — | High (some carriers sell semileito under this name) |
| Semileito, Semi-leito, Semi leito, Semi - Leito | `semi-sleeper` | — | High |
| Leito | `sleeper` | — | High |
| Leito Individual | `sleeper` | `solo` | High |
| Leito Cama, Leito-cama | `sleeper-bed` (sometimes `sleeper`) | — | Medium: check the recline or photo |
| Leito Cama Individual | `sleeper-bed` | `solo` | Medium |
| Cama | `sleeper-bed` | — | Medium |
| Cama Premium | `sleeper-bed` | — | Medium |
| Cama Premium Individual, Cama Individual | `sleeper-bed` | `solo` | Medium |
| Cabine Cama, Leito Cabine | `sleeper-bed` with curtain or door partition | (often `solo`) | Low-Medium |
| Leito Total | whole bus is sleeper (vs a mixed double-deck) | — | Low |
| DD, Double Deck | class depends on the deck/seat | `double_deck` | Medium |
| "Premium", "Conforto", "Plus" with no level | unknown: read the spec | — | Low |

"Individual" = the single seat on the one-seat side of a 2+1 row, no neighbor.

## 4. Comparison rules

1. Normalize, then filter by the user's floor ("sleeper or better" = rank ≥ 4).
2. Within one rank, compare price; prefer `solo` when the user travels alone and price is close.
3. Show cheaper lower classes in a separate block, labeled ("basic seat, not a sleeper").
4. When a user says "leito-cama", include levels A and B, labeled, and ask if the difference
   matters to them.
5. On a double-deck bus, the class belongs to the seat; record the class of the seat that was priced.
6. Premium classes are sometimes cheaper than lower ones on the same trip or day (dynamic pricing).
   Report it rather than assuming a data error.
7. Gratuity and 50% seats apply only on trips that offer basic (convencional) service; a sleeper-only
   trip may not carry them.
