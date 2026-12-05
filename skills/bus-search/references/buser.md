# Buser recipes (verified 2026-12)

Buser (buser.com.br) sells two things on the same page: **charter trips** ("fretamento
colaborativo", run by partner charter companies) and a **marketplace of regular-line carriers**.
It is the only Brazilian seller that publishes content for agents, so it is the first stop for any
Brazilian route.

## Access policy

- `robots.txt` allows AI agents on public pages and **disallows `/api/`, `/reserva`, `/perfil`**.
  Never call those paths, even if a browser's network log shows JSON there.
- Content signal: `search=yes, ai-input=yes, ai-train=no`. Real-time lookups for a user are fine;
  do not collect data for training or bulk datasets.
- Cloudflare is in front, but the public pages below were served to a plain HTTP client.
- `https://www.buser.com.br/llms.txt` lists the agent-oriented resources; read it first in a new
  session, formats may have changed.

## 1. Agent Markdown: `/ai/onibus/{origin}/{destination}.md`

```
https://www.buser.com.br/ai/onibus/{origin-slug}/{destination-slug}.md
```

- Slug = city name, lowercase, no accents, words joined by `-`, then `-{uf}`:
  `belo-horizonte-mg`, `curitiba-pr`, `florianopolis-sc`.
- Returns Markdown with real trips: date, departure time, operator, class, price, seats left,
  boarding point and a trip link (`/reserva/grupos/{code}`: keep it as the hand-off link; never
  fetch it).
- **Only the next ~2-3 days.** No date parameter. For later dates use the route page.
- Confidence: high for the trips listed; the date is in the content, so attribution is safe.

## 2. Route page with a date: `/onibus/{origin}/{destination}?ida=YYYY-MM-DD`

```
https://www.buser.com.br/onibus/{origin-slug}/{destination-slug}?ida=YYYY-MM-DD
```

- Server-rendered: a plain HTTP fetch returns the table (operator, departure, boarding point,
  arrival, duration, class, price, installments, seats left).
- Reverse the slugs for the return direction; run both directions and every date in parallel.
- **Always make the fetch state which date the list refers to.** Without `?ida=` (or with a date
  the page cannot serve) it shows the next few days instead, and those rows must not be attributed
  to the requested date.
- When summarizing with an LLM-backed fetch tool, ask for one row per trip with: date, operator,
  departure, arrival, duration, boarding point, arrival point, class label, current price, seats
  left, and whether the trip is charter or a regular line.

## 3. What to record

- **Charter vs regular line.** Label each trip. Charter trips have their own refund terms and can
  be affected by regulatory action; the regular-line marketplace trips follow ANTT rules.
- **Boarding and arrival points.** Buser trips often board at a private lounge or a street point,
  and some partner operators arrive at a roadside stop or gas station instead of the city terminal.
  Put both points in `origin`/`destination` and repeat anything unusual in `notes`.
- **Operator.** The seller is Buser; the operator is the company on the row. Record the operator
  in `title`.
- Buser covers only part of the supply: some large carrier groups do not sell there. Absence on
  Buser is not absence on the route; check the carriers' own sites.
- Buser also lists flights next to buses on some routes; useful as a comparator, not as a bus quote.

## 4. Quote record mapping

| Record field | From |
|---|---|
| `source` | `buser` |
| `via` | `http` |
| `title` | operator + class label |
| `link` | the route page path with `?ida=` (no tracking params) or the trip link from the Markdown |
| `start` / `end` | date + departure / arrival (arrival date may be the next day) |
| `class` | normalized class + label (see seat-classes.md) |
| `notes` | `charter (fretamento)` or `regular line`, boarding/arrival oddities, seats left |
