# Brazilian marketplaces and aggregators (verified 2026-12)

Plain-HTTP results below come from single probes in 2026-12. "403" means "not reachable by a
plain HTTP client", nothing more; it is not an invitation to try harder. Never use rotating
proxies, stealth headless browsers, CAPTCHA solvers or copied cookies.

| Site | Who | Plain HTTP result | Route for an agent | Deep link pattern (verify once from the site's search) | Confidence |
|---|---|---|---|---|---|
| **ClickBus** (clickbus.com.br) | Largest BR marketplace, 300+ carriers | Route page returns carriers and FAQ; trip list empty (client-side). `llms.txt` gives route URLs and asks agents to link users to the search page. | **Deep link**, or one lookup in the user's browser at human pace. No scraper, no monitoring. | `https://www.clickbus.com.br/onibus/{origin-slug}-todos/{destination-slug}-todos?departureDate=YYYY-MM-DD` | High |
| **Quero Passagem** (queropassagem.com.br) | 350 carriers; same group runs sites in MX and CR | Route page shows carriers and an "average price" only; guessed URLs 404. | User's browser or deep link. | `https://www.queropassagem.com.br/onibus/{city-terminal-uf}-para-{city-terminal-uf}` | Medium |
| **DeÔnibus** (deonibus.com) | Formerly "Brasil by Bus" (renamed 2014); owned by Travelier since 2024-05 | **403** | User's browser only. | — | Medium |
| **Buson** (buson.com.br) | Formerly Guichê Virtual (old domain 301s here); owned by Busbud since 2024-03; 300+ carriers | **403** | Busbud partner API if the user has it, else user's browser. | — | Medium |
| **CheckMyBus** (checkmybus.com and country domains) | Meta-search | Works, but USD and current-week dates only. | Use for **route discovery** (which operators, which terminals), not for fares. | — | Medium |
| **BuscaOnibus** | Meta-search | Route page 404 to plain HTTP. | Skip. | — | Low |
| **Omio** (omio.com.br) | Meta-search (mostly EU) | **403** | Skip for BR. | — | Medium |

## ClickBus specifics

- `robots.txt` gives AI user agents `Allow: /`, but **robots.txt is not a licence**: the Terms of
  Use (clause 2.5 as of 2026-12) forbid any automated software that extracts data from the site or
  its APIs without consent.
- Its AI channels (a voice-assistant integration via MCP, 2026-07, and a chatbot connected app,
  2026-10) are closed partnerships; purchase completes on the ClickBus site.
- No public developer API. B2B access is by contract.
- What an agent may do: build the deep link with the date, or, when the user asks for it and the
  browser is the user's, open that one page, read the visible list once, and stop. Record
  `via: browser`, `source: clickbus`.

## Busbud / Buson terms

Busbud's terms forbid circumventing robot exclusions and systematic collection to build databases.
Buson actively returns 403 to bots. Respect both.

## Discovery tip

To learn which carriers and terminals serve a route before picking sources: CheckMyBus (HTTP), the
ClickBus route page header (carrier list, even without trips), and the Buser route page. Then go to
the carriers' own sites for the dates.
