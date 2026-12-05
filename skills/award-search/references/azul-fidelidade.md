# Azul Fidelidade — manual recipe

Verified 2026-12 in a real browser, without login. Points prices and cash prices are visible;
the boarding tax is not (selecting a fare opens a login modal). Read-only.

## Search URL

```
https://www.voeazul.com.br/br/pt/home/selecao-voo?c[0].ds=<ORIG>&c[0].std=<MM/DD/YYYY>&c[0].as=<DEST>&p[0].t=ADT&p[0].c=<N>&p[0].cp=false&f.dl=3&f.dr=3&cc=<PTS|BRL>
```

| Parameter | Meaning |
|---|---|
| `c[0].ds` / `c[0].as` | departure / arrival station; a city code (`SAO`) covers all its airports, an airport code (`VCP`) only that one |
| `c[0].std` | departure date, **MM/DD/YYYY** (US order) |
| `p[0].t=ADT`, `p[0].c` | adult passengers and their count |
| `f.dl`, `f.dr` | days of flexibility before/after (the ±3-day strip); meaning inferred, not documented |
| `cc` | `PTS` = prices in points; `BRL` = cash |

Run the **same URL twice**, `cc=PTS` and `cc=BRL`, in two tabs: same flights, points and cash
side by side. That pair is the whole input for the valuation (plus taxes).

## Reading the results

- The page needs 10-15 s. Most browser tools cap one wait at 10 s: chain two.
- "Not loaded" signature: template text with `@cidade - @aeroporto` placeholders, or an error
  dialog. Dismiss it, navigate again, wait again.
- Expand the list: click "Ver mais voos" (see more flights) up to three times, then read the body
  text from the "voos encontrados" (flights found) line down to the footer.
- **Points are per person.** Cash with `cc=BRL` follows the page's own scope; check before mixing.
- "Desconto ao titular" (account-holder discount, about 1% in practice) applies only when the
  account holder is one of the passengers. Say which figure you used.

## Boarding tax

Not visible without login. Options, in order: ask the user (logged in, they see it at the fare
step); use the Smiles taxes for the same route and date as a proxy; estimate and label it
"estimated". Domestic economy taxes are usually tens of BRL per person; international can be much
higher.

## Cookie banner

Choose the option that confirms the default choices (essential cookies only). Never "accept all".

## Notes

- Azul award prices are dynamic: on most dates the value per 1,000 sits near a market rate and
  some dates are clear outliers (both good and bad). Scan several dates rather than one.
- Clube Azul membership and bonus transfers from bank programs change the acquisition cost a lot;
  ask the user.
