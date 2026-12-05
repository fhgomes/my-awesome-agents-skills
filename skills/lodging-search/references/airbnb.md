# Airbnb

Airbnb has no official API or MCP for guests (as of 2026-12; its API program is invite-only for
host software). Routes, in order: community MCP -> `pyairbnb` over HTTP -> the user's logged-in
browser (read-only) -> links the user pastes. Wishlists, past stays and amounts paid exist only in
the browser route.

All of this is for the user's own, personal-scale search. Airbnb's terms prohibit bots and scrapers;
keep the volume human, respect robots.txt where the tool offers it, never bypass a challenge.

## 1. Community MCP: openbnb

- Package `@openbnb/mcp-server-airbnb` (MIT). Claude Code:
  `claude mcp add airbnb -- npx -y @openbnb/mcp-server-airbnb`
- Tools: `airbnb_search` (location, placeId, checkin, checkout, adults, children, infants, pets,
  minPrice, maxPrice, propertyType, cursor) and `airbnb_listing_details` (id, checkin, checkout,
  guests).
- Prices come back only when check-in and check-out are given. Whether the figure is all-in or
  pre-tax is not stated: record `includes_fees: false` unless the output says otherwise, set
  `confidence: "medium"`, and re-quote finalists on the room page.
- Robots.txt is respected by default; an `ignoreRobotsText` flag exists. Leave it off.
- Known issues (open as of 2026-08): non-US IPs can get a domain-handoff stub instead of results;
  no per-listing availability check; cancellation policy and house rules not exposed; some listing
  IDs rejected. A stub or empty result is `unknown`, never `unavailable`.

## 2. Library over HTTP: pyairbnb

- `pip install pyairbnb` (actively maintained; release 2026-12). Plain HTTP, no browser.
- Functions: `search_all` (bounding box + dates + currency), `search_all_from_url`, `get_details`,
  `get_price`, `get_calendar`, `get_reviews`, `get_api_key`, `fetch_stays_search_hash` (fetches the
  current internal search hash).
- Signatures change between releases: read the package README for the version you installed
  instead of guessing argument names.
- Price only with dates. Do **not** pass cookies (the library accepts them for logged-in prices;
  this skill never handles cookies).
- Space calls a few seconds apart. Throttling or empty pages after a burst mean "stop", not "retry
  faster".

## 3. Logged-in browser recipe

Use the user's existing signed-in browser session (for example claude-in-chrome, or Playwright MCP
in extension mode). Read pages; never click "Reserve", "Request to book", "Save" on a list, or
message a host.

Use the user's local domain consistently (`https://www.airbnb.<tld>`: `com`, `co.uk`, `com.br`,
...). Currency and labels follow it.

### 3.1 Wishlists: list IDs, then room IDs

1. `https://www.airbnb.<tld>/wishlists` -> read page text for list names and item counts.
2. List IDs (anchor text is empty; take the path):

   ```js
   [...new Set([...document.querySelectorAll('a[href*="/wishlists/"]')]
     .map(a => a.getAttribute('href').split('?')[0].split('/').pop()))].join(',')
   ```

3. Open `https://www.airbnb.<tld>/wishlists/<list-id>`, wait ~3 s, then collect room IDs. Return
   IDs only, never full hrefs (outputs with query strings can be blocked):

   ```js
   [...new Set([...document.querySelectorAll('a[href*="/rooms/"]')]
     .map(a => a.getAttribute('href').split('?')[0].split('/rooms/')[1]))].join(',')
   ```

4. Read the list's guest chip, because the card prices use it:

   ```js
   (document.querySelector('main')?.innerText.match(/\d+\s+(?:guests?|h[óo]spedes?)/i) || ['no guest chip'])[0]
   ```

Wishlist pages **ignore date parameters in the URL** (`?check_in=` / `?checkin=` both ignored) and
keep their own dates and guest count. Setting dates with the list's picker **saves them on the
user's list**: do not. Quote the room IDs on room pages (3.2).

If the user already has dates on a list, card text is a cheap first pass (hint only, `confidence:
low`): walk up from each room anchor until the card contains a total or an unavailable marker.

```js
window.cards = () => { const seen = new Set();
  const STOP = /Unavailable|Indispon|Total/;
  return [...document.querySelectorAll('a[href*="/rooms/"]')].map(a => {
    const id = a.getAttribute('href').split('?')[0].split('/rooms/')[1];
    if (seen.has(id)) return null; seen.add(id);
    let c = a; for (let i = 0; i < 12 && c.parentElement; i++) { if (STOP.test(c.innerText || '')) break; c = c.parentElement; }
    const t = c.innerText || '';
    if (/Unavailable|Indispon/.test(t)) return id + ': X';
    // currency-anchored, so ratings ("4.92") and review counts are not taken for prices; add your symbol if missing
    const prices = [...t.matchAll(/(?:R\$|US\$|CA\$|A\$|\$|€|£|¥|₹)\s?([\d.,]+)/g)].map(m => m[1])
      .filter((v, i, s) => s.indexOf(v) === i);
    return id + ': ' + prices.slice(-2).join('/');   // "original/discounted" when two
  }).filter(Boolean).join(' ; ') };
cards()
```

Define the function once, call `cards()` again after each change. Stopping on "Total" or the
unavailable marker matters: walking up a fixed number of levels stops too early and returns empty
prices.

### 3.2 Room page with dates: the quoting primitive

```
https://www.airbnb.<tld>/rooms/<room-id>?adults=N&check_in=YYYY-MM-DD&check_out=YYYY-MM-DD
```

These parameters are honored on room pages: the booking panel shows the total for exactly those
dates and that guest count. Only `adults`, `check_in` and `check_out` were verified; check that the
panel echoes children/infants/pets if you add them.

Read the total by anchoring on the panel's own words, so the search does not drift into the
"more places nearby" carousel:

```js
(() => { const t = document.body.innerText;
  const re = /Total before taxes|Total:|Those dates are not available|These dates are not available|dates aren.t available|Essas datas não/i;
  const i = t.search(re);
  return document.title.slice(0, 30) + ' => ' + (i < 0 ? 'NO-TOTAL' : t.slice(i, i + 80).replace(/\n/g, ' ')); })()
```

Reading the output:

- `Total: <cur> 640` -> one total. `Total: Show price breakdown <cur> 1,480 <cur> 1,290` -> original
  then discounted: use the **last** amount, note the first.
- `Total before taxes` -> taxes not included: `includes_fees: false`, say so.
- The "not available" message -> `unavailable` for that window (blocked night, check-in/checkout
  rule or minimum nights). Probe neighbouring windows before concluding which.
- `NO-TOTAL` -> page not rendered, login wall or layout change: `unknown`; wait and retry once.

Amount parsing: the locale decides separators. `1.480` on a Portuguese page is one thousand four
hundred eighty; `512,50` is five hundred twelve and a half. Rule: a final `,dd` or
`.dd` with exactly two digits is the decimal part; other `.`/`,` are thousands separators.

**Parallel pattern** (about 6 windows or listings per round trip): create N tabs in one call; one
batch with N navigates, one wait of ~4 s, N reads of the snippet above. `document.title` in each
output tells you which listing it was.

### 3.3 Month availability map from day buttons

Day cells have no `data-testid` and are not table cells. Each day is a `button` whose `aria-label`
carries the date and status, for example (labels may mix languages):

- `3, Wednesday, March 2027. Não é possível selecionar datas ...` (cannot be selected)
- `6, Saturday, March 2027. Indisponível` (unavailable)
- `Friday, 5 de March de 2027. Hoje. Indisponível` (today, unavailable)

Confirm the label format once with a `find` for "calendar day buttons", then build a one-line map
(x = blocked, o = checkout only, S = selected check-in/out, . = free):

```js
(() => {
  const MONTH = /March.*2027|março.*2027/i;            // set the month and year you need
  const BLOCKED = /unavailable|not available|can.?t be selected|cannot be selected|indispon|não é poss/i;
  const CHECKOUT_ONLY = /check-?out only|only available for check-?out|somente (para )?check-?out|apenas (para )?check-?out/i;
  const SELECTED = /\bselected\b|selecionad/i;          // test BLOCKED first: "can't be selected" contains "selected"
  const seen = new Set();
  return [...document.querySelectorAll('button[aria-label]')]
    .map(b => b.getAttribute('aria-label'))
    .filter(l => MONTH.test(l) && /\d/.test(l))
    .map(l => { const d = l.match(/\d{1,2}/)[0];
      if (seen.has(d)) return null; seen.add(d);
      return d + (BLOCKED.test(l) ? 'x' : CHECKOUT_ONLY.test(l) ? 'o' : SELECTED.test(l) ? 'S' : '.'); })
    .filter(Boolean).join(' ');
})()
```

Example output: `... 9x 10S 11. 12. 13S ... 20. 21x 22x 23x 24x 25. ...` -> nights 21 to 24 blocked.

Only the rendered months (usually two) are in the DOM. For another month, use the calendar's
next-month button (found by its aria-label) or open the room URL with dates in that month, then run
the map again with the new `MONTH` pattern.

A free-looking day can still refuse check-in or checkout. The map explains blocks; the room-page
total (3.2) is the proof.

### 3.4 Past stays and the amount paid (user's own account, read-only)

Use only when the user asks ("the places we stayed", "what did we pay last time").

1. `https://www.airbnb.<tld>/trips`, wait ~3 s (page text right after navigate is empty). Older
   trips sit behind a "show more" button: find it by text and click it.
2. List trips with their IDs:

   ```js
   [...document.querySelectorAll('main a')].filter(a => /\d{4}/.test(a.innerText))
     .map(a => a.innerText.split('\n').find(l => /\d{4}/.test(l)) + ' = ' + a.pathname.split('/').pop()).join('\n')
   ```

3. Trip page `https://www.airbnb.<tld>/trips/v1/<trip-id>`. The reservation detail is behind a link
   with text like "Your stay" ("Sua estadia" in Portuguese) and lives under `.../ro/...`. Clicking
   it navigates, so do it in one call and read in the next, or use this guarded snippet twice:

   ```js
   (() => {
     if (!location.pathname.includes('/ro/')) {
       const a = [...document.querySelectorAll('a')].find(x => /^(your stay|sua estadia)$/i.test(x.innerText.trim()));
       if (a) { a.click(); return 'clicked - run again'; } return 'no reservation link';
     }
     const t = document.querySelector('main').innerText;
     const g = r => (t.match(r) || [])[1] || '';
     const p = t.search(/\bpaid\b|\bpago\b/i);
     const room = (document.querySelector('main a[href*="/rooms/"]')?.getAttribute('href') || '').split('?')[0];
     return [g(/(?:Your place|Seu lugar)\n(.*)/i), g(/Check-?in\n(.*)/i), g(/Check-?out\n(.*)/i),
             g(/(\d+)\s+(?:guests?|h[óo]spedes?)/i), p < 0 ? 'no paid amount' : t.slice(p, p + 24).replace(/\n/g, ' '),
             room].join(' | ');
   })()
   ```

   The amount paid follows the word "paid"/"pago"; a "total cost" label did not match in practice.
   The `/rooms/<room-id>` link joins the past stay to a current quote (3.2).
4. Report name, dates, guests and amount paid. Never print reservation codes, host names or
   messages. Do not open receipts or change anything on the reservation.

Watch for look-alike names: a listing with a similar title in the favorites is not necessarily the
one stayed in. Join on the room ID, not the title.

## 4. Workflow that converges

1. Candidate set: room IDs from the wishlists the user names, plus room IDs from past stays when
   they ask for "the places we stayed".
2. Every (listing x window) on room pages, in parallel tabs, with `adults=N`: total or not
   available.
3. Month maps for the listings the user cares about, to explain blocks and plan split stays.
4. Re-quote finalists right before presenting a decision.
5. Close your own tabs in one final batch.

## 5. User-pasted links

When nothing else works, ask for room links. Strip everything after `?`, keep `/rooms/<room-id>`,
and quote them with the user's dates (3.2), or ask the user to read the panel total for the dates
and paste it; record `via: "user-pasted"`.
