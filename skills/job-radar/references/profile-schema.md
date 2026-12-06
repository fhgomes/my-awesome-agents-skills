# Profile schema: every field of `profile.yaml` and `private/forms.yaml`

How to build the profile: `profile-intake.md`. Complete fictitious examples:
`templates/profile.example.yaml`, `templates/forms.private.example.yaml`. The workspace layout and the
data files every step reads and writes are at the end of this file ("Workspace and data files").

Conventions:

- **Kind**: `hard` = a hard rule (sets a flag or a verdict that removes the job from `ok`; the job stays
  visible in the radar with the flag), `weight` = points in the score, `rubric` = text the analysts use when
  reading postings, `info` = context for the agent, the summary or company research, `form` = used only when
  filling applications. How flags and points combine: `scoring.md`.
- **Used by**: `collect` (collectors and source sweeps: titles, terms, geos), `rubric` (`rubric.md` and the
  analyst brief, `fit-rubric.md`), `score` (`build_radar.py`, `scoring.md`), `applications`
  (`applications.md`), `research` (company dossiers), `summary` (profile summary, radar profile_summary).
- **Required** top-level keys: `meta`, `target`, `location`, `stack`. Everything else is optional; a
  missing key takes the default below. Unknown = empty list or `null`, never invented.
- Money is **monthly** unless a `period` key says otherwise (`month | year | hour`). Currencies are ISO
  codes. Lists of matching strings are case-insensitive; `metro_area` entries are lowercase substrings.
- Enum values are English. Free text (notes, reasons, connections) may be in the candidate's language.
- Keys marked **(added)** are documented extensions beyond the minimum contract shape; scripts may ignore
  them, the agent and analysts use them.

## Privacy split

| File | May contain | Never contains |
|---|---|---|
| `profile.yaml` | alias, targets, floors, location (city level), stack, skills, domains, languages, companies, policy | legal name, email, phone, address, birth date, government IDs, current pay, ask ranges, diversity data, previous employers' exact dates, names of contacts |
| `private/forms.yaml` | everything a form may ask, filled only from the candidate's own statements and documents | government IDs, passwords, one-time codes, card data (the candidate types them), diversity values |

Analyst subagents receive `profile.yaml` (or the generated `rubric.md`) only. The radar's
`profile_summary` is built from `profile.yaml` without pay floors' amounts unless the candidate wants them
shown.

---

## `profile.yaml`

### Top level

| Field | Type | Kind | Default | Used by | Example |
|---|---|---|---|---|---|
| `schema_version` | int | info | `1` | score | `1` |

### `meta` (required)

| Field | Type | Kind | Default | Used by | Example |
|---|---|---|---|---|---|
| `meta.alias` | string | info | required | all (file names, briefs, radar) | `"candidate-a"` (never the real name) |
| `meta.language` | `pt-BR \| en` | info | `en` | summary, rubric (`why` language), radar UI | `pt-BR` |
| `meta.as_of` | date | info | required | summary, revision triggers | `2026-12-01` |
| `meta.home_tz` | IANA tz | info | required | collect (posted dates), applications | `America/Sao_Paulo` |
| `meta.mode` (added) | `self \| mentee` | info | `self` | intake, summary | `mentee` |
| `meta.signed_off` (added) | date \| null | info | `null` | gate before collection | `2026-12-02` |

### `target` (required)

| Field | Type | Kind | Default | Used by | Example |
|---|---|---|---|---|---|
| `target.role_families[]` | list of objects | weight | required (at least one) | collect, score, rubric | see below |
| `…[].id` | string (free) | info | required | score (`role` field of a job), overrides | `staff` |
| `…[].weight` | int 0–30 | weight | required | score: points for jobs of this family | `28` |
| `…[].titles` | list of strings | collect + score | required | collect (query titles), score (family match, include regex derivation) | `["Staff Software Engineer"]` |
| `…[].search_terms` | list of strings | collect | `titles` | collect (LinkedIn and board queries) | `["Staff Engineer Python"]` |
| `…[].requires_core_stack` | bool | hard | `false` | rubric, score: family counts only if the job's stack is `central` | `true` for DevRel |
| `…[].purpose` (added) | `target \| practice` | info | `target` | applications (practice = light kit), summary | `practice` |
| `target.title_include_regex` | list of regex | collect | derived from all `titles` | collect (title pre-filter) | `['staff\|principal']` |
| `target.title_exclude_regex` | list of regex | hard | `[]` | collect, score (title cut before reading) | `['front.?end\|mobile\|\bqa\b']` (single-quoted YAML) |
| `target.min_level` | `staff+ \| staff \| senior \| mid` | hard | none (no level cut) | rubric (`level`), score (flag `level_low`) | `staff` |
| `target.level_exceptions` | list of family ids | hard (exception) | `[]` | score: these families pass even when the posting says "senior" | `[devrel, tech_lead]` |
| `target.off_scope` | list of slugs | hard | `[]` | rubric, score. Common slugs: `frontend_only, mobile, qa, sre_only, data_engineering, data_science, ml_research, presales_quota, ai_training_gig, people_management` | `[data_engineering, presales_quota]` |
| `target.proposed_titles[]` (added) | `{family, title, status: proposed\|approved\|rejected}` | info | `[]` | intake (approved ones are copied into `titles`) | `{family: fde, title: "AI Deployment Engineer", status: approved}` |
| `target.reference_jobs[]` (added) | `{url, note}` | info | `[]` | collect (seeds: sister roles at peer companies; kept even if ineligible, with a note) | `{url: "https://jobs.example.com/x/1", note: "US only"}` |
| `target.differentiator` (added) | `{what, importance: requirement\|bonus}` | rubric + info | `null` | rubric (connection), research (`why_fit`, does the company value it), applications | `{what: "conference talks", importance: bonus}` |

### `compensation`

| Field | Type | Kind | Default | Used by | Example |
|---|---|---|---|---|---|
| `compensation.floors[]` | `{currency, amount, period?}` | hard | `[]` (no pay cut) | score: posted range whose **top** is below the floor in that currency (or converted) -> flag `below`; no posted range -> no flag | `{currency: BRL, amount: 30000}` |
| `compensation.fx_to_usd` | map currency -> float | info | scoring.md defaults | score: convert ranges in other currencies to compare with the floors | `{BRL: 0.18, EUR: 1.08}` |
| `compensation.regimes_accepted` | list `clt \| pj \| contractor \| eor \| …` | hard | all | rubric (a posting that only offers a refused regime), applications | `[clt, pj, contractor]` |

Ask ranges and the current package are **not** here: `private/forms.yaml` (`ask`, `current_package`).

### `location` (required)

| Field | Type | Kind | Default | Used by | Example |
|---|---|---|---|---|---|
| `location.city` | string | hard (with work model) | required | score (`far`), collect (local searches), summary | `"Belo Horizonte"` |
| `location.region` | string | info | `null` | collect, applications | `MG` |
| `location.country` | ISO-2 | hard (eligibility) | required | collect (geo), rubric (`eligible`), score | `BR` |
| `location.metro_area` | list of lowercase substrings | hard | `[city]` lowercased | score: hybrid/onsite location must contain one of them | `["belo horizonte","contagem"]` |

Never inferred from phone area codes, schools or old profiles (see `profile-intake.md`).

### `work_model`

| Field | Type | Kind | Default | Used by | Example |
|---|---|---|---|---|---|
| `work_model.points` | map `remote, hybrid, onsite, unknown` -> int | weight | scoring.md defaults | score | `{remote: 18, hybrid: 10, onsite: 3, unknown: 9}` |
| `work_model.hybrid_onsite_only_in_metro` | bool | hard | `true` | score: hybrid/onsite outside `metro_area` -> flag `far` | `true` |
| `work_model.exceptions[]` | object | hard exception + weight | `[]` | score | see next rows |
| `…[].companies` | list | — | required | score (normalized company name) | `["BigCo"]` |
| `…[].families` | list of family ids | — | all | score | `[fde]` |
| `…[].allow` | list `hybrid \| onsite` | — | required | score: lifts `far` for these models | `[hybrid]` |
| `…[].floor` | `{currency, amount}` | hard | `compensation.floors` | score: a higher floor that applies under the exception | `{currency: BRL, amount: 45000}` |
| `…[].points` | int | weight | `work_model.points[model]` | score | `15` |
| `…[].note` | string | info | `""` | rubric, research (condition to check), summary | `"only if the company supports talks"` |
| `work_model.max_office_days_per_week` (added) | int | rubric | `null` | rubric, applications | `3` |

### `eligibility`

| Field | Type | Kind | Default | Used by | Example |
|---|---|---|---|---|---|
| `eligibility.hire_regions_ok` | list (`BR`, `LATAM`, `Americas`, `Global`, `EU`, ISO-2…) | hard | `[location.country, Global]` | collect (geo scopes), rubric (`eligible`), score | `[BR, LATAM, Americas, Global]` |
| `eligibility.needs_sponsorship` | bool | hard | `true` outside `work_authorization` | rubric: "must be authorized in X" with no sponsorship -> `eligible: no` | `true` |
| `eligibility.sponsorship_by_country` (added) | map ISO-2 -> bool | rubric + form | `{}` | rubric, applications | `{US: true}` |
| `eligibility.work_authorization` (added) | list ISO-2 | rubric | `[location.country]` | rubric, applications | `[BR]` |

### `mobility` (added) and `availability` (added)

| Field | Type | Kind | Default | Used by | Example |
|---|---|---|---|---|---|
| `mobility.relocate_domestic` | bool | rubric + form | `false` | rubric (onsite elsewhere in the country), applications | `false` |
| `mobility.relocate_international` | bool | rubric + form | `false` | rubric (relocation packages), applications | `true` |
| `mobility.relocate_to` | list ISO-2 | info | `[]` | collect (extra scopes), applications | `[PT, CA]` |
| `mobility.travel_ok` | string | rubric | `null` | rubric (FDE/DevRel travel), applications | `"up to 20%"` |
| `availability.notice_period_days` | int | form | `null` | applications | `30` |
| `availability.earliest_start` | date | form | `null` | applications | `2027-02-01` |
| `availability.planned_time_off` | list of ranges | form | `[]` | applications, interview scheduling | `["2027-03-10..2027-03-14"]` |

### `stack` (required)

| Field | Type | Kind | Default | Used by | Example |
|---|---|---|---|---|---|
| `stack.core` | list | hard + weight | required | rubric (`stack: central`), score (stack points) | `["Python"]` |
| `stack.adjacent` | list | weight | `[]` | rubric (`stack: accepted`) | `["Go"]` |
| `stack.not_primary` | list | hard | `[]` | rubric (`stack: no` when the main stack is one of these), score | `[".NET","Ruby"]` |
| `stack.accept_learnable_primary` | bool | soft | `false` | rubric cap 3: when a `not_primary` language is the team's stack but the posting does not require it ("or willingness to learn"), allow `good` instead of capping at `weak` | `true` |
| `stack.no_core_rule` | `other_connection \| drop` | hard | `other_connection` | rubric: without the core stack the job needs another real connection from `connections`, or is dropped | `other_connection` |

### Skills and evidence

| Field | Type | Kind | Default | Used by | Example |
|---|---|---|---|---|---|
| `skills[]` | list of objects | rubric | `[]` | rubric ("HAS" column) | see below |
| `skills[].name` | string | — | required | rubric, years_rules | `"LLM apps"` |
| `skills[].years` | number | rubric | `null` | rubric, years_rules | `1` |
| `skills[].hidden_from_cv` | bool | rubric | `false` | rubric (counts as evidence even if the CV is silent), summary (CV suggestion) | `true` |
| `skills[].distance` (added) | `daily \| deep \| used \| used_not_operated \| knowledge_only` | rubric | `used` | rubric (e.g. "operate a cluster" vs "used as a developer") | `used_not_operated` |
| `skills[].wants_to_learn` (added) | bool | info | `false` | applications (honest gap answer) | `true` |
| `skills[].evidence` (added) | `cv \| linkedin \| artifact \| candidate_said \| inferred` | info | `cv` | intake (inferred never feeds a hard rule) | `candidate_said` |
| `years_rules[]` | `{skill, when_required, cap}` | hard (cap) | `[]` | rubric: posting asks `when_required`+ years of `skill` -> verdict at most `cap` (`strong\|good\|weak\|no`) | `{skill: "LLM apps", when_required: 3, cap: weak}` |
| `does_not_have` | list of strings | rubric | `[]` | rubric ("DOES NOT HAVE" column: never assume) | `["model training"]` |
| `not_gaps` | list of strings | rubric | `[]` | rubric (requirements that do not count as gaps) | `["bachelor's degree"]` |
| `ai.accepted` | list of `applied \| ml_platform \| models \| data` | weight | `[applied]` | rubric (`ai` field), score (AI points when accepted) | `[applied]` |
| `ai.rejected` | same enum | hard/weight | `[]` | rubric (job centered on a rejected subtype -> verdict `no` or low), score | `[models, ml_platform, data]` |
| `ai.accepted_detail` (added) | list | rubric | `[]` | rubric (what "applied" means for this candidate) | `["agents","RAG"]` |
| `topic_stances` (added) | map theme -> `{accepted, rejected}` | rubric | `{}` | rubric, for other broad themes | `{security: {accepted: ["auth"], rejected: ["SOC analyst"]}}` |

### Domains

| Field | Type | Kind | Default | Used by | Example |
|---|---|---|---|---|---|
| `domains[]` | `{name, level, keywords}` | weight + rubric | `[]` | rubric (connection; level decides if a required domain is a gap), score (domain points by keyword) | `{name: payments, level: deep, keywords: ["payment","ledger"]}` |
| `domains[].level` | `deep \| some \| knowledge_only` | — | `some` | rubric, score | `deep` |
| `domain_preferences` (added) | `{prefer: [], avoid: []}` | weight/info | `{}` | research, score (if scoring.md uses it) | `{avoid: [gambling]}` |
| `product_relationships[]` (added) | `{company, customer: bool, kinds: [personal, business]}` | form | `[]` | applications ("are you a customer?": never guess "no"), cover notes | `{company: "ExemploBank", customer: true, kinds: [personal]}` |

### `languages`

| Field | Type | Kind | Default | Used by | Example |
|---|---|---|---|---|---|
| `languages[]` | `{lang, level, reading?, writing?, listening?, speaking?}` | hard | `[]` | rubric (`languages_required`), score (flag `lang_block` when a **required** language has `level: none`; "preferred" never cuts), applications (CEFR fields) | `{lang: es, level: none}` |
| `languages[].level` | `native \| C2 \| C1 \| B2 \| B1 \| A2 \| A1 \| none` | — | required | as above | `C1` |

### `education` (added) and `certifications` (added)

| Field | Type | Kind | Default | Used by | Example |
|---|---|---|---|---|---|
| `education.degree_type` | `bachelor \| technologist \| master \| phd \| none \| other` | rubric | `null` | rubric | `technologist` |
| `education.field` | string | rubric | `null` | rubric | `"Computer Science"` |
| `education.degree_requirement_is_gap` | bool | rubric | `true` | rubric (false = add to not_gaps) | `false` |
| `certifications` | list of strings | rubric + form | `[]` | rubric, applications | `["Cloud Associate"]` |

Exact institution name and years: `private/forms.yaml` → `education_exact`.

### `companies`

| Field | Type | Kind | Default | Used by | Example |
|---|---|---|---|---|---|
| `companies.prefer` | list of names | weight | `[]` | score (bonus), collect (target ATS boards), research | `["ExemploAI"]` |
| `companies.avoid` | list of names | hard | `[]` | score (drop) | `["BadCo"]` |
| `companies.global_bonus` | int | weight | scoring.md default | score (company `origin` not local) | `8` |
| `companies.consultancies.list` | list | hard/weight | `[]` | score (flag `consultancy`: 1 strong brand, 2 other) | `["Consult A"]` |
| `companies.consultancies.strong_brand` | list | weight | `[]` | score | `["Strong Consult"]` |
| `companies.consultancies.strong_penalty` | int (negative) | weight | scoring.md default | score | `-8` |
| `companies.consultancies.other_penalty` | int (negative) | weight | scoring.md default | score | `-60` |
| `companies.gig_platforms` | list | hard | `[]` | score (flag `gig`) | `["GigCo"]` |
| `companies.hold[]` | `{company, reason, until?}` | hard (never pushed) | `[]` | score (`hold` text), applications (skip), radar | `{company: "WaitCo", reason: "insider first"}` |
| `companies.in_process[]` | `{company, stage}` | info | `[]` | score (`hist` text), applications (confirm before another application there) | `{company: "ProcCo", stage: "technical interview"}` |
| `companies.local_only_if` (added) | list `tech_relevant \| target_domain \| large` | rubric | `[]` | rubric, research | `[large]` |
| `companies.stage_ok` (added) | list `early \| scaleup \| bigtech` | info | all | research, rubric | `[scaleup, bigtech]` |
| `companies.culture_must_have` (added) | list | info | `[]` | research (dossier question), applications (interview questions) | `["supports external talks"]` |
| `companies.network[]` (added) | `{company, relation}` | info | `[]` | applications (referral before cold apply) | `{company: "NetCo", relation: "former colleague"}` |

### `connections`, `scoring`

| Field | Type | Kind | Default | Used by | Example |
|---|---|---|---|---|---|
| `connections` | list of strings | rubric | derived from core stack, deep domains, accepted AI | rubric: the "connections that count" a verdict is built from (`connects` in the fit file) | `["deep domain: payments"]` |
| `scoring` | map | weight | `{}` | score: overrides any default in `scoring.md`, same keys | `{}` |

### `canonical_sources` (added), `narrative` (added), `key_numbers` (added)

| Field | Type | Kind | Default | Used by | Example |
|---|---|---|---|---|---|
| `canonical_sources.cv` | `{pdf, text, version, date}` | info | `cv/cv.pdf`, `cv/cv.md` | rubric (analysts read the CV text), applications (file to upload) | `{pdf: "cv/cv.pdf", version: "v4"}` |
| `canonical_sources.linkedin` | `{snapshot, source: export\|pdf\|paste\|dom, date, goal: recruiting\|authority, open_to_work: off\|public\|recruiters_only}` | info | `null` | intake, LinkedIn alignment | `{source: export, goal: recruiting}` |
| `canonical_sources.story_bank` | path | info | `cv/stories.md` | applications (open answers) | `"cv/stories.md"` |
| `canonical_sources.voice_samples` | list of paths | info | `[]` | applications (texts in the candidate's voice) | `[]` |
| `narrative.headline` | string | info | CV headline | applications, summary | `"Staff Software Engineer \| Python"` |
| `narrative.current_title` | string | form | CV | applications | `"Staff Software Engineer"` |
| `narrative.order` / `skip` | lists | info | `[]` | applications (trajectory order, what to leave out) | `skip: ["internship"]` |
| `narrative.voice` | string | info | `""` | applications | `"full sentences, the candidate's words"` |
| `narrative.free_text_links` | list of keys of `forms.links` | form | `[]` | applications (links added to "about you" fields) | `[talks]` |
| `key_numbers[]` | `{fact, value, base_year?, bucket, source}` | info | `[]` | applications (one consistent number sheet); `bucket` = `personal \| company_scale \| projected \| needs_confirmation`; only `personal` is claimed as the candidate's result | `{fact: "years of career", value: 12, base_year: 2014, bucket: personal}` |

### `agent_policy` (added)

| Field | Type | Kind | Default | Used by | Example |
|---|---|---|---|---|---|
| `agent_policy.submit` | `never \| no_captcha` | info | `never` | applications: `never` = the agent fills, the candidate clicks every submit; `no_captcha` = the agent may submit forms without captcha, login, account creation or legal attestation | `no_captcha` |
| `agent_policy.captcha_login_account_attestation` | `candidate` | info | `candidate` (fixed) | applications | `candidate` |
| `agent_policy.never_type` | list | info | `[government_id, password, otp, card_data]` (fixed minimum) | applications | — |
| `agent_policy.review_texts_before_submit` | bool | info | `true` | applications | `false` |
| `agent_policy.pasted_recruiter_message` | `context_only \| may_act` | info | `context_only` | all | `context_only` |
| `agent_policy.unknown_answer` | string | info | "search the material; without evidence leave it to the candidate" | applications | — |

### `search`, `volume`, `tracking`

| Field | Type | Kind | Default | Used by | Example |
|---|---|---|---|---|---|
| `search.linkedin.geo_ids` | map scope -> LinkedIn geoId | collect | `{}` (see `linkedin.md`) | collect_linkedin_guest.py | `{BR: 106057199, WORLD: 92000000}` |
| `search.linkedin.max_pages` | int | collect | `5` | collect | `5` |
| `search.terms[]` | `{q, scopes}` | collect | from `role_families[].search_terms` × `hire_regions_ok` | collect | `{q: "Staff Engineer Python", scopes: [BR, WORLD]}` |
| `search.boards` | list `himalayas \| hn \| remotive \| wwr \| …` | collect | all in `sources.md` | collect_boards.py | `[himalayas, hn]` |
| `volume.shortlist_size` | int | info | `40` | score (`shortlist.md`) | `40` |
| `volume.batch_size` | int | info | `40` | make_batches.py | `40` |
| `volume.weekly_applications_max` (added) | int | info | `null` | applications (batch size per week) | `15` |
| `tracking.inbound_per_week_baseline` (added) | int | info | `null` | summary, LinkedIn alignment | `2` |
| `tracking.inbound_level_seen` (added) | string | info | `null` | summary (does the profile read at the target level?) | `"mostly senior"` |

### Living sections (added)

| Field | Type | Kind | Default | Used by | Example |
|---|---|---|---|---|---|
| `assumptions[]` | `{field, value, why, confirm_by}` | info | `[]` | summary (always listed), calibration | `{field: "work_model.max_office_days_per_week", value: 3, why: "not answered"}` |
| `open_questions[]` | `{id, block, question, why, blocks}` | info | `[]` | summary, next intake round (delivered together, never as pop-ups) | `{id: Q1, block: F, question: "…", blocks: none}` |
| `calibration_log[]` | `{date, round, job_id, candidate_said, rule, field, old, new}` | info | `[]` | revision history (`profile-intake.md` section 5) | see template |

---

## `private/forms.yaml`

Read only by the agent filling an application form (`applications.md`). Every value comes from the
candidate's statements or documents. Kind is `form` for all fields.

| Field | Type | Default | Notes | Example |
|---|---|---|---|---|
| `schema_version`, `privacy` | int, `private` | `1`, `private` | — | — |
| `name.first`, `name.middle`, `name.last`, `name.full` | strings | required for forms | legal name, exactly as in documents | `first: "Ana"`, `last: "Example"` |
| `name.preferred` | string | `name.first` | — | `"Ana"` |
| `pronouns` | string \| null | `null` | only if the candidate declared them | `null` |
| `contact.email`, `contact.phone` | string | required | the ones used in ATS accounts | `"ana.example@example.com"` |
| `contact.city/region/country/postal_code/timezone` | strings | from `profile.location` | — | `"30000-000"` |
| `address.*` | `{only_if_required: true, street, number, complement, district, postal_code}` | `null` | only when a form requires a full address | — |
| `birth_date` | `{value, only_if_required: true}` | `null` | only when required | `{value: 1990-01-01}` |
| `links.*` | map name -> URL | `{}` | LinkedIn, GitHub, site, talks, portfolio | `{talks: "https://ana.example.dev/talks"}` |
| `cv` | path | `profile.canonical_sources.cv.pdf` | the CV file uploaded | `"cv/cv.pdf"` |
| `never_stored` | list | `[government_id, passwords, otp, card_data]` | the candidate types these | — |
| `current` | `{company, title, regime, since}` | `null` | "current employer / title" fields | `{title: "Staff Software Engineer"}` |
| `current_package` | `{base: {currency, amount}, bonus, profit_sharing, benefits, pto_days, equity}` | `null` | **only** when the question is explicitly about current pay, and then the full package, never the bare base | — |
| `ask.rule` | string | the rule below | — | — |
| `ask.by_regime.<regime>` | `{currency, period?, min, max, single_number}` | required for forms with pay fields | **A compensation field takes the ASK range; a single-number field takes `single_number`; never a value below the floor.** | `clt: {currency: BRL, min: 38000, max: 46000, single_number: 42000}` |
| `ask.annual` | same shape with `period: year` | derived | yearly fields; derive with `annualization` | — |
| `ask.annualization` | map regime -> factor | `{clt: 13.33, pj: 12, contractor: 12}` | an employee package in countries with a 13th salary and vacation bonus is about 13.33 monthly salaries; check any conversion an AI made | — |
| `work_authorization` | `{citizenship, authorized_to_work_in, needs_sponsorship: map, permanent_resident_elsewhere}` | from `profile.eligibility` | correct stale ATS values against this | — |
| `education_exact` | `{institution, institution_fallback, degree, field, start, end}` | `null` | exact name for ATS lists; `"Other"` when missing | — |
| `certifications` | list | `[]` | with ids only if a form asks | — |
| `previous_jobs[]` | `{company, title, regime, from, to, location}` | `[]` | for ATS that ask full history; dates `YYYY-MM` (forms often want MM/YYYY) | — |
| `answers.*` | map | — | standard answers: `how_found_default`, `referral`, `ex_employee` (`ask` = check history per company), `relatives_at_company`, `public_office_last_5y`, `notice_period`, `ai_disclosure` (the sentence for "how was this application prepared?"), `free_text_default_links`, `sources` | `ai_disclosure: "…with the help of an AI assistant…"` |
| `consents.*` | `accept \| decline \| ask` | `privacy_terms_required: accept` (if the candidate agreed), `marketing_opt_in: decline`, `share_with_third_parties: decline`, `talent_pool: ask` | — | — |
| `consents.data_processing` | `{given, date, scope, retention}` | required in mentor mode | the mentee's recorded consent | — |
| `diversity.policy` | string | `"asked live, never persisted in shared files"` | values are asked at the form, every time | — |
| `diversity.fallback_when_unavailable` | string | `"Prefer not to say"` | — | — |
| `diversity.values` | `null` | `null` | never stored | — |

---

## Workspace and data files

The skill never stores candidate data. Each candidate has one workspace folder (`<ws>`), outside the skill.
All scripts take the workspace as an argument and use paths relative to it.

### Workspace tree

```
<ws>/
  profile.yaml            shareable with subagents; no contact/legal/diversity/current-pay data
  private/forms.yaml      PRIVATE: contact, address, birth date, current package, ask ranges, diversity policy
  profile-summary.md      one page for the candidate (profile-intake.md section 3)
  cv/                     cv.pdf + cv.md (text); linkedin.md (export/PDF/paste); stories.md (optional)
  rubric.md               generated from the profile (build_radar.py rubric, or written by the agent) for analysts
  data/
    raw/<source>/...      raw responses (never re-fetch what is here)
    jobs/<source>-<YYYYMMDD>.json   collector outputs
    jd/<job_id>.md        full posting text, one file per job
    batches/batch-NN.json analyst input (make_batches.py)
    fit/fit-NN.json       analyst output
    companies/<batch>.json          company dossiers
    targets.yaml          target companies with ATS + token (optional)
  overrides.json          the candidate's decisions; always win
  out/
    radar.html            the mini-app (publish this)
    jobs-final.json       merged + scored
    shortlist.md          top N with why/gaps/links, grouped by company
    calibration-NN.md     calibration round sheet (profile-intake.md section 5)
  applications/
    <YYYY-MM-DD>-<company>-<role>.md   application kit (applications.md)
    <YYYY-MM-DD>-batch-NN.md           one application batch: jobs, status, what waits for the candidate
    answers-bank.md                    reusable open answers with sources
    inbound-log.md                     recruiter approaches, one line each (date, company, channel, role/range, hook, status)
    <company>/                         created once a process has 2+ conversations (prep, debriefs, state)
```

### `data/targets.yaml` (optional)

```yaml
companies:
  - { name: "ExemploAI", ats: greenhouse, token: exemploai, site: "https://exemploai.example", careers_url: null, note: "" }
```
`ats`: `greenhouse | lever | ashby | smartrecruiters | workable | recruitee | teamtailor | workday | inhire | gupy`.
Workday token = `<tenant>.wd<N>/<site>`; InHire token = tenant; Gupy token = subdomain.

### Jobs file: `data/jobs/<source>-<YYYYMMDD>.json`

Written by every collector and every source-sweep analyst.

```json
{ "source": "greenhouse", "collected_at": "2026-12-06T12:00:00-03:00",
  "coverage": {
    "companies_checked": [ {"company": "X", "ats": "greenhouse", "token": "x", "open": 12, "matched": 2, "note": ""} ],
    "sources_checked":   [ {"source": "Himalayas", "url": "…", "verdict": "worth|sometimes|not_worth|blocked", "note": ""} ],
    "not_covered": ["…"] },
  "jobs": [ {
    "id": "gh-x-123456",
    "source": "Greenhouse",
    "url": "https://…", "apply_url": "https://…|null",
    "title": "…", "company": "…", "company_slug": "x|null",
    "location": "São Paulo, Brazil|Remote - LATAM|…", "country": "BR|null",
    "work_model": "remote|hybrid|onsite|unknown",
    "eligible_regions": "text from the posting|null",
    "salary": { "currency": "USD", "min": 7000, "max": 9000, "period": "month|year|hour", "text": "raw" },
    "posted": "YYYY-MM-DD|null",
    "jd_path": "data/jd/<id>.md|null", "jd_complete": true,
    "ats": "greenhouse|lever|…|null",
    "tags": [], "applicants": "text|null", "closed": false } ] }
```
`id` is stable: `<src-prefix>-<company-slug>-<native id>`; LinkedIn = `li-<id>`; fallback `x-` + md5(url)[:10].
`source` is a human label (the build joins merged sources with " + "). `salary` may be `null`. Unknown =
`null`, never invented.

### Batch file: `data/batches/batch-NN.json` (input to one analyst)

```json
{ "batch": "NN", "rubric": "rubric.md",
  "jobs": [ { "id": "…", "title": "…", "company": "…", "url": "…", "location": "…", "work_model": "…",
              "salary": null, "jd_path": "data/jd/<id>.md", "jd_complete": true } ] }
```

### Fit file: `data/fit/fit-NN.json` (analyst output, a list)

```json
[ { "id": "…", "read": true, "open": true,
    "verdict": "strong|good|weak|no|unread",
    "stack": "central|accepted|no", "ai": "applied|ml_platform|models|data|none",
    "level": "staff+|senior|mid|management|other",
    "work_model": "remote|hybrid|onsite|unknown",
    "eligible": "yes|likely|no|unclear",
    "languages_required": ["es"],
    "salary": { "currency": "USD", "min": 0, "max": 0, "period": "month", "text": "" },
    "connects": ["≤4 items, from the posting"], "gaps": ["≤5 items, from the posting"],
    "requirements": "one literal line", "why": "two sentences to the candidate, in meta.language",
    "beyond_rubric": "anything stricter than the rubric the analyst applied, or null",
    "unread_reason": null,
    "recommendation": "apply_now|adjust_then_apply|skip|practice|null" } ]
```
`open: false` removes the job. `recommendation` is optional (see `fit-rubric.md`).

### Company dossier: `data/companies/<batch>.json`

`{ "companies": [ … ] }`, each:
`{ name, key, site, careers_url, ats, ats_token, hq, size, origin: "BR|global|…", segment, what, why_fit,
stack: [], stack_presence: "strong|some|weak|none|unknown", ai, remote_policy, hiring_signal: "text with date",
news: [ {date, title, url} ], engineering_brand: "blog/OSS/talks/meetups", people: [ {name, title, why, url} ],
salary_signals, red_flags: [], confidence: "high|medium|low", sources: [] }`.
People: public role only (engineering leadership, DevRel, talent), with source; no personal contacts.
`name` must match the company name used in jobs (matched by normalized name + aliases).
Optional top-level `coverage` next to `companies`:
`{ websearch_calls, not_covered: [], browser_queue: [], shallow: [] }` (what was not read, what waits for
the logged-in browser, which dossiers are shallow and must be redone).

### `overrides.json` (the candidate's decisions; always win)

```json
{ "drop": ["id"], "patch": { "id": { "field": "value" } },
  "status": { "id": "saved|applied|interviewing|offer|rejected|discarded" },
  "notes": { "id": "free text" }, "reasons": { "id": "why discarded" },
  "fit": { "id": { "verdict": "good", "why": "…", "gaps": [] } } }
```
The radar exports its browser state in exactly this shape (`status`, `notes`, `reasons`) so the agent can
merge it. A `reasons` entry repeated across jobs is a profile rule, not a case (`profile-intake.md` section 5).

### `out/jobs-final.json` and the radar data

Each job = jobs-file fields + fit fields + computed: `role` (family id), `org`, `score` (0–100),
`score_breakdown` (text "role +28 · stack +15 · …"), `ok` (passes every hard rule and verdict ∈
`strong|good`), flags `below`, `far`, `lang_block`, `level_low`, `gig`, `consultancy` (`0|1|2`), `hist`
(in-process text), `hold` (text), `status` (from overrides), `company_key`.

Radar data object injected at `__DATA__` in `assets/radar-template.html`:
```json
{ "meta": { "generated": "…", "language": "pt-BR", "alias": "candidate-a", "counts": {}, "sources": [] },
  "profile_summary": { "…": "no private data" },
  "jobs": [ … ], "companies": [ … ], "method": "<html>" }
```
