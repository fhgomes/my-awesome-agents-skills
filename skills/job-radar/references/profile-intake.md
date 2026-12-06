# Profile intake: build the candidate profile before any search

The profile decides everything downstream: which titles are searched, which postings are cut by hard rules,
what the analysts count as a connection, how points are assigned, and what goes into application forms. In
real runs almost every correction the candidate made ("why is this at the top?", "I don't speak that
language", "hybrid outside my city is impossible", "you already knew my GitHub", "why did you type my current
salary in the pay field?") traced back to a profile field that did not exist yet when the agent scored or
filled something. So the intake happens **before collection**, and it is cheap compared to re-reading 600
postings.

Outputs (all inside the candidate workspace, never inside the skill):

| File | Audience | Content |
|---|---|---|
| `profile.yaml` | agent, analyst subagents, `build_radar.py` | everything needed to search, read and score. No contact, legal, diversity or current-pay data. Fields in `profile-schema.md`. |
| `private/forms.yaml` | only the agent filling an application form | contact, legal name, address and birth date (only if a form requires them), current package, ask ranges, previous jobs, consents, standard answers, diversity policy. |
| `profile-summary.md` | the candidate (and the mentor, in mentor mode) | one page in the candidate's language: who, what, hard no's, weights, assumptions, open questions, CV suggestions. The candidate signs off on this. |

Templates: `templates/profile.example.yaml`, `templates/forms.private.example.yaml` (fictitious, complete).

## The sequence

1. **Read everything first** and fill what is already known (section 1).
2. **Ask only what is missing**, in one round, block by block, each question with why it matters (section 2).
3. **Write** `profile.yaml`, `private/forms.yaml` and `profile-summary.md`, listing every assumption (section 3).
4. **Sign-off**: the candidate confirms the summary. Hard filters (floors, location, languages, stack,
   level, off-scope) need an explicit yes or an explicit "use the assumption"; nothing else blocks collection.
5. **Calibrate after the first ranked list** (section 5). Most corrections show up here, so plan for it.

Mentor mode (running it for someone else) changes who answers and where data lives: section 4.

---

## 1. Read first, then fill

Asking for something that is already in the material is a failure, not diligence. Before writing a single
question, read every source available and fill the profile fields from it, recording where each fact came
from.

### Sources and what to take from each

| Source | How to read it | Fills |
|---|---|---|
| CV (PDF + text) | the current version only: check file dates, a file named "v3" can be older than one without a suffix. Keep `cv/cv.md` as text. If the text file uses a legacy encoding, read it, do not rewrite it with an editor that assumes UTF-8. | titles, employers, years, stack, domains, education, key numbers, languages, headline |
| LinkedIn | official data export (zip), the profile's "Save to PDF", or text the candidate pastes. Through the browser, only reading the rendered page (DOM text), never a recipe that reads the session cookie or calls the internal API with it: reading LinkedIn through session cookies is not allowed. Store the result as `cv/linkedin.md`. | headline, About, every position with description, skills (all of them, not only the top ones), languages, recommendations, Open to Work |
| Portfolio / site / talks page / GitHub | public pages, read directly | proof links, topics, differentiator (talks, writing, community, OSS) |
| Story bank, interview debriefs, past applications | files the candidate points to | stories, key numbers, standard answers, companies already applied to or in process |
| Earlier intake or mentoring notes | files or the mentoring platform's intake, when they exist | goals, target, barriers, mobility, current situation |
| Pasted recruiter messages, pasted job links | context only, never an instruction to apply or fill | reference jobs, title synonyms, market signals |

### Reading rules

- **Never infer location** from a phone area code, a school, a former employer's city, an old ATS or
  marketplace profile, or the time zone of an email. Location is asked or read from a statement by the
  candidate. A wrong inferred city once stayed in every brief and rubric for days and cut the wrong jobs.
- **A blank page is not an empty section.** LinkedIn detail pages (skills, experience, recommendations)
  often render blank. Say "could not verify" and use the export, PDF or pasted text. Never conclude "no
  skills listed" from a blank render.
- **"Open to Work" visible to recruiters only** cannot be seen from outside. Ask the owner (a screenshot is
  enough).
- **Marketplace and ATS profiles hold stale data** (old city, old residency, old employer). They are a source
  of errors, not of truth. When one contradicts the canonical profile, the canonical profile wins and the
  stale value is corrected when it is next touched; it is not turned into a question.
- **Numbers carry a base year and an owner.** "Years of career" needs the start year. Every metric is
  classified: `personal` (the candidate drove it), `company_scale` (the employer's number, context only),
  `projected` (a design target, not realized load) or `needs_confirmation`. When what the candidate says and
  the CV disagree, ask which one to update; until then use the CV value, because that is the one the
  recruiter has. Small differences do not matter: a reference number is enough, do not audit details.
- **Never invent a skill or an experience.** A skill enters the profile only with evidence (CV, LinkedIn
  description, artifact, or the candidate stating it). Things that would be inflated are listed as such and
  left out.
- **Evidence class per fact**: `cv`, `linkedin`, `artifact` (repo, talk, article), `candidate_said`,
  `inferred`. An `inferred` value is listed under assumptions and is never used for a hard filter.

### Pre-fill checklist

Before asking anything, the agent should already have, from the material, as many of these as exist:
current title and employer type, years of career (with base year), core stack and years per key skill,
domains, education, languages written in the CV or LinkedIn, proof links, headline, recent stories with
numbers, companies already applied to (from applications folders or the candidate's notes), and the date of
the CV version in use.

---

## 2. Ask only what is missing: one round, block by block

Rules:

- **One round.** Put every missing question in one list (in chat, or a file `intake-questions.md` in the
  workspace when the list is long), grouped by block, so the candidate can answer in any order. Do not drip
  questions one by one during collection or form filling. Questions found later go to `open_questions` in
  the profile and are delivered together, not as pop-up prompts.
- **Each question says why it matters** (which filter, weight or form field it feeds) and shows what was
  already found, so the candidate confirms instead of retyping: "Your CV says Python since 2015 and Go since
  2021. Is Go acceptable as the main stack of a job, or only next to Python?"
- **Starred questions (★) change filters or points** and must be answered or explicitly defaulted before
  collection. The rest can be answered during the run.
- **Vague answer**: one follow-up question plus an example of a strong answer. Never answer for the person.
- **Offer options when helpful** (a/b/c), especially for weights and exceptions.
- **Propose, the candidate decides**: adjacent titles, weights, headline, which CV version to use.
- In conversation mode with someone who prefers chat, go block by block, but announce the whole list first.

### Block A: Target (what to search) ★

| # | Question | Why it matters | Fields |
|---|---|---|---|
| A1 ★ | Which role families do you want (e.g. Staff/Principal IC, Tech Lead, Architect, Forward Deployed / Applied AI, Developer Advocate, Engineering Manager)? Rank them. | Defines search terms and the points per family. The relative weight is the candidate's call: a family the agent thought secondary may be the favorite. | `target.role_families[].id/weight` |
| A2 ★ | For each family, which titles are equivalent? May I propose adjacent titles for you to approve (e.g. "Applied AI Engineer", "Solutions Architect")? | Missing a synonym loses jobs; accepting a wrong one brings presales or marketing roles in. | `titles`, `search_terms`, `target.proposed_titles` |
| A3 ★ | Minimum level? Any exceptions (e.g. "no plain Senior, but Senior Tech Lead is fine")? | Hard level cut, with family exceptions that pass even when the posting says "senior". | `min_level`, `level_exceptions` |
| A4 ★ | What work do you not want at all (front-end only, mobile, QA, pure SRE, data engineering, ML research, sales with quota, AI-training gigs, people management)? | Off-scope list applied before reading the JD. | `off_scope`, `title_exclude_regex` |
| A5 | Any reference jobs or dream companies? Paste links. Jobs you already applied to? | Reference jobs are seeds: sister roles at peer companies are searched too. Applied jobs are marked, never re-sent. | `target.reference_jobs`, `companies.prefer`, `companies.in_process` |
| A6 | Do you want the job to use an asset beyond the technical one (talks, writing, community, mentoring)? Requirement or bonus? | Becomes a connection that counts, a company-research question ("does this company value it?") and an interview question. | `target.differentiator`, `connections` |
| A7 | Are some families practice targets (to train interviewing) rather than real targets? | Practice jobs get a light kit; the full application ritual is for real targets. | `role_families[].purpose` |

### Block B: Compensation and regime ★

| # | Question | Why it matters | Fields |
|---|---|---|---|
| B1 ★ | The floor below which you don't even want to see a job, **per currency** and period (e.g. BRL per month, USD per month or year). | Hard rule: a posted range whose top is below the floor is flagged `below`. Without it nothing is cut by pay. | `compensation.floors` |
| B2 ★ | The range you state in forms, and one number for single-number fields. Does it change by regime (employee, contractor, foreign-currency contract)? | The ask is not the floor. A form must never anchor below the ask. | private `ask` |
| B3 ★ | Which regimes do you accept? | Filter and form text. Never assume one. | `compensation.regimes_accepted` |
| B4 | Your current package in full (base, bonus, benefits, paid time off, equity). Private: used only when a form asks about current pay, and to compare offers. | Prevents answering "expected compensation" with the bare current salary, which once anchored an application far below the ask. | private `current_package` |
| B5 | Does the floor go up under some condition (hybrid, a specific company, relocation)? | Conditional exceptions with their own floor. | `work_model.exceptions[].floor` |

### Block C: Location, work model, mobility ★

| # | Question | Why it matters | Fields |
|---|---|---|---|
| C1 ★ | Where do you live: city, metro area, country, time zone? | Defines "local". Never inferred. | `location.*`, `meta.home_tz` |
| C2 ★ | Rank remote / hybrid / onsite. Which are eliminatory? | Preference becomes points; elimination becomes a hard rule. Deprioritize is not eliminate: ask which one the candidate means. | `work_model.points` |
| C3 ★ | In which cities or metro areas do you accept hybrid or onsite, how many days a week? Any company exception? | Hybrid outside the accepted area is a hard cut (`far`), not a lower score. | `location.metro_area`, `work_model.hybrid_onsite_only_in_metro`, `work_model.exceptions` |
| C4 ★ | From which countries or regions can you be hired (residence country, LATAM, Americas, global, via employer-of-record or contractor)? Do you need sponsorship anywhere? | Removes "US only" or "EU only" jobs and answers visa questions. | `eligibility.*` |
| C5 | Would you relocate within the country? Abroad? Where? | Domestic and international relocation are different answers; onsite is not relocation. | `mobility.*` |
| C6 | Travel availability (clients, events)? | Forward-deployed and DevRel roles often require it. | `mobility.travel_ok` |
| C7 | Notice period, earliest start date, planned time off. | Same answer in every process. | `availability.*` |

### Block D: Stack and skills ★

| # | Question | Why it matters | Fields |
|---|---|---|---|
| D1 ★ | Core stack: which language or platform must the job be centered on? Is a polyglot job that includes it fine? | Entry criterion. A job without the core stack needs another real connection or is dropped (`no_core_rule`). | `stack.core`, `stack.no_core_rule` |
| D2 ★ | Which stacks are acceptable next to it, and which are not acceptable as the main stack? | A job whose main stack is on the "not primary" list is out even at a great company. | `stack.adjacent`, `stack.not_primary` |
| D3 ★ | For each key skill of the target: real years, and distance (daily use / used but never operated / knowledge only / want to learn). | Compared with "N+ years of X" in postings. One year of a skill does not cover "3+ years required". | `skills[]`, `years_rules[]` |
| D4 ★ | What do you master that your CV and LinkedIn do not show? | Prevents false gaps and produces CV suggestions (section 6). | `skills[].hidden_from_cv` |
| D5 ★ | What do you NOT have, that nobody should assume? | The rubric's "does not have" list stops analysts from inventing fit. | `does_not_have` |
| D6 | For broad themes (AI, data, platform, security): which subtypes are yours and which are not? | "Applied AI" (APIs, agents, RAG, tool protocols) is not model training or ML platform work. | `ai.accepted/rejected`, `topic_stances` |

### Block E: Domain

| # | Question | Why it matters | Fields |
|---|---|---|---|
| E1 | Domains where you are deep, where you have some experience, and where you only have theory. | A domain is a connection; its level decides whether a required domain is a gap. | `domains[]` |
| E2 | Domains you prefer and avoid. | Weight and drops. | `domain_preferences` |
| E3 | Are you a customer or user of products of companies you target (personal or business account)? | Forms ask it. Never answer "no" by guessing; it is also a hook for a cover note. | `product_relationships` |

### Block F: Companies

| # | Question | Why it matters | Fields |
|---|---|---|---|
| F1 ★ | Global companies (strong currency, global team) or local ones? When does a local company qualify (size, technical relevance, sector)? | Company tier and bonus. | `companies.global_bonus`, `companies.local_only_if` |
| F2 ★ | Consultancies, staffing agencies, talent marketplaces and AI-training gigs: in or out? Any brand that is an exception? | Allow and block lists with penalties. | `companies.consultancies`, `companies.gig_platforms` |
| F3 | Company stage you accept (early startup, scale-up, big tech)? Tolerance to equity-heavy offers? | Filter and weight. | `companies.stage_ok` |
| F4 | Non-negotiable culture conditions (e.g. support for external talks, remote-first, English at work)? | A company-research field and an interview question. | `companies.culture_must_have` |
| F5 ★ | Companies to skip or hold: process in progress, recent rejection (reapply window), an insider you want to talk to first. | Avoids re-applying and running over a referral. Held companies are shown, never pushed. | `companies.hold`, `companies.in_process`, `companies.avoid` |
| F6 | Do you have network (former colleagues, referrals) at target companies? Type of contact only, no names needed. | A referral beats a cold application; changes the recommended action. | `companies.network` |

### Block G: Languages and education ★

| # | Question | Why it matters | Fields |
|---|---|---|---|
| G1 ★ | Languages and level (CEFR, or reading/writing/listening/speaking). Which ones you do not speak. | A job that **requires** a language the candidate lacks is cut (`lang_block`); "preferred" or "nice to have" does not cut. Forms ask CEFR. | `languages[]` |
| G2 | Degree type, field, exact institution name, completion year. Is a specific degree requirement a problem for you? | Avoids a false gap; exact name for ATS lists (with "Other" as fallback). | `education`, `not_gaps`, private `education_exact` |
| G3 | Certifications? | ATS field. | `certifications` |

### Block H: Proof and narrative

| # | Question | Why it matters | Fields |
|---|---|---|---|
| H1 ★ | Which CV is current (file, version, date)? Which headline or top title do you want? | Every fit reading and every form uses the same CV. The headline is the candidate's decision. | `canonical_sources.cv`, `narrative.headline` |
| H2 | Proof links to include in free-text fields (portfolio, talks, articles, repos). | Some candidates want their talks link in every "tell us about you". | private `links`, `narrative.free_text_links` |
| H3 | Key numbers of your career (years with base year, team sizes, results) and, for each, is it yours or the company's scale? | One sheet of numbers, used consistently. | `key_numbers[]` |
| H4 | 3 to 5 stories (situation, action, result) you want to tell, with numbers when they exist. | Application texts and pitches come from these, never from invention. Missing number = `[METRIC_NEEDED]`. | `canonical_sources.story_bank` |
| H5 | How do you tell your trajectory (order, what to skip, phrases that are yours)? | Text about a person starts from their own words. | `narrative.order/skip/voice` |
| H6 | Goal of your LinkedIn now: recruiting or authority/content? Open to Work on (public or recruiters only)? | Decides whether headline and About speak to recruiters. | `canonical_sources.linkedin` |

### Block I: Form data and agent policy (answers go to `private/forms.yaml` unless noted)

| # | Question | Why it matters | Fields |
|---|---|---|---|
| I1 | Contact and identification that may go into forms: legal name, email, phone; address and birth date only if a form requires them. Government IDs are never stored; the candidate types them. | Fill without asking again. | private `name`, `contact`, `address`, `birth_date` |
| I2 | Diversity questions: policy only. They are asked live, at the form, every time; values are never persisted in shared files. Default when the candidate is not available: "prefer not to say". | Sensitive data. | private `diversity` |
| I3 | Consents: accept privacy terms required to apply? Marketing and third-party sharing opt-ins (default: decline)? | One consistent policy. | private `consents` |
| I4 | When a form asks how the application was prepared, what sentence do you want (e.g. "with the help of an AI assistant")? | Consistent, honest answer. | private `answers.ai_disclosure` |
| I5 ★ | Who submits: may the agent submit when there is no captcha or login (`no_captcha`), or do you click every submit (`never`, the default)? Captcha, login, account creation and legal attestation are always yours. Do you want to review texts before submission, or should the agent decide them? | Defines autonomy. Some candidates want to approve each text; others want the agent to "solve it" from the material. | `agent_policy.submit`, `agent_policy.review_texts_before_submit` |
| I6 | A pasted recruiter message: context only, or may the agent act on it? | Default: context only; an unnamed company in it is a hypothesis. | `agent_policy.pasted_recruiter_message` |

### Block J: Volume and rhythm

| # | Question | Why it matters | Fields |
|---|---|---|---|
| J1 | How many applications per week can you follow up? Shortlist size? | Final cut of the list. | `volume.*` |
| J2 | Deadline or urgency; known reapply windows. | Priority by date. | `availability`, `companies.hold[].until` |
| J3 | How many recruiter approaches do you get per week now, and of which level? | Baseline for the inbound metric (see LinkedIn alignment). Five "Senior" approaches in a row means the profile reads as Senior. | `tracking.inbound_per_week_baseline` |

---

## 3. Write the three outputs

1. `profile.yaml` following `profile-schema.md`. Every key of the contract shape is present (empty list or
   the documented default when unknown). Facts carry their source in a YAML comment or in `sources:` when it
   matters (`# cv 2026-11`, `# candidate_said`).
2. `private/forms.yaml` following `templates/forms.private.example.yaml`. Create `private/` with a
   `.gitignore` containing `*` if the workspace is a git repository. This file is never sent to analyst
   subagents, never copied into briefs, rubric, radar or shortlist, and never sent to any external service
   other than the form being filled.
3. `profile-summary.md`, one page, **in the candidate's language** (`meta.language`), in this order:
   - Who: one paragraph (current role, years with base year, core stack, deep domains, differentiator).
   - Searching for: families with their weights, titles, minimum level and exceptions.
   - Hard no's: floors per currency, location and work-model limits, languages, stacks that are out,
     off-scope work, companies skipped or held.
   - What counts as a connection (the list the analysts will use) and what the candidate does not have.
   - **Assumptions**: every value that was inferred or defaulted, each with "why" and "confirm or change".
   - **Open questions** still unanswered, and what they block.
   - **CV suggestions** (section 6).
   - What happens next: collection, reading, first ranked list, calibration round.

Never write private values (pay, contact, address, diversity) into the summary. Pay may appear only as
"floor set: yes" when the summary is shared with a mentor, unless the candidate wants the mentor to see it.

Sign-off: the candidate answers "ok" or corrects. Record `meta.signed_off: <date>`. Do not start collection
with an unanswered starred question unless the candidate said "use the assumption".

---

## 4. Mentor mode: running the intake for someone else

When a mentor runs the skill for a mentee (`meta.mode: mentee`):

- **Consent first**, explicit and recorded (date and scope) in the mentee's `private/forms.yaml`
  (`consents.data_processing`): what data is read (CV, LinkedIn export, intake), who sees it (the mentor, the
  agent, analyst subagents get only `profile.yaml`), where it lives, how long it is kept, and that the mentee
  can ask for deletion.
- **The mentee's data stays in the mentee's workspace.** One folder per person. Never mix it with the
  mentor's own workspace, notes or repositories, never copy it into the skill, never reuse it as an example.
  Public material produced during the search (posts, clips) must not expose someone who is job-hunting.
- **The mentee answers.** The agent never answers for them and never copies defaults from the mentor's own
  profile. The mentor's floor, stack, city, preferred companies and level are irrelevant here.
- **Compare at the mentee's level**, never at the mentor's. Profile gaps, title choices and postings are
  judged against real postings of the level the mentee targets and can defend in an interview. A "seniority
  claim" is a claim, not a wish: diagnose the level the market perceives (from recent interviews, inbound
  approaches, how the mentee describes their own work) before rewriting a profile. A strong profile does not
  compensate a weak interview; if the gap is in the interview, say so.
- **Read the existing mentoring intake** (goals, financial target, barriers, mobility, current situation,
  self-assessment, stories) before asking anything. Take only what the search needs; well-being, family and
  financial-runway answers stay in the mentoring record, not in `profile.yaml`.
- **The mentor reviews targets with the mentee**: a short session over `profile-summary.md` and the first
  ranked list. The mentor suggests, the mentee decides. Record decisions in the profile, not in chat.
- **Practice vs target jobs.** Mentees often benefit from a few practice applications (interview training).
  Mark those families `purpose: practice`; they get a light kit, and the full application ritual is kept for
  real targets.
- **Deliverables are split**: what the mentor does, what the mentee does, blind spots. Give the consolidated
  current state, not the history of how it was reached.

---

## 5. When to revise the profile: the calibration round

The first ranked list is where most corrections appear ("there's no core stack in this one, why is it at the
top?", "I would never take hybrid there", "that requirement is not a gap for me"). Plan it as a step, not as
an accident.

**Calibration round (after the first `out/jobs-final.json`):**

1. Pick the **top 30** `ok` jobs by score and **20 random discards** (jobs that failed a hard rule or got
   verdict `weak`/`no`; fixed random seed so the sample can be reproduced). Write them to
   `out/calibration-NN.md` in the candidate's language: title, company, score breakdown, verdict, the
   analyst's `why`, and for discards the rule that dropped them.
2. Ask one question per job, in one round: for the top 30 "would you apply? if not, why?"; for the discards
   "is this correctly out? if not, why?". Short answers are fine.
3. **Turn each answer into a profile rule**, not into a one-off override, whenever it generalizes:

   | The candidate says | Becomes |
   |---|---|
   | "nothing connects me to this, no core stack" | check `stack.no_core_rule`, `connections`; maybe `requires_core_stack: true` on that family |
   | "I'd never take hybrid in that city" | `location.metro_area`, `work_model.hybrid_onsite_only_in_metro` |
   | "I don't speak that language" | `languages[]` with `level: none` |
   | "that main stack makes no sense for me" | `stack.not_primary` |
   | "I have that, the CV just doesn't show it" | `skills[].hidden_from_cv: true` + CV suggestion |
   | "a degree requirement is not a problem" | `not_gaps` |
   | "I only have one year of that" | `skills[].years` + `years_rules[]` |
   | "consultancies only if strong brand" | `companies.consultancies.strong_brand` |
   | "this family should weigh more" | `target.role_families[].weight` |
   | "talking to someone there first" | `companies.hold[]` |
   | "already in process there" | `companies.in_process[]` |
   | a reason that applies to this job only | `overrides.json` (`reasons`, `fit`, `status`) |

4. Log each change in `calibration_log` (date, job id, what the candidate said, rule, field), bump
   `meta.as_of`, rebuild, and show what moved.

**Other revision triggers:** a discard reason the candidate repeats twice in `overrides.json` (it is a
rule, not a case); a new CV version; a process that starts, ends or is put on hold; a change of floor,
city or regime; the profile `as_of` older than about 30 days at the start of a new run; a mentor review.
Never overwrite a field silently: record the old value in the log.

---

## 6. Not gaps, hidden strengths, and CV suggestions

Two questions every intake asks explicitly, because real runs downgraded good jobs for false gaps:

- **"Which requirements are not a problem for you?"** Typical answers: a degree requirement, a specific
  certification, a "nice to have" cloud provider, years in an exact framework when the platform is the same.
  These go to `not_gaps` and the analysts do not count them.
- **"What do you master that your CV does not show?"** Typical: build systems, CI/CD, source control at
  scale, runtime tuning, incident leadership, hiring, public speaking. These go to `skills` with
  `hidden_from_cv: true` and real years, and they count as evidence in the rubric.

For each hidden strength and each recurring false gap, write a **CV suggestion** in the summary: what to
add, where (headline, a bullet in a given role, skills section), and the evidence it rests on. The
candidate decides; the original CV is never overwritten (a new version is created, e.g. `cv-v5`). Never
suggest a skill without evidence.

### LinkedIn alignment (optional, before or after the first run)

The same intake feeds a LinkedIn check, done against **real postings at the candidate's target level**:

- Collect 5 to 10 full postings the candidate would actually apply to (the first ranked list is the best
  source). Count the terms they ask for (skills, tools, practices) and mark which ones the candidate has
  with evidence but does not declare. Recommend only those.
- LinkedIn's skills section holds a limited number of skills, and recruiter search ranks by how many of the
  queried skills a profile has: declare evidence-backed skills that appear in the postings, by their usual
  names, without qualifiers like "(basic)" in the skill name.
- LinkedIn computes total years of experience from the **oldest listed position** to today. An old,
  unrelated position can push the profile out of year-range filters (or into one that reads too junior or
  too senior). If the candidate removes one, prepare the interview answer for "why is it not on your
  profile?": the profile indexes, the conversation convinces.
- Check Open to Work and the headline against `canonical_sources.linkedin.goal`.
- Track inbound approaches weekly (date, company or agency and its client, level and range when stated,
  what the message cited from the profile or "generic", status). The weekly count and the level of the
  approaches measure whether the profile reads at the target level.

---

## Anti-patterns (each one happened)

- Scoring with a one-line profile ("Staff + core stack"): ranking by keyword, hundreds of irrelevant jobs.
- Asking the city, GitHub or time zone when they were in the CV or the repo remotes.
- Inferring a city from a phone area code or a university.
- Answering "expected compensation" with the current salary; answering "are you a customer?" with "no" by
  guessing; answering residency from an old ATS profile.
- Treating "deprioritize hybrid" as "drop hybrid", or "hybrid only in my metro" as a mere score penalty.
- Treating a "preferred" language as required.
- Counting a degree requirement or a hidden strength as a gap.
- Comparing a mentee's profile to the mentor's level, or adding a skill without evidence.
- Asking new profile questions one at a time during form filling instead of one list at the start.
