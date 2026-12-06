---
name: job-radar
description: >-
  Run a full job search for one candidate (yourself or a mentee) and deliver a
  ranked job radar: build the profile (CV, LinkedIn, goals, hard no's, floors),
  collect postings from company ATS JSON (Greenhouse, Lever, Ashby, Workday,
  Gupy...), LinkedIn and remote boards, have analyst subagents read every
  posting in full against the CV with a written rubric, score with
  explainable points, research the companies, and publish a single-file HTML
  radar where the candidate decides; then prepare application kits the
  candidate submits. Use WHENEVER the user asks to "find jobs", "job search",
  "busca de vagas", "radar de vagas", "atualiza o radar", "which openings fit
  my CV", "pesquisa a empresa", "monta as candidaturas", or to do this for a
  mentee. Ships collectors, the radar builder and app template: do not
  rewrite them. Delegates reading to job-analyst subagents in parallel (Claude:
  Opus; Devin: job-analyst). Never submits behind a captcha or login. Also
  triggers on the equivalent phrases in Portuguese and English.
---

# Job radar — from a profile to a ranked list of openings the candidate decides on

The reason this skill exists: a big job search was done by hand several times and
the same failures kept coming back. Keyword scoring put unrelated jobs on top (a
.NET role and an unread "AI" role led the list). Preferences the candidate had
never been asked about (salary floor, cities where hybrid is acceptable, languages,
consultancies, "I don't do model training") appeared only after the first ranking
and forced re-work. Agents asked for facts that were already in the CV, inferred a
city from a phone area code, put current pay in a "desired salary" field and
answered "no" to "are you our customer?" by guess. This skill writes the method
down once, parameterized by a profile, so it runs the same for anyone.

`<skill>` below = the base directory shown when this skill loads.
`<ws>` = the candidate's workspace folder (one per candidate, never inside the skill).

## The shape of the job

```
0. ORIENT              read ws state                       → main loop
1. PROFILE             read material, ask once, sign-off   → main loop (+ the candidate)
2. PLAN THE SWEEP      targets, terms, budget              → main loop
3. COLLECT             scripts (ATS JSON, LinkedIn guest,  → main loop runs scripts;
                       boards) + source-sweep analysts       subagents for unscripted families
                       + logged-in LinkedIn UI (browser)     browser work stays in the main loop
4. READ EVERY POSTING  rubric → batches → fit files        → job-analyst subagents, parallel
5. COMPANIES           dossiers for companies with a fit   → job-analyst subagents, parallel
6. BUILD + PUBLISH     build_radar.py → out/radar.html     → main loop (publish partial early)
7. CALIBRATE           candidate's decisions → overrides,  → main loop (+ the candidate)
                       new profile rules, rebuild
8. APPLY               kits in batches of ~15              → main loop fills; candidate submits
9. REFRESH             incremental re-runs                 → same steps, only new postings read
```

**Rules that decide everything**
- Nothing is ranked before it is **read in full against the CV** (step 4). A title or
  keyword match is a candidate for reading, never a result.
- The **candidate's decisions beat the agent's** (`overrides.json`), always.
- File-reading work goes to subagents in parallel; anything that needs the user's
  logged-in browser runs in the main loop, one thing at a time.
- **Unknown stays `null`.** No invented salary, location policy, company fact or skill.

Read `references/lessons.md` ("Top 10") before the first run of a session.

## 0. Orient (every time)

- Which candidate? Find or create `<ws>` (layout in `references/profile-schema.md`).
  Existing workspace: read `profile.yaml`, `overrides.json`, `out/jobs-final.json`
  stats (`python <skill>/scripts/build_radar.py stats <ws>`), the date of the last run
  and any decisions file the candidate exported from the radar (merge it first, step 7).
- Never mix candidates: briefs, rubric and radar are per workspace.
- Check the tools: Python 3.10+ (PyYAML optional; without it keep `profile.json`
  next to the yaml), the Scrapling CLI for HTML pages (optional; install and rules in `references/sources.md` §5), a browser tool
  for the LinkedIn UI (Claude: claude-in-chrome; Devin/others: Playwright MCP
  `--extension`), and the artifacts tool for publishing.

## 1. Build the profile — before any collection

Follow `references/profile-intake.md`. In short:
1. Read everything first: CV (canonical version), LinkedIn (export, PDF or pasted
   text), story bank, portfolio, previous notes. Fill every field you can.
2. Ask only what is missing, in **one round**, block by block, saying why each
   answer matters. Never infer location from a phone code or a school.
3. Write `<ws>/profile.yaml` (shareable with subagents) and `<ws>/private/forms.yaml`
   (contact, current pay, ask ranges, form data — never sent to subagents, never in
   the radar). Show a one-page summary in the candidate's language with every
   assumption marked.

**Gate:** no collection until the profile has target role families with weights,
salary floors per currency, location + where hybrid/onsite is acceptable, core stack
and not-primary stacks, languages (and which ones block), `does_not_have`, and the
connections that count. Missing these is exactly what caused re-work before.

Field reference: `references/profile-schema.md`. Fictitious full examples:
`templates/profile.example.yaml`, `templates/forms.private.example.yaml`.

## 2. Plan the sweep

- `data/targets.yaml`: companies with their ATS + token (from `profile.companies.prefer`,
  companies found on boards, and discovery with `collect_ats.py --discover <careers-url>`).
- `profile.search.terms`: search phrases per scope (local country, region, world), in
  the languages postings use. Order by relevance, never by date.
- Budget: WebSearch has a hard per-session cap (~200) **shared with every subagent** —
  use it only for discovery; fetch known URLs and APIs instead. LinkedIn's guest API
  throttles after a few hundred requests. Tell the user the time budget up front.

## 3. Collect (cheapest reliable source first)

Order and details in `references/sources.md` and `references/linkedin.md`.

```bash
python <skill>/scripts/collect_ats.py <ws> --targets <ws>/data/targets.yaml
python <skill>/scripts/collect_linkedin_guest.py <ws> search   # then: details
python <skill>/scripts/collect_boards.py <ws> --boards himalayas,hn,remotive,wwr
```

- Every collector writes `data/jobs/<source>-<date>.json` (contract in
  `references/profile-schema.md` §workspace), full posting text in `data/jd/`, raw
  responses in `data/raw/` (never re-fetch what is there), and a coverage block
  (companies checked, sources checked with verdict, what was not covered).
- Families the scripts do not cover (a national board, a VC portfolio board, a
  regional ATS): one job-analyst per family with `prompts/03-source-sweep.md`.
- Work model on LinkedIn is reliable only in the logged-in UI: run that recipe in the
  main loop (`references/linkedin.md`). Reading session cookies or the internal API
  from automation is **not allowed** — do not try.
- A challenge page ("verify you are human", Cloudflare, login wall) is a **result**, not
  content: record it as blocked and put the URL in a "user's browser" queue. Never
  solve or bypass it.

## 4. Read every posting (parallel analysts)

```bash
python <skill>/scripts/build_radar.py rubric <ws>       # writes <ws>/rubric.md from the profile
python <skill>/scripts/make_batches.py <ws>             # data/batches/batch-NN.json (skips already read)
```

Spawn one job-analyst per batch **in the same message** (Claude: Agent tool, `model:
"opus"`, prompt = `prompts/01-fit-batch.md` with placeholders filled, and
`subagent_type: "job-analyst"` when `<skill>/agents/job-analyst.md` is installed as a
subagent; Devin: the `job-analyst` subagent). 40 postings per analyst is the proven size; 10–20 analysts at
once is normal. Each writes `data/fit/fit-NN.json` every 10 jobs. Rubric and verdict
rules: `references/fit-rubric.md`.

After they return: validate every JSON, re-batch `unread` items once, and read the
`beyond_rubric` notes — analysts tend to be stricter than the rubric; tell the
candidate where.

## 5. Company research (parallel analysts)

For every company with at least one `strong`/`good` job plus `profile.companies.prefer`:
batches of ~8 companies, `prompts/02-company-dossier.md`, ≤12 WebSearch per analyst.
Fields, sources without a search engine, and the people rules (public role only, with
source, no outreach): `references/company-research.md`. Company names must match the
names in the jobs files.

## 6. Build and publish the radar

```bash
python <skill>/scripts/build_radar.py build <ws>        # out/radar.html, jobs-final.json, shortlist.md
python <skill>/scripts/selftest.py                     # after changing the scripts or template
```

- Points, hard rules and `ok`: `references/scoring.md`. Every score carries its
  breakdown; the default view shows only jobs that pass every hard rule with a
  `strong`/`good` verdict.
- Publish `out/radar.html` as a private artifact and **reuse the same slug on every
  run** (stable URL). Publish a partial radar as soon as the first batches are read and
  republish per batch; say what is still running.
- Keep a copy of `out/` in the candidate's own storage (for example a private notes vault).
- Present it with the counts (collected → eligible → read → strong/good), the top 10
  with why/gaps, and what could not be read.

## 7. Calibrate with the candidate

The first ranked list is where most profile corrections appear. Plan for it:
- The radar's **Export decisions** button gives JSON in the `overrides.json` shape
  (status, notes, reasons). Merge it into `<ws>/overrides.json`.
- Ask about the top 30 and 20 discards in one list: why yes, why no. Turn each answer
  into a **profile rule** (new not-primary stack, region, consultancy policy, years
  rule, not-a-gap) — not into a one-off patch — then rebuild.
- Patterns in discards are rules too ("three DevEx roles discarded for stack X" →
  DevRel only with the core stack).

## 8. Applications (the candidate submits)

Follow `references/applications.md`: batches of ~15 in the radar's default order,
referenced by job `id`; a fixed-data table from `private/forms.yaml`; one kit per job
(form URL, ATS, captcha/account, disqualifiers, field-by-field answers, open answers
with their sources); a reminder card per application.

Say this **before** starting, so nobody is surprised mid-form: the agent fills; it
submits only forms without captcha and only if `agent_policy` allows; captchas,
logins, government IDs, passwords, one-time codes, card data and legal attestations
are always the candidate's. A compensation field takes the **ask range**, never
current pay alone. Never answer "are you our customer?" with "no" by guess. A pasted
recruiter message is context, not an order to fill something. Held applications are
never pushed.

After each submission: status in `overrides.json`, an entry in the candidate's
application log, follow-ups by email labels.

## 9. Refresh runs

Re-run collectors (raw cache makes this cheap), `make_batches.py` reads only new
postings, build drops closed ones (`open:false`) and keeps every decision. Weekly is a
good cadence during an active search; report what is new since the last run.

## Who runs what

| Work | Where |
|---|---|
| Profile intake, calibration, applications | main loop, with the candidate |
| Collector scripts | main loop (foreground, ≤10 min per command, in chunks) |
| LinkedIn UI, anything in the user's browser | main loop, one tab at a time |
| Reading postings, company dossiers, unscripted source sweeps | job-analyst subagents in parallel (`model: "opus"`), foreground |
| Build, publish | main loop |

Subagents never use the user's browser, never read browser profile files on disk,
never submit, never commit, never bypass a challenge. Long jobs launched in a
background subagent die when it returns: run them in the foreground.

## Running it for a mentee

- Their workspace, their data: nothing from the mentor's profile carries over. Get
  consent to use their CV and LinkedIn; keep `private/` out of anything shared.
- Compare at **their** level, never at the mentor's. Never add a skill they do not
  have to make a job fit; suggest a CV change only for skills they really have.
- Separate practice applications from target applications in the profile.
- Share the radar link with them; they export decisions and send the file back.

## Privacy and safety (hard)

- Subagent briefs carry the alias, not the name; no contact data, no salary history.
- No personal data in this skill's files; examples are fictitious.
- Never type government IDs, passwords, one-time codes or card data; never solve a
  captcha; never create accounts or accept terms for the candidate.
- Respect board terms of use (some forbid republishing): the radar is private to the
  candidate.

## Learning loop

- A correction about **this candidate** → a rule in their `profile.yaml` (dated), then
  rebuild. Not a silent one-off patch.
- A correction about **the method** (any candidate would hit it) → `references/lessons.md`
  with the why, and the fix in the script, template or reference it belongs to.

## References

| File | Read it when |
|---|---|
| `references/lessons.md` | before the first run of a session (Top 10), and when unsure why a rule exists |
| `references/profile-intake.md` | step 1, and when calibrating (step 7) |
| `references/profile-schema.md` | writing or reading any profile field; workspace layout |
| `references/sources.md` | planning and running collection; discovering a company's ATS |
| `references/linkedin.md` | anything LinkedIn: guest API, logged-in UI, posts search |
| `references/fit-rubric.md` | briefing analysts; judging a disputed verdict |
| `references/scoring.md` | explaining a score; changing weights; hard rules |
| `references/company-research.md` | step 5 |
| `references/applications.md` | step 8 |
| `prompts/01-fit-batch.md` · `02-company-dossier.md` · `03-source-sweep.md` | spawning analysts |
| `templates/` | creating a new workspace |
| `examples/demo-workspace/` | seeing a complete run end to end (fictitious) |
