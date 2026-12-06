# Scoring — points, hard rules, `ok`

`build_radar.py build` turns every job (collector fields + the analyst's fit) into a score
from 0 to 100, a written breakdown, a set of flags, and `ok`. The score orders the list;
**the hard rules and the read verdict decide what the candidate sees first.** A job with a
high score that breaks a hard rule is still hidden from the default view.

Two layers, never mixed up:
1. **Mechanical points** from the role family, stack, AI, work model, company, domain,
   recency, eligibility, and penalties for intermediaries and hard rules.
2. **The read verdict** (`fit-rubric.md`), which adds or removes a large block and gates
   `ok`. Without a read verdict a job can be sorted provisionally, but never reaches `ok`.

## 1. Points table

Every default can be changed by the candidate. The right column is the profile key that
overrides it; keys under `scoring:` use exactly the names shown (nested YAML).

| Component | Default | Overridden by |
|---|---|---|
| Role family | the family's `weight` (0–30) | `target.role_families[].weight` |
| Role, title matched no family | +6 | `scoring.role_unmatched` |
| Stack (read: from `stack`) | central +15 · accepted +10 · no 0 | `scoring.stack.{central,accepted,no}` |
| Stack (unread: keyword guess) | core +15 · similar +10 · adjacent +8 · none 0 | `scoring.stack.{core,similar,adjacent,none}` |
| Stack, per family | e.g. a customer-facing family where any stack is normal: none +8 | `scoring.stack_by_family.<family id>.<value>` |
| AI (read) | kind in `ai.accepted` +12 · other kinds 0 | `scoring.ai.accepted` |
| AI (unread: keyword guess) | core +12 · some +7 | `scoring.ai.{keyword_core,keyword_some}` |
| Work model | remote +18 · hybrid +10 · unknown +9 · onsite +3 | `work_model.points` |
| Work model exception | the exception's `points` (e.g. +15), with its condition shown on the row and its own floor | `work_model.exceptions[]` |
| Global company | +8 | `companies.global_bonus` |
| Company has a dossier | +7 | `scoring.company.dossier` |
| Preferred company | +5 | `scoring.company.prefer` (list: `companies.prefer`) |
| Domain match | deep +6 · other levels +3 | `scoring.domain.{deep,other}` (list: `domains`) |
| Recency | posted ≤14 days +4 · ≤30 days +2 | `scoring.recency` (list of `{days, points}`) |
| Eligibility | yes 0 · likely −4 · unclear −10 · no −40 | `scoring.eligibility.{yes,likely,unclear,no}` |
| Gig platform / AI-training gig | −15 | `scoring.gig` |
| Consultancy, strong brand | −8 | `companies.consultancies.strong_penalty` |
| Consultancy, other | −60 | `companies.consultancies.other_penalty` |
| Below the floor | −30 | `scoring.below_floor` (floors: `compensation.floors`) |
| Required language the candidate lacks | −60 | `scoring.lang_block` |
| Unread and no core stack in the text | −35 (provisional) | `scoring.unread_no_core_stack` |
| Verdict | strong +10 (+4 if it has gaps) · good 0 · weak −25 · no −60 · unread 0 | `scoring.fit.{strong,strong_with_gaps,good,weak,no,unread}` |
| Hybrid/onsite outside the metro area | −60 | `scoring.far` |
| Level below target | −40 | `scoring.level_low` |

Notes:
- **Domain match** counts when the analyst put the domain in `connects`, or (unread) when
  the text has at least 3 hits of the domain's `keywords`.
- **Keyword guesses** (unread only): stack `core` = a core term in the title, or ≥2
  mentions plus a framework of that ecosystem, or ≥4 mentions; `similar` = ≥1 mention;
  `adjacent` = an adjacent stack term; AI `core` = AI words in the title or ≥6 hits,
  `some` = ≥2. They exist only to order the queue before reading.
- **Recency** is relative to the **build date** (`--today`, default the day the build
  runs), never a date written in the code. `posted: null` gets no recency points.
- Sum, then clamp to 0..100. Order: score descending, then `posted` descending.
- Money: salary normalized to a monthly range (`hour × 160`, `year ÷ 12`, "k"/"mil"
  parsed), converted with `compensation.fx_to_usd` for comparison. A wrong parse of
  "k" once put two well-paid postings under the floor; `selftest.py` covers it.

## 2. Hard rules (flags)

Each hard rule sets a flag, applies its penalty and removes the job from `ok`. The radar
shows the flag on the row so the candidate can see why a job is down.

| Flag | Rule | Source |
|---|---|---|
| `below` | the **top** of the posted monthly range is under the floor for that currency. No range posted = not below (most postings state none) | `compensation.floors` |
| `far` | `work_model` is hybrid or onsite and no part of the location matches `location.metro_area`; a generic location ("Brazil", "LATAM", "Remote") is not far. A matching `work_model.exceptions` entry lifts it, with its own floor | `location`, `work_model.hybrid_onsite_only_in_metro` |
| `lang_block` | a language in the analyst's `languages_required` has profile level `none`. For read jobs only the analyst's reading counts, never a keyword ("Spanish" in a "nice to have" line once blocked jobs by mistake) | `languages` |
| `level_low` | the level is below `target.min_level`, unless the role family is in `target.level_exceptions`. Cut only plain lower-level titles: in a real run the first version of this rule hid 267 jobs, and 115 was right, because it caught tech leads, specialists, architects and developer-relations roles | `target.min_level`, `target.level_exceptions` |
| `gig` | company in `companies.gig_platforms`, or a talent pool / AI-training gig | `companies.gig_platforms`, `target.off_scope` |
| `consultancy` | 0 none · 1 strong brand · 2 other consultancy (2 breaks `ok`) | `companies.consultancies` |
| eligibility `no` | the posting does not hire where the candidate can work | `eligibility` |

Applied before scoring (the job leaves the radar, it is not just flagged):
- `open: false` from the analyst; titles matching `title_exclude_regex` or an
  `off_scope` family; companies in `companies.avoid`; ids in `overrides.drop`.

Not part of the score:
- `hold` (`companies.hold`): shown with its reason, never pushed into an application
  batch.
- `hist` (`companies.in_process`): shown with the stage; application batches skip it.

## 3. Fusing the fit into the job

The build reads every `data/fit/fit-NN.json` and, per job:
- takes `verdict`, `why`, `connects[:4]`, `gaps[:5]`, `requirements`, `level`, `ai`,
  `stack`, `eligible`, `languages_required`, `recommendation`;
- fills `work_model` and `salary` from the fit only when the collector left them empty
  or `unknown`;
- removes from `gaps` anything matching `profile.not_gaps`;
- re-applies `years_rules` as a safety net: a gap that names the skill with N years at or
  above `when_required` caps the verdict, and the gap text gains "(you have N)";
- applies `stack.no_core_rule` and `requires_core_stack` the same way (fit-rubric §4);
- finally applies `overrides.fit[id]` (verdict, why, gaps), which replaces everything
  above.

## 4. `ok`

```
ok = verdict in {strong, good}
     and eligible != "no"
     and not (below or far or lang_block or level_low or gig)
     and consultancy != 2
```
The radar's default view is `ok` jobs that the candidate has not discarded, ordered by
score. Counts to report on every run: collected → eligible → read → strong/good → `ok`.

## 5. `score_breakdown`

Every job carries the sum as text, in the order of the table, only non-zero terms, using
the family id and the flag names:

```
role staff +28 · stack central +15 · ai applied +12 · model remote +18 · global +8 · dossier +7 · domain payments +6 · recent +4 · fit strong +10 · eligible likely −4 = 104 → 100
```
The radar shows it as the tooltip of the score. If the candidate asks "why is this here?",
answer from the breakdown and the `why`, never from memory.

## 6. The candidate's overrides win

`overrides.json` (CONTRACT §7) is the candidate's word: `drop`, `patch`, `status`,
`notes`, `reasons`, `fit`. It is applied last, on every build, and nothing the agent
computes may undo it. Reasons:
- the candidate knows things the CV does not show (a skill used daily but never written
  down; in a real run an analyst rated a developer-experience posting low and the
  candidate raised it because of deep build and CI/CD work that the CV did not mention);
- the candidate knows things about companies (an insider contact, a reputation, an
  earlier process);
- a rule in the agent's head that contradicts the candidate is a bug in the profile, and
  is fixed there (§7), not argued.

## 7. Calibration: learn rules from the discards

The first ranked list is where most profile corrections appear. After each review:
1. Read `overrides.status` = `discarded`, `overrides.reasons`, and the fit overrides.
2. Group them by pattern: the same main stack, the same family in another stack, the
   same company type, the same distance, the same requirement. Three discards with one
   reason is a rule.
3. Propose each rule as a **profile change**, in one list, with the jobs it would have
   moved: add a stack to `not_primary`; set `requires_core_stack` on a family; add a
   consultancy; tighten `metro_area`; add a `years_rules` entry; add a `not_gaps` item;
   change a family `weight` or a `scoring` key.
4. Apply only what the candidate accepts; record it in `profile.yaml` with the date; then
   rebuild (and re-batch reads only if the rubric changed in a way that changes
   verdicts).
5. Treat analysts' `beyond_rubric` notes the same way: if several batches applied the same
   stricter judgment, ask the candidate and make it explicit, so every batch applies it.

Never change weights silently to make a job move. Every change has a candidate decision
behind it and shows up in the breakdown.
