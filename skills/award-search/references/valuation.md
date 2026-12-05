# Valuing a redemption

## The formula

```
value per 1,000 miles = (reference cash cost - cash paid on the award) / miles x 1000
```

- **Cash paid on the award** = boarding taxes + fees + the cash part of a miles+money fare.
  Miles never pay taxes on LATAM Pass and usually not elsewhere either.
- **Same scope everywhere**: all per person, or all for the whole party. Points prices are often
  per person while cash totals are per party; mixing them halves or doubles the result.
- **Like with like**: same flight (or at least same day, airport and cabin), same bag rules. If the
  award includes a checked bag and the cash fare does not, add the bag fee to the cash side.
- For programs priced in cents (US/EU programs), the same idea is usually written as
  **cents per point** = (cash - taxes) / points x 100.

`scripts/miles_value.py` does the arithmetic and the comparison below.

## Two references, not one

1. **The cash fare of the same flight.** This answers "is this a good award by the airline's own
   price". It is what most calculators stop at.
2. **The cheapest real alternative for the same trip.** The miles only replace what the traveler
   would otherwise have spent: if they would take a bus, drive, or fly from another airport, that
   is the reference. Count it door to door (transfers, bags, tolls, an extra night saved by an
   overnight bus).

The value actually captured is the **lower** of the two. Example with invented numbers, per
person: cash flight 650, award 30,000 miles + 40 taxes, bus 260.

| Reference | Value per 1,000 |
|---|---|
| vs the cash flight | (650 - 40) / 30 = **20.3** — looks fine |
| vs the bus the traveler would take | (260 - 40) / 30 = **7.3** — poor |

Spending 30,000 miles here saves 220 in cash, not 610. That is the number to show.

## Against the cost of the miles

Compare the captured value with what 1,000 miles cost to acquire. Acquisition references in BRL
per 1,000, **as of mid-2026**. They move every month with bonus-transfer promotions (bank points
to airline programs), club prices and program devaluations; ask for the user's real cost.

| Program | List price to buy | Typical "good" acquisition cost (mid-2026) | Notes |
|---|---|---|---|
| Smiles | about R$ 80 | about R$ 15.50-16 | Clube Smiles plans start around R$ 44/month; at its best a club lowered the cost to about R$ 11 (2025) |
| Azul Fidelidade | about R$ 70 | about R$ 13-16 | best bonus transfers have reached about R$ 12 |
| LATAM Pass | about R$ 70 | about R$ 25-26 | most expensive to acquire, but often the cheapest redemptions in miles |

Sources: Melhores Destinos (2025-06), Cartões e Viagens price tracker (2026-06), Pontos pra Voar
(2026), plus one low-confidence 2026 blog. Links below.

## Thresholds (rules of thumb, no official basis)

| Captured value per 1,000 (BRL) | Reading | Source |
|---|---|---|
| below the program's acquisition cost | pay cash: the miles are worth more elsewhere | consensus of Brazilian miles blogs |
| below about 20 | usually pay cash | 2026 guides |
| about 25-35 | OK | 2026 guides |
| above about 35 (another guide says 40) | good | 2026 guides (low confidence) |
| above about 50 | excellent | 2026 guides (low confidence) |

Field observation (2026-12, domestic economy): dynamic award pricing on GOL and Azul kept most
dates near **R$ 18-20 per 1,000**; a few dates fell to about R$ 10-12 (bad) and some rose above
R$ 20 (good). Long-haul premium cabins can reach far higher values; a published 2025 example
valued a business-class redemption at about R$ 89 per 1,000 against an acquisition cost near R$ 15.

The script's default verdict: below the acquisition cost = pay cash; from 1x to 1.5x = marginal;
1.5x or more = redeem. Tune `--good-ratio` if the user wants a stricter bar.

## Questions that change the answer

- **Balance and sunk cost.** Miles already in the account were paid for (or earned) in the past;
  that money is gone either way. Their opportunity cost is what they would fetch in the next best
  redemption, which is roughly the acquisition cost. So the bar is the same, but a user with no
  balance would have to **buy** miles, and then the purchase price (often well above the "good"
  cost) is the bar.
- **Expiry.** Miles that expire before any other planned use are worth zero if unused: any positive
  value beats losing them (`--expiring`). Ask for the expiry date.
- **Club membership.** Clubs can show lower award prices on some fares and lower the acquisition
  cost; use the price the user would actually see, and their real acquisition cost.
- **Who flies.** Some programs discount when the account holder is a passenger.
- **Flexibility.** Award tickets can have different change and refund rules than the cash fare;
  mention it when the user's plans are uncertain.
- **Bought for this trip.** If the user would buy or transfer miles just for this redemption, the
  value must beat the price they would pay **this month**, including any bonus they can actually
  get. The agent never buys or transfers.

## Sources

- Melhores Destinos, value of Azul/LATAM/Smiles miles (2025-06):
  https://www.melhoresdestinos.com.br/valor-milheiro-azul-latam-smiles-2025.html
- Cartões e Viagens, miles price tracker (2026-06): https://cartoeseviagens.com.br/cotacao-milheiro
- Cartões e Viagens, how to compute the value of an award: https://cartoeseviagens.com.br/calcular-valor-passagem-com-milhas
- Cartões e Viagens, is Clube Smiles worth it: https://cartoeseviagens.com.br/smiles/clube-smiles-vale-a-pena
- Pontos pra Voar, LATAM Pass fixed-table increase: https://pontospravoar.com/mais-um-aumento-latam-pass-encarece-resgates-na-tabela-fixa/
- flypass.ai, what Smiles/LATAM/Azul miles are worth today (2026, low confidence):
  https://flypass.ai/post/quanto-o-milheiro-da-smiles-latam-e-azul-realmente-vale-hoje
- Pattern credit: borski/travel-hacking-toolkit (MIT) keeps a points-valuation table with floor,
  ceiling and an expiry date per entry; apply the same discipline to any table you keep.
