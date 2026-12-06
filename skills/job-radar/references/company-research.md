# Company research: the dossier

The radar ranks postings. The dossier answers two other questions for each company: whether an application there is
worth the effort, and how the candidate should show up. That covers what the company does, whether it hires where the
candidate lives, and whether it is growing or cutting. It also names the public people who decide or influence the
hire. Analysts write it, the build merges it into the radar's Companies tab, and every job row links to its company
(`#co-<key>`).

Brief for the analyst: `prompts/02-company-dossier.md`. Output: `data/companies/<batch>.json` = `{ "companies": [ … ] }`
(CONTRACT §6), plus an optional `coverage` block described below.

## When to research which company

- **Run it after the fit pass.** Research companies with at least one `ok` job first, then the profile's
  `companies.prefer`, then the rest of the top of the ranking. A company with only `no` jobs gets no dossier.
- **Go deeper on the first 10–12** (the companies of the best-scored jobs): every field, people and news. Below that, a
  light dossier is enough: `what`, `remote_policy`, `hiring_signal`, `stack`, `stack_presence`, `sources`.
- **Size batches at 12–20 companies per analyst.** Split batches by segment (domestic, global big tech, the profile's
  domain, devtools/AI) so each analyst reuses the same news sites.
- **Redo shallow dossiers.** A dossier with no news and no people is shallow. Count them after each round and send them
  to a second round instead of publishing them as if complete. In one real run, 76 of 132 dossiers came back shallow
  because the search quota ran out. A second round without a search engine (the order below) brought that down to 3.
- **Research again before an interview.** The radar dossier is days or weeks old by then. At prep time, add what the
  company sells and to whom, the latest funding or valuation, headcount and customers, the work model, and the process
  stages from the recruiter's email. Always include the link to the company and the posting the candidate applied to.

## Fields and why each one matters to the decision

Human-facing text (`what`, `why_fit`, `hiring_signal`, `remote_policy`, `salary_signals`, `red_flags`, people `why`) is
written in the candidate's language (`profile.meta.language`). Names, titles and news headlines stay in the original.

| Field | What goes in | Why it matters |
|---|---|---|
| `name` | The company name **exactly as the jobs files spell it** | The build joins dossiers to jobs by normalized name plus aliases. A different spelling leaves the jobs without a dossier. |
| `key` | The `company_slug` the jobs use for this company. If the jobs have none, use the lowercase name with spaces as hyphens. | Anchor for `#co-<key>`. The build normalizes it again. |
| `site`, `careers_url` | Home page and careers page | The candidate opens these first. The careers page is where the ATS is found. |
| `ats`, `ats_token` | ATS and board token found on the careers page (`greenhouse` / `x`) | Feeds `data/targets.yaml`, so the next collection reads every posting from the API. |
| `hq`, `size`, `origin` | HQ city and country, headcount with source and date, `BR` / `global` / country code | Global vs domestic is a scoring axis (`companies.global_bonus`). Size frames the scope of a Staff role. |
| `segment`, `what` | Segment, and 1–2 sentences on what it sells and the hard technical problem | Candidates forget who is who after 20 applications. This is the line they reread before a call. |
| `why_fit` | Why this company matters **to this profile**: which of the profile's `connections` it touches | Ties the company to the candidate. A famous name does not raise fit, so do not write prestige here. |
| `stack`, `stack_presence` | Languages and platforms with evidence, plus how much of the profile's core stack is there (`strong` / `some` / `weak` / `none` / `unknown`) | A posting can hide the main language. The company's blog, GitHub and other postings show it. |
| `ai` | What the company does with AI now, in product and in engineering. Applied vs models vs data. | The profile separates the AI that counts (`ai.accepted`) from what does not (`ai.rejected`). |
| `remote_policy` | Remote, hybrid N days, or onsite, plus where it hires (countries, EOR or contractor mentions), with date | Work model and eligibility are hard rules. A mention of hiring through an EOR (Deel, Remote.com, Oyster) is a positive eligibility signal. |
| `hiring_signal` | "Hiring / frozen / layoffs" **with a date**: open roles today from the ATS, a new hub, a freeze | Says whether applying now has a chance. Example: `"34 open roles on Greenhouse, 6 in engineering (2026-12-06)"`. |
| `news` | 2–4 recent items `{date, title, url}`: funding, acquisition, layoffs, leadership change, return to office, AI launch | Context for the cover text and the interview, and early warning of trouble. |
| `engineering_brand` | Engineering blog, open source, talks, meetups the company hosts, DevRel or speaker program | Signals engineering culture. Also shows where a candidate who writes or speaks adds value. |
| `people` | `{name, title, why, url}`: engineering leadership, DevRel, talent or employer branding, engineers who give public talks | Who decides or influences the hire, and who the candidate might meet at an event. Rules below. |
| `salary_signals` | Ranges the company publishes in its own postings (structured ATS fields), and salary-site reads with level, currency, period, source and date | Checks the profile's floor before the candidate invests time. Never write the candidate's own numbers here. |
| `red_flags` | Recent layoffs, hiring freeze, return-to-office mandate, allocation-consultancy model, gig or AI-training platform, client hidden behind a talent pool. Each item carries its date and source. | Shown in the radar before the candidate applies. |
| `confidence` | `high` / `medium` / `low`, defined below | Tells the candidate how much to trust the dossier. |
| `sources` | Every URL read for this dossier | Everything has to be checkable. |

Confidence levels:
- `high`: the company's own pages plus at least two independent recent sources, all read in this run.
- `medium`: the company's own pages and one other source, or sources older than 6 months.
- `low`: mostly one source, or the important pages were blocked. Say what is missing in `red_flags` or `hiring_signal`.

Prefer 4 confirmed facts to 12 guessed ones. Unknown is `null` or an empty list, never a plausible guess.

Fictitious example:

```json
{ "name": "ExemploCorp", "key": "exemplocorp", "site": "https://exemplocorp.example", "careers_url": "https://exemplocorp.example/careers",
  "ats": "greenhouse", "ats_token": "exemplocorp", "hq": "Lisbon, PT", "size": "~1,200 (company page, 2026-11)", "origin": "global",
  "segment": "payments infrastructure", "what": "Card-issuing API for fintechs; the hard part is real-time authorization at scale.",
  "why_fit": "Payments domain and a Kotlin/JVM backend: two of the profile's connections.",
  "stack": ["Kotlin", "Java", "Kafka", "AWS"], "stack_presence": "strong", "ai": "Applied: support agent and fraud-review copilots (blog, 2026-09).",
  "remote_policy": "Remote in LATAM through an EOR (careers FAQ, 2026-11)", "hiring_signal": "12 open roles, 5 in engineering (Greenhouse, 2026-12-06)",
  "news": [ {"date": "2026-10", "title": "ExemploCorp raises Series C", "url": "https://news.example/exemplocorp-series-c"} ],
  "engineering_brand": "Engineering blog with monthly posts; maintains an open-source Kafka connector",
  "people": [ {"name": "Ana Example", "title": "VP Engineering", "why": "Leads the platform org that owns the Staff roles", "url": "https://exemplocorp.example/about/leadership"} ],
  "salary_signals": "Staff Engineer LATAM: USD 8,000–10,000/month posted on Greenhouse (2026-12-06)", "red_flags": [],
  "confidence": "high", "sources": ["https://exemplocorp.example/careers", "https://boards-api.greenhouse.io/v1/boards/exemplocorp/jobs"] }
```

## Where to look, in order (no search engine first)

Go straight to pages with Scrapling. Search is the last resort because its quota is small and shared (see the budget
section). Use the Scrapling CLI (install and rules in `references/sources.md` §5):

```bash
SCR="${SCRAPLING_BIN:-scrapling}"
"$SCR" extract get   "<url>" <new-file>.md --ai-targeted              # always first: HTTP with a browser fingerprint, ~1 s
"$SCR" extract fetch "<url>" <new-file>.md --network-idle --ai-targeted   # only if get comes back empty or the page needs JS
"$SCR" extract get   "<url>" <new-file>.md --ai-targeted -s "main"    # -s "<css>" keeps one block and saves tokens
```

The output file must not exist yet. Use one new file per call, inside the analyst's scratch folder, and read it with
Read/grep instead of downloading the same URL twice.

| # | Source | What it gives | Access |
|---|---|---|---|
| 1 | Careers page and its ATS (Greenhouse, Lever, Ashby, SmartRecruiters, Workable, Recruitee, Teamtailor, Workday, InHire, Gupy…) | Open roles today, where it hires, work model, posted salary ranges, stack mentioned across postings | ATS JSON API (endpoints and how to find the token: `references/sources.md`) |
| 2 | Newsroom / press page | Funding, acquisitions, leadership changes, launches, with dates | `get` |
| 3 | Engineering blog (`<site>/blog`, `engineering.<site>`, the company's Medium) | Real stack, architecture, AI work, engineering culture | `get` |
| 4 | GitHub organization (`github.com/<org>`) | Languages of the public repos, open-source activity | `get`, or the GitHub REST API without a token, at a low rate |
| 5 | Leadership / about / team page | Leadership names and titles (public roles) | `get` |
| 6 | LinkedIn company page `linkedin.com/company/<slug>/` | Segment, size, HQ (meta and JSON-LD) | `get` without login, one page per company. Stop if it asks for login. |
| 7 | News sites' **internal search** pages (the site's own search, not a search engine) | Recent news with dates | `get` on the search URL |
| 8 | Layoff trackers (`layoffs.fyi`) | Layoffs with dates | `get`. The data sits in an embedded Airtable, so this is hard to read; a WebSearch "<company> layoffs <year>" costs budget. |
| 9 | Hacker News via Algolia: `https://hn.algolia.com/api/v1/search?query=<company>&tags=story` | Launches, incidents, discussions, "Who is hiring" posts | JSON API |
| 10 | Wikipedia (local language and en) | Base facts: founding, HQ, ownership | `get` |
| 11 | Event pages: sponsors and speakers of the conferences in the profile's area, public Sessionize pages, the company's meetup page | Engineers who speak in public, the company's presence at events | `get` |
| 12 | Review sites: Glassdoor (reviews, interviews, salaries) | Culture and interview process | **Blocked** (403 / "Security"), so it goes to the user's browser queue |
| 13 | Consumer-reputation sites for domestic companies (Reclame Aqui in Brazil, `reclameaqui.com.br/empresa/<slug>/`) | Product reputation | `get` |
| 14 | Salary sites: Levels.fyi, Glassdoor salaries, PayScale | Pay by level and company | Levels.fyi answers with "Human Verification" and Glassdoor with 403, so both go to the user's browser queue (WebSearch shows snippets but costs budget). PayScale opens with `get`. |
| 15 | Crunchbase | Funding and investors | **Blocked** (Cloudflare). Use newsroom and news items about funding rounds instead. |

News sites' internal search URLs. Pick the ones that cover the company's country and segment:
- Global tech and business: `https://techcrunch.com/?s=<q>`, `https://www.theregister.com/Search/?q=<q>`
- Payments and fintech: `https://www.finextra.com/search?q=<q>`, `https://www.pymnts.com/?s=<q>`
- Brazil (example of a country set): `https://braziljournal.com/?s=<q>`, `https://neofeed.com.br/?s=<q>`,
  `https://startups.com.br/?s=<q>`, `https://www.startse.com/?s=<q>`, `https://exame.com/busca/?q=<q>`,
  `https://valor.globo.com/busca/?q=<q>`, `https://www.infomoney.com.br/?s=<q>`, `https://tecnoblog.net/?s=<q>`
- For other countries, find the equivalent sites by opening a known outlet and its `?s=` / `/search?q=` page. Do not
  route queries through a search engine.

Salary signals, in order of trust:
1. Ranges in the company's own postings (Greenhouse `pay_input_ranges`, Ashby `compensation`, Lever `salaryRange`,
   SmartRecruiters `compensation`).
2. Levels.fyi, through the user's browser or a WebSearch snippet.
3. Glassdoor, through the user's browser.
4. PayScale (base pay) and aggregator estimates. These are the least reliable.
5. The ranges posted across this run's jobs, for the same level and region.

A US range posted for an "Americas" role is often adjusted down for LATAM. Say so whenever you quote one.

### Blocked pages go to the user's browser queue

Some pages answer with a challenge: Cloudflare "Just a moment…", Akamai, DataDome, "verify you are human", a login
wall, or less than ~1 KB of content. Each of these is a **block, not content**:
- Do not summarize a challenge page as if it were the page.
- Do not retry with stealth.
- Write `{company, url, why}` into `coverage.browser_queue` and move on.

The orchestrator shows the queue to the candidate, who can open those pages in their own logged-in browser. The
candidate decides whether the main session reads them there. Subagents never use the candidate's browser.

The server and the PC leave from different IPs. A site that refuses a datacenter IP may open from a residential one,
so retry from the PC before queueing.

Forbidden at every step:
- `extract stealthy-fetch` and `--solve-cloudflare`
- CAPTCHA solving, proxies, reader proxies (r.jina.ai and similar)
- another search engine (DuckDuckGo HTML, Bing, Google News RSS) used as a substitute when the WebSearch quota runs out

In a real run, a brief that told agents to work around the quota this way was refused by the tool, and the candidate
had to be told. Do not write such instructions into a brief.

Pace:
- 1–2 requests per second per site, one call at a time, no parallel browsers.
- On 429 or 403, stop on that site and record it.

## People rules

- **Public role only.** List engineering leadership (CTO, VP or Head of Engineering, country engineering lead), DevRel,
  talent acquisition or employer branding, and engineers who speak or write in public. Leave out anyone else.
- **A source is required** for every person: a URL read in this run that shows the name and the current title. The
  title must be confirmed for the current year. A page from two years ago is not confirmation.
- **No personal contact data.** No personal email, phone, home city or private social accounts. The `url` field holds
  the source page, which may be a public profile page.
- **No outreach.** The analyst never messages, follows, connects with or emails anyone. Whether to approach someone is
  the candidate's decision. Any message is drafted as text for the candidate to send.
- **Never guess a person from a role.** "The CTO is probably X" does not go in. List the companies that ended with
  no sourced person, so the candidate knows where to look themselves.

## Dates, and "check before citing"

- **Every fact carries a date.** News items get `YYYY-MM` or `YYYY-MM-DD`. `hiring_signal`, `remote_policy` and
  `salary_signals` end with the date they were read or published. Size gets "(source, date)".
- **Today's date comes from the brief, not from memory.** Current facts (open roles, person in a role, policy) come
  from a page read in this run, with its URL. Nothing comes from model memory.
- **Mark sensitive news `[check before citing]`.** This covers layoffs, CEO or CTO changes, acquisitions, lawsuits and
  return-to-office mandates. Add the tag at the end of the news `title` or the `red_flags` item when the analyst read
  only a secondary source, or when the source is older than 3 months. The radar shows the tag. A candidate who quotes
  a wrong layoff in an interview pays for it, not the analyst.
- **The orchestrator repeats the warning to the candidate:** news gathered by analysts was not re-checked, so open
  the source before citing it.

## Exact-name matching with the jobs

- **List the names first.** Before writing, the analyst reads the company names in the jobs files (or the batch the
  brief gives) and in existing `data/companies/*.json`. It uses **exactly** those spellings in `name`.
- **Enrich, do not duplicate.** When a dossier for the company already exists, start from it and add to it. Do not
  create a second object with a variant name ("ExemploCorp" vs "ExemploCorp Brasil" vs "Exemplo Corp Ltda").
- **Groups and subsidiaries keep the jobs' spelling.** When the jobs use the brand and the legal entity differs, keep
  the jobs' name and mention the entity in `what`.
- **Watch for homonyms.** Short or generic names (one common word, or a name shared by two companies) are ambiguous.
  Confirm by site domain and segment, and tell the orchestrator so it adds an alias or an ambiguity entry. Example: an
  ATS board token that turns out to belong to another company with the same name.

## WebSearch budget

- **The quota is shared.** WebSearch has a ceiling per session (200 at the time of writing). The main session and
  **every** subagent draw from the same pool. Ten agents spent it in about an hour.
- **At most 12 searches per analyst** in a dossier batch. Use them only for what the order above cannot reach: a
  funding round with no newsroom post, a layoff the tracker does not show, a salary snippet from a blocked site.
- **Plan the session.** Budget roughly (number of parallel analysts × 12), and keep at least 30 for the main session
  and later rounds. With 8 analysts, that is about 96 plus a reserve.
- **When the tool says the limit is reached, stop searching.** Do not switch to another engine. The ceiling can only
  be raised by the user (`CLAUDE_CODE_MAX_WEB_SEARCHES_PER_SESSION`). That is the user's decision, not the agent's.
- **Report the count.** Every analyst reports how many searches it used (`coverage.websearch_calls`).

## The `coverage` block (optional, next to `companies`)

```json
{ "companies": [ … ],
  "coverage": { "websearch_calls": 7,
                "not_covered": ["ExemploCorp: newsroom 404, no news found"],
                "browser_queue": [ {"company": "ExemploCorp", "url": "https://www.glassdoor.example/…", "why": "403 Security check"} ],
                "shallow": ["ExemploCorp"] } }
```

`shallow` lists the companies that ended with no news and no people. The orchestrator sends them to the next round.

## Before merging a dossier file

- **The JSON parses:** `python -c "import json;json.load(open(r'<file>',encoding='utf-8'))"`.
- **Every `name` matches a company in the jobs.** List the dossiers that match no job.
- **Every news item, person and red flag** has a URL and a date. No person has contact data.
- **No internal agent notes in human-facing text.** Remove notes like "another agent covers this" or "page not read".
  These once reached the published radar, and the candidate saw them. Put such notes in `coverage`, never in `what`,
  `why_fit` or `hiring_signal`.
- **Write ATS tokens back.** Copy the `ats` / `ats_token` pairs found into `data/targets.yaml` for the next collection.
