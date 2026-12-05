# Google Flights in the user's logged-in browser (fallback)

Use this only when the programmatic sources (Kiwi, Skiplagged, fli, SerpApi) failed, returned
nothing for the market, or the user wants exactly what Google shows them. It uses the user's
existing browser session (Claude: claude-in-chrome; other agents: a Playwright MCP attached to the
user's browser). It reads; it never clicks purchase, booking or tracking controls.

## Rules

- Never sign in, never type credentials, never accept "all cookies" (choose essential-only or
  reject non-essential).
- Never click "Track prices", "Save", or anything that changes the Google account.
- Read from page text, not from pixels. Screenshots are for checking layout, not for prices.
- One tab per (direction x date). Create your own tabs, record their IDs, close only those, and
  only after any other browser worker in the same session has finished.

## 1. Open the searches

Natural-language URL, one per tab:

```
https://www.google.com/travel/flights?q=One%20way%20flights%20from%20<FROM>%20to%20<TO>%20on%20<YYYY-MM-DD>&hl=en&curr=<ISO>
https://www.google.com/travel/flights?q=Flights%20from%20<FROM>%20to%20<TO>%20on%20<YYYY-MM-DD>%20through%20<YYYY-MM-DD>&hl=en&curr=<ISO>
```

- `<FROM>` / `<TO>`: airport code, metro code (`LON`, `NYC`, `PAR`...) or city name.
- Add passengers by wording ("for 2 adults") or set them in the UI; then **read the passenger
  count back** from the page before quoting.
- Batch it: create N tabs, navigate all of them in one batch, wait about 5 s once, then read all
  of them. Six tabs per round worked well.

## 2. Read the results

Fast path: the page text. If it comes back empty, the single-page app has not rendered yet; wait
3-5 s more and retry once.

Structured path: a short script that collects the result list items. It is locale-agnostic because
it keeps whole lines and only filters for "has a time and a price":

```js
// Paste as one expression. Set CUR to the page currency symbol or code.
const CUR = /[$€£¥₹]|R\$|\b[A-Z]{3}\s?\d/;
[...document.querySelectorAll('li')]
  .map(l => l.innerText.split('\n').map(s => s.trim()).filter(Boolean))
  .filter(a => a.length < 40 && a.some(s => CUR.test(s)) && a.some(s => /\d{1,2}:\d\d/.test(s)))
  .map(a => a.join(' | ').slice(0, 220))
  .filter((v, i, s) => s.indexOf(v) === i)
  .slice(0, 15)
  .join('\n')
```

- `a.length < 40` drops container items that wrap a whole list of flights.
- Each output line contains departure and arrival times, airline, duration, stops ("Nonstop" /
  "1 stop" in English; localized otherwise), the airport pair (e.g. `AAA–BBB`) and the price.
- Two prices on one row usually mean original vs discounted: use the last one and note it.
- Results are split into "best" and "other" lists; read both before calling something cheapest.

## 3. Verify before quoting

- **Applied search**: read the date, trip type, passenger count and currency from the page header
  or the search form text. Quote nothing whose applied date differs from the requested date.
- **Price scope**: the page says which travellers and taxes the price covers. Record it in
  `price.scope`.
- **Bags**: basic fares often exclude a checked bag; the bag icon or the fare details say so. If
  not shown, write "bag: not shown".
- **Airports**: note the actual airport pair on each row; a city search mixes airports.
- **Direct vs stops**: report the cheapest of each, with total duration.

## 4. Timing and tool limits

| Item | Observed |
|---|---|
| Google Flights render after navigation | about 5 s |
| A single `wait` action | often capped at 10 s; chain two for slow pages |
| In-page waits between clicks | `await new Promise(r => setTimeout(r, ms))` inside the script |
| Script output containing full URLs with query strings | may be replaced by a "blocked" marker; return text, codes and times only |
| Script that clicks a link and keeps reading | fails with "detached"; split into "click" and "read in the next call" |
| Coordinates for clicks | valid only for the last screenshot; prefer element references from a find/read tool |

## 5. Tab hygiene with parallel workers

- A background worker sharing the same browser can join the parent's tab group. If the parent
  closes its last tabs, the group can disappear and the worker loses its tabs.
- So: never close tabs while a browser worker is running; tell each worker to create its own tabs,
  record their IDs and close only those; at the end list any tab you could not close so the user
  can close it.
- Give workers non-browser jobs (MCP or API sources) when the parent is busy in the browser.

## 6. When it still fails

- Consent or challenge page that does not clear with "essential only": stop, report `unknown`
  (blocked), and hand the user the link.
- Empty results with a rendered page: try the date +/- 1 day and the metro code; if still empty,
  report `unknown` with "no rows rendered", not "no flights".
- Ask the user to open the link and paste the top rows; record those as `via: "user-pasted"`.
