# Quote record

Every search in the travel suite returns a list of these (JSON, or a table with the same columns). `trip-planner` reads them; nothing else depends on the exact field order.

```json
{
  "kind": "lodging | bus | flight | award",
  "source": "airbnb | booking | expedia | trivago | google-hotels | <carrier or site>",
  "via": "mcp:<server> | api:<name> | http | browser | user-pasted",
  "title": "listing / carrier + class / flight numbers",
  "link": "canonical URL with no tracking or session parameters",
  "seen_at": "2026-01-31T14:05:00-03:00",
  "start": "YYYY-MM-DD or YYYY-MM-DDTHH:MM (check-in / departure)",
  "end": "YYYY-MM-DD or YYYY-MM-DDTHH:MM (check-out / arrival)",
  "origin": "city/terminal/airport (transport only)",
  "destination": "city/terminal/airport (transport only)",
  "pax": 2,
  "price": {"amount": 1234.56, "currency": "BRL", "scope": "total | per_person | per_night", "includes_fees": true},
  "award": {"program": "smiles", "miles": 34000, "taxes": 62.0, "currency": "BRL"},
  "availability": "ok | partial | unavailable | unknown",
  "class": "e.g. sleeper-bed / economy / entire place",
  "notes": "cancellation, bags, stop at a gas station instead of the terminal, min nights, etc.",
  "confidence": "high | medium | low"
}
```

## Rules every search follows
- Never book, pay, hold a fare, message a host, or save/alter the user's wishlists or account data. Hand off with a link.
- A blank page, a challenge page or an empty result is NOT "no availability": report `unknown` with the reason.
- Prices are snapshots: always carry `seen_at` and the source; say when a price was not seen at checkout (fees may be added).
- Low volume, human pace (one request every few seconds), no CAPTCHA/WAF bypass, no cookie export/import, never read browser profile files on disk.
- Respect ToS: prefer official MCP/API; scraping only at personal scale, for the user's own search.
- Work in parallel: independent searches (each date, each site) run in parallel tabs or subagents; each worker creates and closes only its own tabs; never close tabs while a browser subagent is running.
- Browser JS outputs that contain query strings may be blocked by the browser tool; return IDs, paths and text, not full URLs with query strings.
