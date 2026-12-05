# Smiles (GOL) — manual recipe

Verified 2026-12 in a real browser, without login, for GOL-operated domestic flights. Partner
airlines may need login (forum reports, unconfirmed). Read-only: the agent never selects a fare
past the taxes step, never logs in, never issues.

## Search URL

One-way, one segment:

```
https://www.smiles.com.br/mfe/emissao-passagem/?adults=<N>&cabin=ALL&children=0&departureDate=<EPOCH_MS>&infants=0&isElegible=false&isFlexibleDateChecked=false&returnDate=&searchType=g3&segments=1&tripType=2&originAirport=<ORIG>&originCity=&originCountry=&originAirportIsAny=<true|false>&destinationAirport=<DEST>&destinCity=&destinCountry=&destinAirportIsAny=<true|false>&novo-resultado-voos=true
```

| Parameter | Meaning |
|---|---|
| `adults`, `children`, `infants` | passenger counts |
| `departureDate` | epoch **milliseconds** of the departure date at **12:00 local time** (UTC-3 for most of Brazil) |
| `tripType=2` | one-way (observed). Search the return as a second one-way: swap origin/destination and the two `...IsAny` flags |
| `originAirport` / `destinationAirport` | IATA code; a **city code** (`SAO`, `RIO`) needs `...IsAny=true` and covers every airport of the city |
| `cabin=ALL` | all cabins |

Compute the epoch (both give the same number; 12:00 at UTC-3 = 15:00 UTC):

```bash
python -c "from datetime import datetime,timezone,timedelta as t; print(int(datetime(2027,3,15,12,tzinfo=timezone(t(hours=-3))).timestamp()*1000))"
# 1805122800000
```

```js
Date.UTC(2027, 2, 15, 15)   // months are 0-based in JS: 2 = March
```

**Verify the date.** The results header shows the date the site applied (weekday, day, month).
Read it back after every navigation. An off-by-one epoch produces a perfectly normal page for
the wrong day; this has happened in practice.

## Reading the results

- Wait about 8 s after navigation.
- The generic page-text tool may return only a credit-card banner. Read the body instead and slice
  between the filter bar and the end of the list:
  ```js
  const t = document.body.innerText;
  const a = t.search(/Filtrar/), b = t.search(/Taxas da viagem|Chegamos ao fim/);
  t.slice(a, b > a ? b : a + 6000)
  ```
- Each flight card reads like "from 50,000 miles **or R$ 980**": the **cash price of the same
  flight is on the same card**. Record both; it is exactly what the valuation needs.
- The **date strip** at the top lists the lowest miles for neighbour days ("no flights" when
  empty). It is a free flexible-date scan: report cheaper neighbours to the user.
- Fares come in brands. Expand every card to see the club price and the regular price:
  ```js
  for (const b of [...document.querySelectorAll('button')]
         .filter(b => b.innerText.trim() === 'Selecionar tarifa')) {
    b.click(); await new Promise(r => setTimeout(r, 1500));
  }
  ```
  The card then shows the price for club members (label mentions "Clube Smiles" and the top
  tiers) and the "fare for Smiles customers" (regular). Use the one the user actually gets.

## Boarding tax without login

1. Select a fare ("Selecionar tarifa", then the fare brand).
2. Click "Confirmar seleção" (confirm selection).
3. An upgrade offer opens: choose "Manter tarifa atual" (keep current fare).
4. The "Taxas da viagem" (trip taxes) block shows `Milhas <n> | Dinheiro R$ <amount> | Smiles & Money`
   for **the whole party**. Divide by passengers if the rest of the quote is per person.

The four steps can be chained in one script with ~1.5 s sleeps between clicks. Stop there: the
next step asks for login and would start an issuance.

## Notes

- Award prices on GOL track the cash fare (dynamic pricing), so value per 1,000 tends to sit near a
  market rate on every date; promotions show as outliers in the date strip.
- "Smiles & Money" (miles plus cash) is a different price point: add its cash part to `taxes`
  when valuing it.
- Club membership lowers both the displayed award price on some fares and the cost of acquiring
  miles; ask, do not assume.
