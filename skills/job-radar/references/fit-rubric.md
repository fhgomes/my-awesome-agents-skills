# Fit rubric — how an analyst reads a posting against the CV

This is the method every `job-analyst` follows when it reads a batch of postings
(`prompts/01-fit-batch.md`). The candidate-specific part (what the candidate has, does not
have, wants and refuses) lives in `<ws>/rubric.md`, generated from `profile.yaml` by
`build_radar.py rubric` (or written by the agent with the same sections, see §12). When the
two disagree, `rubric.md` wins, because it is the more specific of the two; say so in the
report.

## 1. Why every posting is read in full

In a real run the first radar was ranked by keywords: title regex, counts of the core
language, counts of AI words. It put on top postings that had nothing to do with the
candidate: no trace of the core stack, a "staff" title over a job centered on another
language, an AI posting that was really model training. The candidate asked, about one of
the top entries, what in it connected to them at all, and there was no answer. A second
entry was marked "page not read, another agent covers it" and still sat high in the list.

After that, every eligible posting was read against the CV by analysts with this rubric.
Of roughly 600 postings read, about 40% came out `weak` and 25% `no`. A keyword score
cannot see that a language is "nice to have", that "Java" is a legacy system the team is
retiring, or that "AI" means fine-tuning models.

So: **nothing is ranked on keywords alone.** The keyword score is only a provisional
order until the posting is read (see `scoring.md`), and the radar's default view shows
only postings with a read verdict of `strong` or `good`.

## 2. Inputs

| File | What it gives you |
|---|---|
| `<ws>/rubric.md` | The candidate block: has / does not have, connections that count, the candidate's own words, hard no's |
| `<ws>/cv/cv.md` | The CV, read in full before the first posting |
| `<ws>/cv/linkedin.md`, `<ws>/cv/stories.md` | Optional; more evidence, same rules |
| `<ws>/profile.yaml` | Structured version of the same (stack, skills with years, years_rules, ai, domains, languages, eligibility, connections, not_gaps) |
| `<ws>/data/batches/batch-NN.json` | The postings of your batch |
| `<ws>/data/jd/<id>.md` | Full posting text, when `jd_complete` is true |

Never read `<ws>/private/`. Nothing in it is needed to judge fit.

## 3. How to read

1. **Read the whole CV first**, then `rubric.md`. Keep two lists in front of you:
   - **Has**: what the CV shows, plus `profile.skills` (including items with
     `hidden_from_cv: true`: real skills the CV does not show; they count, and the gap is
     the CV's, which the radar reports as a CV adjustment).
   - **Does not have**: `profile.does_not_have`, `stack.not_primary`, languages at level
     `none`.
2. **Do not presume.** A skill that is in neither the CV nor the profile is not there.
   Never infer it from a job title, a company or a neighbouring skill ("did Kafka, so must
   know Pulsar"). Write it as a gap with "to confirm" if it is plausible, never as a
   connection. Never invent a skill, a year count or a domain.
3. **Compare at the candidate's level.** Judge against the target level in
   `profile.target.min_level`, not against an idealized senior or against the person who
   runs the skill. A requirement that fits a staff engineer is met only by staff-scope
   evidence.
4. **Requirement × evidence.** For each posting, split requirements into **must-have**
   (required, "you have", "must", minimum qualifications) and **nice-to-have**
   ("preferred", "bonus", "plus", "ideally"). For each must-have, find the evidence in the
   CV/profile and grade it: `strong` (explicit, recent, at the right scope), `medium`
   (present but smaller scope or older), `weak` (tangential), `absent`. A `strong` mark
   needs explicit evidence, not optimism. This matrix is your working notes; only its
   conclusions go to the output: the best evidence-backed matches go to `connects`, the
   `absent`/`weak` must-haves go to `gaps`.
5. **Connections that count** come from `profile.connections` (in `rubric.md`). Typical
   shapes: the core stack is the center of the work; a deep domain; the accepted kind of
   AI; public technical content on a mastered topic; the target scope (for example
   cross-team architecture). Count a connection only when the posting states it and the
   candidate has it.
6. `connects` and `gaps` contain **only what the posting says**, in short concrete words
   ("ledger service in Python", not "great fit for fintech"). `requirements` is one line
   with the must-haves as the posting writes them.
7. `not_gaps` from the profile (for example a degree requirement the candidate does not
   care about) never go to `gaps` and never lower a verdict.
8. A famous company does not raise the verdict. If prestige is the only thing pulling,
   say so in `why` and let `verdict` tell the truth.
9. **Thin "complete" postings.** A `jd` file marked complete that has no requirements
   (only a teaser, a title and a link) is not the posting. Follow the link to the
   original (the ATS JSON first, then the page) and read that; the brief says where to
   save the richer text. Judge only from the original.

## 4. Verdicts

| Verdict | Criteria |
|---|---|
| `strong` | Two or more connections that count, and **no must-have the candidate lacks** |
| `good` | One strong connection, and the gaps are workable: nice-to-have items, "or similar", a polyglot stack that accepts the core stack, a must-have at `medium` evidence |
| `weak` | The connection is tangential, or one must-have is missing (for example "5+ years of Go in production", "fluent Spanish" for a candidate without it), or a `years_rules` cap applies |
| `no` | No real connection, or the center of the work is outside the candidate's scope: a rejected AI kind, data engineering, a required main language in `stack.not_primary`, presales with quota, a gig, a non-engineering role or an `off_scope` family, a level two or more steps below target |
| `unread` | The posting could not be opened (§10). Never guess a verdict |

Be strict. **When in doubt between two verdicts, choose the lower one.** A high verdict
the candidate then rejects costs more trust than a low one they raise with an override.

### Caps, in order of precedence

Go down the list; every rule that matches sets a ceiling, and **the lowest ceiling wins**.
The table above is applied only below that ceiling.

1. **Not an engineering role** (account management, sales, recruiting, support,
   marketing, program management without engineering work) → `no`, with `stack: no`,
   `level: other`, gap "not an engineering role". Same for a family in
   `target.off_scope` (for example infrastructure/SRE-only roles when the profile puts
   them off scope).
2. **Main stack required and in `stack.not_primary`** (the posting requires it: "X
   expert", "5+ years of X", "our services are X" with no alternative) → `no`, at any
   company.
3. **Team language in `stack.not_primary` but not required** ("X or willingness to
   learn", "X or a comparable framework", "experience in X is a plus"): ceiling `weak`;
   `good` only if the profile sets `stack.accept_learnable_primary: true`. Put the reason
   in `gaps` ("team works in X; learnable, not required") and in `beyond_rubric`.
4. **Family with `requires_core_stack: true`** (in `target.role_families`) and `stack:
   no` → `no` (in a real run the candidate discarded every developer-relations posting
   about a stack they did not master).
5. **No core stack** (`stack: no`, cases 2–4 not matching): with `stack.no_core_rule:
   drop` → `no`; with `other_connection` → ceiling `good`, and only when another
   connection is concrete and central to the job; otherwise the table decides (`weak` or
   `no`).
6. **Years rules** (§6) → the rule's `cap` (`good` or `weak`).
7. **Required language at profile level `none`** (§8) → ceiling `weak`.

## 5. Stack: real match vs polyglot

- `central`: the core stack is the main language/runtime of the work. Signs: named in
  the title, listed first as required, "our services are written in X", most of the
  responsibilities are about X systems.
- `accepted`: the work accepts the core stack without centering on it: "Python, Go or
  Java", "any modern backend language", an `adjacent` stack with "or similar", or the
  core stack is one real part of a polyglot system. If the posting states no stack at
  all and the role is a stack-agnostic **engineering** role (forward-deployed, developer
  relations, architecture across teams), use `accepted` and add "stack not stated: to
  confirm" to `gaps`. This does not apply to non-engineering roles or to off-scope
  families (cap 1 in §4): those are `stack: no`.
- `no`: another language is the center; the core stack appears only as "nice to have",
  in a long "tools we use" list, or as a legacy system being retired. When that other
  language is in `stack.not_primary`, caps 2 and 3 of §4 decide the verdict (required →
  `no`; learnable, not required → at most `weak`).

Polyglot means the posting accepts the core stack **for the main work**, not that it lists
twelve languages somewhere on the page.

## 6. Years rules

`profile.years_rules` lists caps like `{skill, when_required, cap}`. When a must-have asks
for at least `when_required` years of `skill`, the verdict is at most `cap`. Apply the
strictest matching rule. Write the gap with the candidate's real number:
"3+ years building LLM applications (you have 1)". A years requirement in a nice-to-have
line is noted in `gaps` but does not cap. Years in `profile.skills` are the truth; do not
recount them from CV dates unless the profile has no entry.

## 7. AI kinds

Classify by the **center of the work**, not by how often "AI" appears.

| `ai` | The work is mostly |
|---|---|
| `applied` | Building with LLMs through APIs: agents, tool use, RAG, MCP, application evals, coding agents, bringing AI into engineering teams or to customers, developer productivity with AI |
| `ml_platform` | Internal ML/LLM platforms: model gateways, serving and inference infrastructure, feature stores, GPU scheduling, training pipelines as infrastructure |
| `models` | Training, fine-tuning, pre-training, RLHF, research, model evaluation as research |
| `data` | Data engineering or data science as the main work: pipelines, warehouses, Spark, analytics |
| `none` | AI is absent or decorative ("we use AI tools") |

Only kinds in `profile.ai.accepted` count as a connection. A kind in `profile.ai.rejected`
at the center of the work makes the verdict `no`. AI-training gigs ("evaluate model
outputs", "AI trainer" on gig platforms) are `no`.

## 8. Languages, eligibility, level, work model, salary

**Languages.** `languages_required` lists only languages the posting **requires** (ISO
639-1 codes: `es`, `de`, `fr`…). Not required: "nice to have", "a plus", "preferred",
"X **or** Portuguese" when the candidate has the alternative, a bilingual title for a
market the candidate already covers. A required language at profile level `none` is a
must-have gap (verdict at most `weak`); the build turns it into the `lang_block` hard
rule. A posting written in another language is not, by itself, a requirement; read what it
asks for.

**Eligibility** (`eligible`), against `profile.eligibility.hire_regions_ok` and
`needs_sponsorship`:
- `yes`: the posting hires where the candidate lives (country or region in the list,
  "worldwide", "anywhere").
- `likely`: the region is accepted only by implication (company hires in the region, the
  location says "Americas" and the description does not restrict).
- `no`: "US only", "must be authorized to work in X" without sponsorship when the
  candidate needs it, "remote within the EU", a city-bound requirement elsewhere.
- `unclear`: nothing said, or the region is accepted only by weak implication against
  it: the board says "Anywhere" but the posting says "HQ: Remote - US", pay ranges are
  given only for US zones, or only US cities are listed. Do not mark `yes` from board
  metadata.
- Explicit residency, a state or country list, "must be based in", or hiring hubs that
  exclude the candidate's country → `no`.
- **The posting text beats board metadata** (location tags, "Remote" badges, aggregator
  filters). When they disagree, say which one you followed in `gaps`.

Timezone overlap ("4h overlap with CET") is a fact to put in `gaps` when it is hard
against `profile.meta.home_tz`, not a reason to mark `no` by itself.

**Level** (`level`): `staff+` (staff, senior staff, principal, distinguished, member of
technical staff with staff scope), `senior`, `mid` (including junior/mid), `management`
(people management is the main job), `other` (titles without a ladder: developer
relations, forward-deployed, solutions roles). Report what the posting says. The level
hard rule (`level_low`, with `target.level_exceptions`) belongs to the build; only lower
the verdict for level when the posting is two or more steps below `min_level`.

**Work model** (`work_model`): what the posting says, `unknown` when silent. Do **not**
lower the verdict because a hybrid office is in another city: distance is a build rule
(`far`, see `scoring.md`). In a real run, analysts in different batches each invented that
demotion on their own; the result was inconsistent between batches. If you think it
matters, write it in `beyond_rubric`.

**Salary** (`salary`): only a range the posting states, with currency and period, raw
text in `text`; otherwise `null`. Never estimate.

## 9. Closed postings

`open: false` when the page says it no longer accepts applications, redirects to a
generic careers page, or returns 404 on the ATS API. The build removes those jobs.
`open: null` when you could not tell (unread).

## 10. Unread

When a posting cannot be opened (challenge or CAPTCHA, login wall, 404, empty page under
1 KB, a source the brief forbids), set `read: false`, `verdict: "unread"`, every judgment
field `null`, and `unread_reason` starting with one of `challenge`, `login`, `not_found`,
`empty`, `timeout`, `forbidden_source`, followed by a short note. **Never guess.** An
aggregator post may be traced to its original (at most 3 WebSearch calls per batch); if
the original opens, read that and say so in `why`.

## 11. `beyond_rubric`

When you apply a judgment stricter or looser than this rubric and `rubric.md` (a
distance you consider too far, a company signal you distrust, a requirement you read as
must-have although the posting is ambiguous), keep the verdict the rubric gives, and write
the judgment in `beyond_rubric` in one sentence. The orchestrator shows these to the
candidate, who decides whether they become profile rules. `null` when nothing.

## 12. What `rubric.md` contains (when the agent writes it by hand)

In this order, all from the profile and the CV, in the candidate's language:
1. One paragraph: why the reading matters (§1, short).
2. **The candidate**: path to the CV; level and years; core, adjacent and not-primary
   stack; domains with level; accepted AI kind; languages with level; hire regions;
   skills not on the CV (`hidden_from_cv`); `not_gaps`; `years_rules` written out.
3. **Does not have** (do not presume): `does_not_have`, not-primary stacks, languages at
   `none`.
4. **In the candidate's words**: short literal quotes of what they want and refuse, from
   the intake (never private data: no salary, address or employer secrets).
5. **Connections that count**: `profile.connections`, numbered.
6. Verdict table and caps (§4), how to read (§3), output schema (§13).
Do not put compensation floors, the home address or contact data in `rubric.md`; it is
shared with subagents.

## 13. Output schema (CONTRACT §5)

`data/fit/fit-NN.json` is a JSON list, one object per posting of the batch, same order:

```json
{ "id": "same as in the batch", "read": true, "open": true,
  "verdict": "strong|good|weak|no|unread",
  "stack": "central|accepted|no", "ai": "applied|ml_platform|models|data|none",
  "level": "staff+|senior|mid|management|other",
  "work_model": "remote|hybrid|onsite|unknown",
  "eligible": "yes|likely|no|unclear",
  "languages_required": ["es"],
  "salary": { "currency": "USD", "min": 0, "max": 0, "period": "month|year|hour", "text": "" },
  "connects": ["≤4 items, from the posting"], "gaps": ["≤5 items, from the posting"],
  "requirements": "one literal line",
  "why": "two sentences to the candidate, in profile.meta.language",
  "beyond_rubric": null,
  "recommendation": "apply_now|adjust_then_apply|skip|practice",
  "unread_reason": null }
```

Field notes:
- `salary`: `null` when the posting states none. `languages_required`: `[]` when none.
- `why`: two plain sentences addressed to the candidate ("you"), saying what the posting
  asks for and why it fits or not. No hype, no internal notes ("another agent covers
  this" must never reach the radar).
- `recommendation` (optional, added to the contract fields; `null` when unread):
  - `apply_now`: `strong`/`good`, every must-have covered with visible evidence.
  - `adjust_then_apply`: `strong`/`good`, but a must-have is covered only by a
    `hidden_from_cv` skill or weak wording in the CV; the application kit should adjust
    the CV first. Name the adjustment in `gaps` ("CI/CD depth not visible in the CV").
  - `skip`: `weak` or `no`.
  - `practice`: `weak` with no hard rule broken, where the process itself is useful
    rehearsal for the target roles. Use sparingly; never for `no`. For this purpose the
    analyst treats as broken hard rules: `eligible: no`, a required language at profile
    level `none`, and an explicit hybrid/onsite city outside `location.metro_area`
    (even though the build, not the analyst, applies `far`). Any of them → `skip`.

## 14. Worked examples (fictitious)

Example candidate (`language: en`): core stack Python, adjacent Go, not primary .NET and
Ruby; deep domain payments; applied AI with 1 year (`years_rules`: 2 years → cap `good`,
3+ → cap `weak`); `min_level: staff`; languages pt native, en C1, es none; hire regions
BR, LATAM, Americas, Global; connections: core stack central, payments, applied AI,
public technical content, staff scope.

**strong** — ExemploPay, "Staff Software Engineer, Ledger", Remote LATAM.
```json
{ "id": "gh-exemplopay-1001", "read": true, "open": true, "verdict": "strong",
  "stack": "central", "ai": "applied", "level": "staff+", "work_model": "remote",
  "eligible": "yes", "languages_required": [],
  "salary": { "currency": "USD", "min": 9000, "max": 11000, "period": "month", "text": "USD 9k–11k/month" },
  "connects": ["Python ledger and settlement services", "payments reconciliation", "cross-team architecture ownership", "LLM agents for support tooling (plus)"],
  "gaps": [],
  "requirements": "8+ years backend; Python in production; payments or ledger systems; staff-level design across teams",
  "why": "They want a staff engineer to own a Python ledger across teams, which is your core stack and your domain. Every must-have is in your CV; the agent work is a bonus.",
  "beyond_rubric": null, "recommendation": "apply_now", "unread_reason": null }
```

**good** — ExemploCloud, "Principal Engineer, Developer Platform", Remote Americas.
`stack: accepted` ("Go, Python or Java"), one strong connection (staff scope), gap
"Kubernetes operators (preferred)"; `why`: "The platform is polyglot and accepts Python,
and the scope is the cross-team design you have done. Their center is Go and Kubernetes
internals, which you have only as adjacent." `recommendation: apply_now`.

**weak** — ExemploAI, "Staff AI Engineer", Remote Global. `stack: central`,
`ai: applied`, but the must-have "3+ years building LLM applications in production" hits
the years rule → cap `weak`; gap "3+ years LLM applications in production (you have 1)";
`recommendation: practice` (no hard rule broken, same interview loop as the target
roles).

**no** — ExemploBank (a well-known brand), "Senior Staff Engineer, .NET Platform", Remote
Brazil. `stack: no` (main stack in `not_primary`), `verdict: no`; `why`: "The work is
centered on .NET services, which is not your stack. The brand is strong, but nothing in
the posting connects to what you do." `recommendation: skip`.

**unread** — "Staff Backend Engineer" from an aggregator board that answers with a
verification page.
```json
{ "id": "x-3f9a1c2b7d", "read": false, "open": null, "verdict": "unread",
  "stack": null, "ai": null, "level": null, "work_model": null, "eligible": null,
  "languages_required": [], "salary": null, "connects": [], "gaps": [],
  "requirements": null, "why": null, "beyond_rubric": null, "recommendation": null,
  "unread_reason": "challenge: verification page on the first request; 2 searches found no original posting" }
```
