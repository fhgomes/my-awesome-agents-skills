# Job sources: catalog, verdicts, order of collection

Read this before collecting. It says where postings come from, which sources pay off, how to find a
company's ATS, and the rules that keep the collection polite and inside the terms of use.
Endpoint status was last verified live in **December 2026**; sites change, so the first run of a session
starts with a smoke test (one call per family, `--max-per-host 1`) and a dead endpoint becomes a
`not_covered` line, never a silent zero.

Verdicts: **worth** (do it every run) · **sometimes** (when the profile fits it: region, seniority, niche)
· **not worth** (tested, low yield) · **blocked** (bot wall or login: goes to the user's browser queue).

## 1. Rules that apply to every source

- **JSON first.** An ATS API or a page's embedded JSON (`__NEXT_DATA__`, JSON-LD) beats rendering HTML.
  One call to a board API replaces dozens of pages and brings the full posting text.
- **The full posting text is mandatory.** A source that only gives titles is for discovery; the job is
  scored only after its text is read (from the ATS, the posting page, or the guest posting API).
- **Pace:** 1–2 requests per second per host, one host at a time per script, browser User-Agent.
  Workday: ≥ 2 s between calls. On 429/999/503: wait 15–20 s × attempt, give up after 3–4 attempts and
  stop that host for the run. Two throttled answers in a row = the host is done for today.
- **Never re-fetch.** Scripts keep raw answers in `data/raw/<source>/<YYYYMMDD>/`; a re-run the same day
  parses from disk (`--offline` forces that). LinkedIn postings are fetched once, ever (`details.json`).
- **A block is data, not content.** A 403, "Just a moment…", "Access denied", "verify you are human", a
  login wall or a body under ~1 KB is recorded in coverage as `blocked` with the reason. It is never
  summarised as if it were the page.
- **Never bypass.** No CAPTCHA solving, no stealth browsers, no `--solve-cloudflare`, no proxies, no
  reading proxies (r.jina.ai and similar), no other search engines to stretch the WebSearch quota.
  Never load or reuse the user's cookies or session; a script may keep its own fresh cookie jar
  (Consider needs one for its CSRF token).
- **Login-only sources** go to a "needs the user's browser" queue: the user logs in and is present; the
  agent reads pages through the browser tools (Claude: claude-in-chrome; Devin and other agents:
  Playwright MCP in `--extension` mode). Subagents never use the user's browser.
- **Aggregator ≠ source of truth.** Anything found on an aggregator or VC board is confirmed on the
  company's own ATS before scoring or applying: aggregators get the country wrong, keep closed postings
  and hide the apply link.

## 2. Recommended order

1. **Target companies' ATS** (`collect_ats.py`): highest quality, full text, often salary and work model.
2. **LinkedIn guest API** (`collect_linkedin_guest.py`): the largest discovery source. Then the
   logged-in UI recipe for the work model (`references/linkedin.md`).
3. **Discovery boards** (`collect_boards.py`): Himalayas, VC boards (Consider, Getro), Get on Board for
   LATAM, Gupy portal for Brazil. New companies found here → discover their ATS (§4) → add to
   `data/targets.yaml` → back to step 1.
4. **HN Who is hiring** (monthly thread), We Work Remotely, Remotive: cheap, run them, expect little.
5. **User's browser queue**: LinkedIn logged-in UI, Indeed, Glassdoor, Wellfound/Otta, LATAM talent
   marketplaces, anything that answered with a bot wall.
6. **Gap round**: large companies with in-house career sites (table 3.3), one by one.

Analyst subagents sweeping a family (prompt `03-source-sweep.md`) write the same jobs file (contract §4).

## 3. Catalog

### 3.1 ATS with a public JSON API (collector: `collect_ats.py`)

| ATS | Endpoint | Work model / country | Salary | Verdict | Notes |
|---|---|---|---|---|---|
| Greenhouse | `GET boards-api.greenhouse.io/v1/boards/<token>/jobs` (list); `/jobs/<id>?pay_transparency=true` (text + pay) | from location text / offices only | `pay_input_ranges[{min_cents,max_cents,currency_type}]` in the detail | worth | Token ≠ company name sometimes; some companies have 2 boards (US/international). Empty board ≠ no hiring. Invalid token = 404. |
| Lever | `GET api.lever.co/v0/postings/<token>?mode=json` (EU: `api.eu.lever.co`, set `site: eu`) | `workplaceType` (remote/hybrid/onsite), `country` | `salaryRange{min,max,currency,interval}` | worth | Full text in the list (`descriptionPlain`, `lists[]`). Abandoned board returns `[]`. |
| Ashby | `GET api.ashbyhq.com/posting-api/job-board/<org>?includeCompensation=true` | `workplaceType`, `isRemote`, `address.postalAddress.addressCountry`, `secondaryLocations` | `compensation.summaryComponents[]` | worth | Can exceed 3 MB per company: keep on disk, filter by script. Org slug may differ from the name (`x.com`, `x-careers`). |
| SmartRecruiters | `GET api.smartrecruiters.com/v1/companies/<Id>/postings?limit=100&offset=N`; detail `/postings/<id>` | `location.remote` / `location.hybrid` | `compensation{min,max,currency,period}` in the detail | worth | Company id is case-sensitive. **Answers 200 with 0 postings for any id**: 0 = check the id. |
| Workable | `GET apply.workable.com/api/v1/widget/accounts/<sub>`; detail `GET apply.workable.com/api/v2/accounts/<sub>/jobs/<shortcode>` | `telecommuting`, `locations[]`; detail `workplace` | rarely | worth | The widget repeats a job once per location (the script merges). No text in the widget. |
| Recruitee | `GET <sub>.recruitee.com/api/offers/` | `remote`, `hybrid`, `on_site`, `country_code` | `salary{min,max,currency,period}` | worth | Full text in the list. |
| Teamtailor | RSS `https://<site>/jobs.rss` (site = `<x>.teamtailor.com` or a custom domain) | `remoteStatus`, `tt:locations` | no | sometimes | 100 items per page (`?offset=`). |
| Workday | `POST <tenant>.wd<N>.myworkdayjobs.com/wday/cxs/<tenant>/<site>/jobs` body `{"appliedFacets":{},"limit":20,"offset":0,"searchText":"…"}`; detail `GET …/<site><externalPath>` | detail `remoteType`, `jobRequisitionLocation.country.alpha2Code` | rarely | sometimes | `limit` max 20; **429 in under 1 s** → ≥ 2 s pacing; big tenants: search by title, never page the whole board. Token in targets = `<tenant>.wd<N>/<site>` from the public URL. |
| InHire | `GET api.inhire.app/job-posts/public/pages` with header `X-Tenant: <tenant>`; detail `…/pages/<jobId>` (same header) | `workplaceType` | sometimes (`salaryCurrency`…) | worth (BR) | Common in Brazilian fintechs and scale-ups. The public page needs the slug: `<tenant>.inhire.app/vagas/<id>/<slug>`. Some forms ask for a national ID: user step. |
| Gupy (company page) | `https://<sub>.gupy.io/` → `__NEXT_DATA__.props.pageProps.jobs[]`; posting `https://<sub>.gupy.io/jobs/<id>` → `pageProps.job` | `workplace.workplaceType` | rarely | worth (BR) | **No public API** (the old portal API answers 404). `__NEXT_DATA__` is fragile: smoke-test it. Applying needs a Gupy account (user). |

### 3.2 ATS recognised by `--discover` but without a collector

| ATS | How to read it | Verdict |
|---|---|---|
| Breezy | `https://<company>.breezy.hr/json` (unofficial; not every client enables it; no full text) | sometimes |
| BambooHR | `https://<x>.bamboohr.com/careers/list` and `/careers/<id>/detail` (JSON) | sometimes |
| Eightfold | `GET https://<host>/api/pcsx/search?domain=<domain>&query=<q>&location=<country>&start=0` + `position_details`; some tenants require a session → user's browser | sometimes |
| Oracle HCM | `https://<host>.oraclecloud.com/hcmRestApi/resources/latest/recruitingCEJobRequisitions?...` (filters unreliable) | sometimes |
| Cornerstone (CSOD) | needs a session token → user's browser | blocked |
| Sólides (BR SMEs) | no public JSON; an official MCP server for public job search exists (`mcp.solides.com.br/ats/candidate`) | not worth for senior roles |
| Nodi, Quickin, others | Scrapling `fetch` with XHR capture on the careers page reveals the JSON endpoint | sometimes |

Write these as jobs-file entries by hand or through a source-sweep analyst.

### 3.3 Large companies with in-house career sites (gap round)

Examples of public endpoints that worked: `www.amazon.jobs/en/search.json?base_query=<q>&loc_query=<country>`,
`explore.jobs.netflix.net/api/apply/v2/jobs?location=<country>`, IBM `www-api.ibm.com/search/api/v2`,
Microsoft (Eightfold) `apply.careers.microsoft.com/api/pcsx/search`, Atlassian
`www.atlassian.com/endpoint/careers/listings`. Some sites expose only HTML (Google careers results page)
or nothing usable without a browser (Meta). Treat each as a one-off: find the JSON the page calls, one
company at a time, and record what was not covered.

### 3.4 Boards and aggregators (collector: `collect_boards.py`)

| Board | Endpoint | Useful fields | Verdict | Notes / terms |
|---|---|---|---|---|
| Himalayas | `GET himalayas.app/jobs/api/search?q=<q>&country=<Country name>&page=N` (20/page) | `locationRestrictions`, `timezoneRestrictions`, `minSalary/maxSalary/currency`, `seniority`, full `description` | worth | The country filter is real. Applying may hit a bot wall: go to the company ATS. |
| Consider (VC portfolio boards) | `GET https://<board>/jobs` (CSRF token + board id in `serverInitialData`) then `POST https://<board>/api-boards/search-jobs` `{"meta":{"size":100},"board":{"id","isParent"},"query":{"locations":[…]}}`; `meta.sequence` pages | `locations`, `regions`, `remote`, `hybrid`, `salary`, ATS `url` | worth | Run with `--consider <host>`; needs its own cookie jar (the script's, never the user's). No text: confirm on the ATS. Examples of boards: `portfoliojobs.a16z.com`, `jobs.sequoiacap.com`, `jobs.lsvp.com`, `jobs.bvp.com`, `careers.qedinvestors.com`, `jobs.kaszek.com`. |
| Getro (VC portfolio boards) | `POST api.getro.com/api/v2/collections/<id>/search/jobs` `{"hitsPerPage":20,"page":N,"query":"…","filters":""}` with `Accept: application/json, text/html;q=0.9` (a loose `Accept` gets **406**) | `work_mode`, `locations`, `compensation_*_cents`, ATS `url`, `organization` | sometimes | `--getro <id>`. Example collection ids: 299, 8672, 222. Mirrors big techs; filter by location. |
| Get on Board (LATAM) | `GET getonbrd.com/api/v0/search/jobs?query=<q>&per_page=50&page=N&expand=["company"]` | `remote`, `remote_modality`, `remote_zone`, `countries`, `min/max_salary` (USD/month), `applications_count` | sometimes | Good for LATAM, thin for staff+. |
| Gupy portal (BR) | `https://portal.gupy.io/job-search/term=<q>` → `__NEXT_DATA__.props.pageProps.initialJobList.data[]` | `workplaceType`, `city`, `state`, `careerPageName`, `jobUrl` (base64 redirect → the script rewrites to `<sub>.gupy.io/jobs/<id>`) | sometimes | Where "Especialista"/senior roles of Brazilian companies are. Text is a snippet: read the posting. |
| HN Who is hiring | thread: `hn.algolia.com/api/v1/search_by_date?tags=story,author_whoishiring`; comments: `hn.algolia.com/api/v1/items/<id>` (whole tree, 1 call) | free text; first line `Company | Role | Location | REMOTE | $` | sometimes | Monthly. Use `--hn-require remote` (or a region regex) to cut noise. |
| We Work Remotely | RSS `weworkremotely.com/categories/<category>.rss` (back-end, full-stack, devops) | "Company: Role", region, full description | sometimes | Mostly US/EU-restricted; old postings linger. |
| Remotive | `GET remotive.com/api/remote-jobs?category=software-dev` | `candidate_required_location`, `salary` (text) | not worth | Delayed sample of ~15 jobs. **One call per run** (their API asks for few calls a day). Terms: link back, credit Remotive, do not republish on other boards. |
| RemoteOK | `GET remoteok.com/api` (first item is the legal notice) | `salary_min/max`, `tags`; location nearly always empty | not worth | Terms: link back and name "Remote OK". |
| Jobicy | legacy `jobicy.com/api/v2/remote-jobs?geo=latam&industry=engineering`; new unified `jobicy.com/api/jobs` | `jobGeo`, `jobLevel` | not worth | Terms: credit with link, apply on the original link. |
| Remote Rocketship | `__NEXT_DATA__` of `remoterocketship.com/country/<country>/jobs/<role-slug>` | country, salary range | worth (discovery) | Only the first page without login. Scrapling `get`. |
| Jobgether | `jobgether.com/search-offers?keyword=<q>&locations=<country>` + `/offer/<id>` | company + link to the ATS | sometimes (discovery) | ~70% duplicates; the `/remote-jobs/<country>/<x>` path ignores the keyword. Always open the ATS. |
| Wellfound | `__NEXT_DATA__` of `wellfound.com/location/<country>` | salary, equity | sometimes | Opened without login in late 2026 (was blocked before); applying needs an account. |
| Built In, remote.com jobs, Talent.com | HTML / JSON-LD (`applicantLocationRequirements`) | | sometimes | False positives on country; no ATS link (Talent.com). |
| Working Nomads, Arbeitnow, Arc.dev, YC jobs, DailyRemote, Jobspresso, NoDesk, GitHub job repos | | | not worth | Tiny samples, hidden companies, Europe-only or no country filter. |
| Indeed, Glassdoor, Remote.co, FlexJobs, Terminal, Howdy | | | blocked | Bot walls (Cloudflare/Akamai/DataDome/Vercel). User's browser only; on Indeed even scripted reading inside the user's browser re-triggers the check: open one posting at a time, or find the same job on the company ATS. |
| Otta / Welcome to the Jungle, Coodesh, Remotar, Tecla | | | blocked (login) | User's browser queue. |

### 3.5 LATAM talent platforms and EOR

Turing, Andela, Revelo, Toptal, Tecla, Howdy, Terminal, Strider, Near, Athyna, Crossover, X-Team, BairesDev,
Lemon.io: a **talent-pool** model (sign-up, anonymous client, login). Not a posting source; at most a
candidate's manual sign-up. Their own internal openings sit on a normal ATS. Pools without a named client
and AI-training gigs are discarded by the rubric (`gig_platforms`).
EOR companies (Deel, Oyster, Remote.com) matter as a **signal**: "hired through an EOR" in a posting means
it can hire outside the company's home country.

### 3.6 Brazilian sites (when `profile.location.country` is BR)

Gupy (company pages and portal) and InHire carry most senior roles of Brazilian companies. Vagas.com and
Programathor answer plain HTML (Programathor shows salary, mostly mid/senior agency roles). Catho is
dominated by talent pools. Indeed BR and Glassdoor BR are bot-walled (user's browser). Trampos, Nerdin,
BNE, InfoJobs, APInfo, Jooble: low value for senior roles.

## 4. Discovering a company's ATS

`collect_ats.py --discover <careers-url> [--name "Company"] [--write]` does steps 1–2; `--probe-slugs
"Company"` does step 2 alone.

1. **Read the careers page** (one GET; Scrapling `get` if urllib is refused) and look in the final URL and
   the HTML for: `boards.greenhouse.io/<token>`, `job-boards.greenhouse.io/<token>`,
   `boards.greenhouse.io/embed/job_board/js?for=<token>` (Greenhouse embedded in the company site, often
   with `gh_jid=`), `jobs.lever.co/<token>`, `jobs.ashbyhq.com/<org>`,
   `<tenant>.wd<N>.myworkdayjobs.com/<site>`, `jobs|careers.smartrecruiters.com/<Id>`,
   `apply.workable.com/<sub>`, `<sub>.recruitee.com`, `<x>.teamtailor.com`, `<sub>.gupy.io`,
   `<tenant>.inhire.app`, `<x>.breezy.hr`, `<x>.bamboohr.com`, `eightfold.ai`,
   `oraclecloud.com/hcmUI/CandidateExperience`, `csod.com`.
2. **Probe slugs** when nothing is in the page: name variants (`acme`, `acmeinc`, `acme-careers`, `acmehq`,
   the domain) on Greenhouse, Lever, Ashby, Workable, Recruitee, InHire, Gupy: one GET each, a 200 with a
   non-empty list confirms.
3. **SPA careers page:** Scrapling `fetch` with XHR capture (Scrapling docs, dynamic fetching) shows which API the page calls.
4. **Follow an aggregator's Apply link** (Jobgether `/offer/`, VC boards, Remote Rocketship): it usually
   points straight at the ATS.
5. **Record it** in `data/targets.yaml` (`name, ats, token, careers_url, note`). What was not found goes to
   coverage `not_covered` with the reason, so the next run does not repeat the search.

**Homonym trap.** A slug that answers is not proof it is the right company: different companies share
names across ATSs (two different "Neon"s on two ATSs; "Remote" is both a company and a word). Check the
board's company name (Greenhouse board `name`, Workable `name`, SmartRecruiters `company.name`), the
posting text and the company domain before adding the target. An empty or abandoned board does not mean
the company is not hiring: the company may have moved ATS.

## 5. HTML pages: Scrapling

When a source has no JSON API, use [Scrapling](https://github.com/D4Vinci/Scrapling), an open-source
scraping library with a CLI (optional: `pip install "scrapling[fetchers]"`, then `scrapling install` for the
browser used by `fetch`; set `SCRAPLING_BIN` if the binary is not on PATH; without it, fall back to the
agent's own web fetch tool and accept that JavaScript-only pages stay unread). Always pass `--ai-targeted`
(prompt-injection protection and smaller output):
`scrapling extract get "<url>" out.md --ai-targeted` first (browser TLS fingerprint, ~0.5 s); escalate to
`extract fetch --network-idle` only if `get` returns empty or JS-only content. **Never `stealthy-fetch`,
never `--solve-cloudflare`, never `--real-chrome`** in this skill: if `get` and `fetch` both hit a challenge,
stop, record the source as blocked and tell the user the URL and what the page said. One session per site,
1–2 requests per second, a new output file per call, block pages detected as blocks. A server or cloud
runner leaves from a datacenter IP and gets 403 where a home connection passes: try from the user's
machine before declaring a source blocked.

## 6. WebSearch budget

Claude Code allows about **200 WebSearch calls per session, shared with every subagent**; ten parallel
agents exhaust it mid-run. Use WebSearch only for discovery (which ATS a company uses, a careers URL, the
month's news), cap each subagent (≤ 12–15), and prefer known URLs and the sites' own search pages through
Scrapling. Do not route around the quota (reading proxies, other search engines): it is refused by the
tool and the agent stops. Raising the cap (`CLAUDE_CODE_MAX_WEB_SEARCHES_PER_SESSION`) is the user's call.

## 7. Salary sources (in order of trust)

1. **The posting itself**: structured ATS fields (Greenhouse `pay_input_ranges`, Ashby `compensation`,
   Lever `salaryRange`, SmartRecruiters `compensation`, Recruitee `salary`), board fields (Himalayas,
   Get on Board, Getro, Consider) and ranges written in the text (HN first lines, LinkedIn
   `compensation__salary`). Scripts fill `salary` only from these; unknown stays `null`.
2. **Levels.fyi** by level and company/location: bot-walled for scripts → user's browser or WebSearch.
3. **Glassdoor** salaries: user's browser.
4. Local salary surveys and estimate sites (lower trust, label them as estimates).
5. **Cross-reading the run**: the ranges posted in the run itself show the local-payroll band versus the
   contractor-in-USD band.

A US range posted on a job open to "the Americas" is often reduced for other countries: flag it, do not
assume it.

## 8. Terms-of-use cautions

- The radar is for the candidate's private use. Do not publish it, or its posting texts, outside the
  candidate's own space; keep each posting's link to its original source and credit the board.
- Remotive forbids republishing its jobs on other job boards; RemoteOK requires a link back and naming
  "Remote OK"; Jobicy asks for credit with a link and applications on the original link.
- LinkedIn: the guest endpoints are public pages; keep the pace low, no session, no internal API
  (`references/linkedin.md`).
- Do not create accounts, accept terms, or type passwords or national IDs on a board or ATS: those are the
  candidate's steps.

## 9. Collectors: quick reference

| Script | Reads | Writes | Key flags |
|---|---|---|---|
| `collect_ats.py` | `profile.yaml` (titles), `data/targets.yaml` | `data/jobs/<ats>-<date>.json` per ATS family | `--only`, `--ats`, `--max-details`, `--workday-query`, `--discover`, `--probe-slugs`, `--offline`, `--refresh`, `--budget-min` |
| `collect_linkedin_guest.py` | `profile.search` (terms, geo ids, pages) | `data/jobs/linkedin-<date>.json`; state in `data/raw/linkedin/` | `--phase search|details|all|build`, `--posted week`, `--scopes`, `--ids`, `--max-details`, `--budget-min` |
| `collect_boards.py` | `profile.search` (terms, boards), `profile.location.country` | `data/jobs/<board>-<date>.json` (`gupy-portal-<date>.json` for the portal) | `--boards`, `--getro`, `--consider`, `--hn-require`, `--offline`, `--budget-min` |

Common to all: `--ws <workspace>`, `--all-titles` (no title filter; coverage still counts), `--interval`,
`--max-per-host` (hard cap, for smoke tests). Titles are filtered with `target.role_families[].titles`
(every word of one title present, any order), `title_include_regex` and `title_exclude_regex`; coverage
keeps open/seen and matched counts so a filter that is too tight is visible.
