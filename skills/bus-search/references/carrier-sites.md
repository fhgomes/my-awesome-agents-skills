# Carrier sites in a real browser (verified 2026-12)

Most Brazilian carrier storefronts are JavaScript apps: a plain HTTP fetch gets a "loading" shell,
or at best "from R$ ..." promo teasers that are not tied to a date. Their fares are read in the
**user's real browser** (Claude: claude-in-chrome; other agents: Playwright MCP in `--extension`
mode), logged out is enough, at human pace. Never log in, never select a seat, never open checkout.

## 1. Generic recipe (white-label storefront with a date in the URL)

Several carrier groups run on white-label storefronts whose search URL accepts the date directly.
One such pattern (seen on a carrier group's storefront, 2026-12):

```
https://<storefront-host>/passagem-de-onibus/{origin-terminal-slug}/{destination-slug}?departure_at=YYYY-MM-DD
```

- The **terminal slug matters**: a city with several terminals has one slug per terminal
  (`{city}-{terminal}-{uf}`), and a route may be served from only one of them. Open the route once
  from the site's own search box to learn the slugs, then reuse the path with other dates.
- Return direction: swap the slugs.

Steps per (date × direction):

1. `navigate` to the URL.
2. Wait about **6 s** (client rendering). If the tool caps one wait at 10 s, chain waits for slower
   sites. Text read right after navigation is often empty.
3. Read the page text (the `main` element) and **split it into trip cards on the label that ends
   each card** (on Brazilian storefronts typically the e-ticket label, "Bilhete eletrônico").
4. **Read the applied date back from the date input** (or the page header). Sites may show
   another date without warning (sold out, invalid date, past date). If it differs from the requested date, record
   `unknown`, not the fares shown.
5. Parse each card: departure, arrival, duration, operator ("Operado por ..."), class label, prices,
   scarcity ("Últimos N assentos" = last N seats).

A parameterized parser (adjust the labels to the site; returns text only, no URLs):

```js
// REQ_YEAR = the year of the requested date; CARD_END = label that closes each trip card
const REQ_YEAR = 'YYYY', CARD_END = 'Bilhete eletrônico';
const t = document.querySelector('main').innerText;
const applied = [...document.querySelectorAll('input')].map(i => i.value)
  .find(v => v.includes('/' + REQ_YEAR)) || 'date-not-found';
const found = (t.match(/(\d+) viagens? encontradas?/) || [])[1] || '?';
const rows = t.split(CARD_END).slice(1).map(b => {
  const s = b.replace(/\s+/g, ' ');
  const prices = [...s.matchAll(/R\$ ?([\d.,]+)/g)].map(m => m[1]);   // [crossed-out, current]
  return [
    (s.match(/Saída:? ?(\d\d:\d\d)/) || [])[1],
    (s.match(/Chegada:? ?(\d\d:\d\d)/) || [])[1],
    (s.match(/viagem:? ?(\S+)/) || [])[1],
    (s.match(/Operado por (.+?) R\$/) || [])[1] || '',
    (s.match(/Chegada:? ?\d\d:\d\d (.+?) Selecionar/) || [])[1] || '',
    prices[prices.length - 1] || '?',
    (s.match(/(Últim\S+ \d* ?assentos?)/) || [])[1] || ''
  ].join(' | ');
});
[applied, found + ' trips', ...rows].join('\n');
```

- Two prices on a card = crossed-out list price and current price: use the **last**.
- Add a time filter in the parser (e.g. keep departures after 18:00 for an overnight search) to
  keep outputs short.
- The labels ("Saída", "Chegada", "Selecionar") vary by storefront; inspect one card's text before
  trusting the regexes.

## 2. Collecting many dates

- **Parallel tabs:** one tab per date (or per direction), all navigated in one batch, one wait,
  then one parse per tab. Use `document.title` or the applied date to label which tab is which.
- **Sequential in one tab:** `navigate → wait 6 → parse` repeated for 4-6 dates inside a single
  batch also works and keeps the tab count low.
- A subagent can own the carrier-site work while the parent fetches Buser over HTTP. The subagent
  creates its own tabs, records their IDs, and closes only those; the parent does not close tabs
  until the subagent reports back.

## 3. Notes per carrier group (as of 2026-12, medium confidence)

| Group / site | Behavior | Notes |
|---|---|---|
| **Grupo JCA** (Cometa, 1001, Catarinense, Expresso do Sul, Rápido Ribeirão; wemobi; an opaque-fare "outlet" site) | Search goes to `/disponibilidade?origem_id=..&destino_id=..&range_data_ida=..` with **numeric IDs**; only promo cards are in the HTML. | Run the search from the UI once to get the IDs. JCA brands also sell on Buser and ClickBus. |
| **Águia Branca** | Storefront with `/onibus/{origin}/{destination}` route pages; homepage "from" prices have no amount. Cloudflare in front. | User's browser. |
| **Grupo Guanabara** (Expresso Guanabara, Real Expresso, Rápido Federal, UTIL, Sampaio) | `/onibus/{origin-uf-todos}/{destination-uf-todos}/?departure_date=YYYY-MM-DD` is a JS shell to plain HTTP. `/viacao/...` pages carry date-specific "from" teasers. | Teasers are a lower bound only (`confidence: low`). Machine-learning dynamic pricing since 2026-11. |
| **Eucatur** | Homepage is a JS shell. | User's browser, or a marketplace. |
| **FlixBus Brasil** | Own lines in the South/Southeast since 2025-12 and some Northeast routes since 2026-01; marketplace since 2021. Frequent R$ 9.99-49.99 launch promos. | See outside-brazil.md for the API situation. |

## 4. Things to read off every card

- **Boarding and arrival points**, not only the city: terminal name, own lounge, or a roadside stop.
- **"Operated by"**: the storefront may sell a trip run by another company.
- **Class label exactly as shown**, then normalize it (seat-classes.md).
- **Scarcity** ("last N seats"): report it; sleeper seats go first before holidays.
- Prices are listing prices: fees can be added at checkout, which the agent never opens.
