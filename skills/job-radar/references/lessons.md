# Lessons from real runs

Rules learned from real job-search runs (several weeks of collection, ranking, company research and
applications for real candidates). Each lesson says what to do, the failure that produced it, and the
step where it applies. Short quotes are the mentor's original words in Portuguese.

Personal preferences of the candidates in those runs (their stack, salary floor, city, target companies)
are **not** rules. They appear here only as examples of profile fields; the rules are what generalizes.

Steps: `profile` · `collect` · `analyse` · `score` · `radar` · `companies` · `applications`.

---

## 1. Method & ranking

**L01. Never rank by keyword. Every job that can reach the top is read in full against the CV before the radar is published, and every score shows its breakdown plus why / connects / gaps.**
Why: in a real run, keyword scoring put a job with none of the candidate's core stack and an unrelated forward-deployed job at the top; the candidate could not tell why either was there.
Applies in: analyse, score

**L02. Judge requirement by requirement against the CV: each requirement is met, partly met or missing. Do not underrate or overrate.**
Why: an analyst rated a demanding role without checking its requirements; the candidate had to ask whether the posting had been read at all.
Applies in: analyse

**L03. Without the core stack, a job is `no` unless the posting shows another real, explicit connection from the profile's `connections` list. Name the connection in `connects`.**
Why: a job with nothing of the core stack was ranked high because of generic overlap.
Applies in: analyse, score

**L04. A main stack in `stack.not_primary` is a hard no, applied deterministically at build time, even if the analyst said `good` and even at a famous company. Prestige never raises fit.**
Why: a job centred on a stack the candidate does not work in was rated `good` by an analyst and sat in the shortlist until the candidate vetoed it.
Applies in: score

**L05. A language the posting *requires* and the candidate lacks is a hard exclusion; "preferred", "nice to have" or "X or Y" never excludes.**
Why: a job that required a language the candidate does not speak was listed; the first fix then over-corrected and dropped a job where that language was only preferred.
Applies in: analyse, score

**L06. Separate preference from elimination. Work model, company tier and role family are points; only the hard rules the candidate declared cut a job.**
Why: the candidate asked to deprioritise hybrid-only companies, not to remove them; treating it as a cut would have hidden good options.
Applies in: profile, score

**L07. Onsite or hybrid outside the candidate's accepted metro area is a hard cut (hidden), not a verdict downgrade.**
Why: hybrid jobs in other cities were shown as "weak" instead of removed; the candidate rejected them outright.
Applies in: score

**L08. Salary floor is per currency and monthly; a job is `below` only when the top of the posted range is under the floor. Unknown salary never cuts.**
Why: floors stated in two currencies had to be compared against ranges posted monthly, yearly and hourly; treating a missing range as "below" would have dropped most of the market.
Applies in: profile, score

**L09. Support conditional exceptions (company list + role family + own floor + condition) and show the condition on the job row.**
Why: the candidate accepted a work model only for a few companies in one role family above a higher floor and only if the company valued public speaking; a boolean flag could not express it.
Applies in: profile, score

**L10. Split broad themes into accepted and rejected subtypes (for AI: applied / ML platform / models / data). Only accepted subtypes count as a connection.**
Why: model-training and data-heavy AI jobs ranked as matches for a candidate who builds applied AI products.
Applies in: profile, analyse

**L11. When a posting requires more years in a skill than the candidate has, cap the verdict by a ladder from `years_rules` (one step short = at most `good`, more = `weak`).**
Why: a candidate with about one year in a skill got `strong` on postings that demanded several years of it.
Applies in: analyse

**L12. Requirements the candidate declared irrelevant (`not_gaps`) never appear as gaps; skills the candidate declared but the CV does not show (`hidden_from_cv`) count as present and become a CV suggestion.**
Why: a degree requirement was listed as a gap after the candidate said it did not matter; a developer-experience job was rated weak on skills the candidate masters but had left off the CV.
Applies in: profile, analyse

**L13. Apply family × stack cross rules: advocacy, DevRel and DevEx roles score only when centred on the candidate's core stack or a topic they master.**
Why: the candidate discarded several advocacy roles in unrelated stacks that had scored well on role weight alone.
Applies in: score

**L14. Hide levels below `min_level`, but keep the families in `level_exceptions` (tech lead, architect, specialist, DevRel, forward-deployed) even when the posting says "senior".**
Why: dropping every "senior" posting would have removed lead and architect roles the candidate wanted; keeping them all flooded the radar with roles below target.
Applies in: score

**L15. Consultancies have two tiers (strong brand = small penalty, others = out); gig and AI-training platforms are out by default.**
Why: staffing consultancies and annotation gigs filled the middle of the ranking until the candidate drew the line at strong-brand consultancies.
Applies in: score, companies

**L16. Analysts must report anything stricter than the rubric they applied (`beyond_rubric`), and the radar shows it.**
Why: re-reading agents silently downgraded jobs on a rule the candidate had not stated; the stricter judgement was only discovered by auditing.
Applies in: analyse, radar

**L17. A posting that could not be read is `unread` with a reason, never a guessed verdict and never at the top.**
Why: some two dozen postings (almost all from one board) would not open; guessing their fit would have mixed noise into the shortlist.
Applies in: analyse, score

**L18. The candidate's decisions in `overrides.json` always win; read the pattern of their discards and turn it into a rule.**
Why: three manual discards of the same kind pointed to a missing family × stack rule (L13) that the agent had not seen.
Applies in: score, radar

---

## 2. Profile & data

**L19. Search every material you have (notes, CV, LinkedIn, git remotes, previous runs, application history) before asking the candidate anything.**
Why: the agent asked for the candidate's GitHub, city and time zone, all of which were already in the material; the candidate pointed out the material already had it.
Applies in: profile, applications

**L20. Never infer personal facts. City is not deduced from a phone area code or a school; residency is not taken from an old portal profile.**
Why: a city inferred from an area code and a school went into the rubric and the analyst briefs and stayed wrong for weeks.
Applies in: profile

**L21. Ask what is missing once, at the start, in a single list of short questions (in pairs, with options a/b/c). Residual doubts go to a pending file, never to blocking prompts mid-flow.**
Why: questions trickled in during form filling and stalled the batch.
Applies in: profile

**L22. Keep three compensation numbers distinct: the floor (filter), the ask range (forms, in several formats: range, single number, other currency, yearly) and the current package (only when asked).**
Why: with only one number on file, a form got the current salary instead of the ask and anchored low.
Applies in: profile, applications

**L23. Record depth, not just presence: domain level (deep / some / knowledge only), years per key skill, and skill distance (used it / operated it / knows it / wants to learn).**
Why: the candidate had deep experience in one part of a domain and only reading knowledge of another; without levels, analysts rated both as strong.
Applies in: profile, analyse

**L24. Propose adjacent titles for each role family and get them approved before collecting.**
Why: synonyms of a target role (forward-deployed, applied AI, AI deployment, agent engineer) were missing until the candidate asked for them, so a whole slice of the market was not collected.
Applies in: profile, collect

**L25. Record the candidate's differentiating asset and culture conditions (for example: support for public speaking) and turn them into company-research and interview questions.**
Why: the candidate wanted roles that use their public profile; the condition decided between otherwise equal offers but was nowhere in the data.
Applies in: profile, companies

**L26. Calibrate to the candidate's own level and goals, never to the mentor's.**
Why: a mentee's profile was being compared to a specialist profile far above their level.
Applies in: profile, analyse

**L27. Only claim skills and numbers that have evidence; mark anything inflated. Career-length numbers carry a base year, and when sources diverge, decide which one to update.**
Why: a CV and spoken answers disagreed on years of experience, and repetition was turning an unchecked number into "fact".
Applies in: profile, applications

**L28. Keep private data in a private tier: contact, documents, current pay, demographics. Demographic data only if the candidate declared it, never inferred, never in shareable files.**
Why: diversity answers and current pay were needed for forms but must not travel to subagents or shared notes.
Applies in: profile, applications

**L29. The CV headline and title are the candidate's decision; CV changes are a separate, versioned task that never overwrites the original.**
Why: a CV adjustment was requested mid-run; the agent proposes, the candidate decides, and the old version had to stay available.
Applies in: profile

---

## 3. Sources & collection

**L30. Collect from company ATS JSON first, then a free local scraper (nothing that depends on paid credits); use web search only for discovery. The search quota is per session and shared with every subagent: budget about a dozen searches per agent and never route around it with other engines or proxies.**
Why: about ten agents exhausted a shared quota of 200 searches in roughly an hour and left most company dossiers shallow; a freemium crawler was proposed and rejected.
Applies in: collect, companies

**L31. Sweep many sources (ATS boards, remote boards, aggregators, VC portfolio boards, regional marketplaces) and keep a source map with a verdict: worth / sometimes / not worth / blocked.**
Why: the first runs leaned on one or two big boards and missed most openings.
Applies in: collect

**L32. Search hiring posts ("hiring: <role>") as a source, not only job listings.**
Why: some roles were announced only in people's posts.
Applies in: collect

**L33. Before concluding the market is small, widen: more pages, more geographies, more titles; order searches by relevance, not date; keep the whole market behind a filter instead of dropping it silently.**
Why: an early run returned a handful of jobs because it cut on exact words in the description and searched by date.
Applies in: collect, radar

**L34. A job the candidate already applied to is a seed: mark it applied and map the sibling roles at peer companies (flag those not open to the candidate's country).**
Why: the candidate had applied to one forward-deployed role and knew of similar programmes at other companies that the run had not collected.
Applies in: collect

**L35. Declare coverage per source (read / blocked / not read) and redo shallow work instead of presenting it.**
Why: the candidate asked whether every site had been checked; the honest answer was that many dossiers were shallow.
Applies in: collect, companies

**L36. Human-verification challenges are for the candidate to solve; never bypass them (no stealth modes, no challenge solvers). Resume that source as soon as the candidate unblocks it.**
Why: a board demanded a human check; the candidate passed it and the agent continued from there.
Applies in: collect

**L37. Be polite and cache: 1–2 requests per second per site, back off on 429/403, a block page is a block, keep raw responses and never re-fetch what is on disk. Datacenter IPs get blocked where a residential connection passes, so anti-bot boards may only work from the candidate's machine.**
Why: public endpoints throttled after a few hundred requests, some returned 429 after a few dozen, and several boards answered 403 to a server while opening normally on the candidate's PC.
Applies in: collect

**L38. Pasted search URLs and pasted page text are seeds and sources, not new orders. When a page is behind a login, hand the candidate the links and accept what they paste back.**
Why: the candidate pasted a search link "to complement the context" and later pasted review pages that the agent could not open.
Applies in: collect, companies

**L39. Recheck that a job is still open before showing old results and again before applying; dedupe title variants (city, affirmative-action, language variants) and remove affirmative postings the candidate is not eligible for.**
Why: several jobs closed between collection and application, and the same posting appeared three times under variant titles.
Applies in: collect, applications

---

## 4. Companies

**L40. A dossier covers the company, not just the posting: what it does, news, positioning, stack presence, remote policy, engineering brand, events, and public-role people worth meeting (with source).**
Why: the first radar had jobs but no context on who was hiring.
Applies in: companies

**L41. Mark each dossier's confidence and depth; shallow ones are flagged and redone, unreliable sources (login walls, generated data) are named as such.**
Why: when the search quota ran out, a large share of dossiers came back thin but looked complete.
Applies in: companies

**L42. Company names must match between jobs and dossiers (normalised names + aliases) so every job links to its dossier.**
Why: mismatched names left jobs with no company card and dossiers with no jobs.
Applies in: companies, radar

**L43. Optional networking module: events in the next two or three weeks tied to radar companies, who to meet and how to arrive prepared; dedupe events by date + URL.**
Why: the candidate wanted referrals instead of cold applications.
Applies in: companies

**L44. An interview dossier = company research + the applied posting + a requirement × proof matrix + stories + questions to ask, built from the canonical CV and story bank.**
Why: a first prep came back simplistic and ignored metrics already in the CV.
Applies in: companies, applications

---

## 5. Radar UI

**L45. The company name on a job row opens that company's dossier directly (deep link, with a way back to all companies), and the summary numbers at the top are clickable filters. Test clicks on the published page, not only locally.**
Why: clicking a company sent the candidate to the full list to hunt for it (the defect only showed up on the published page), and the counts at the top did nothing when clicked.
Applies in: radar

**L46. Never show internal agent notes on the radar. A job that was not read shows a clear `unread` status and reason.**
Why: a note like "page not read, another agent covers it" leaked onto a top-ranked job.
Applies in: radar, analyse

**L47. Browser state does not come back to the agent: the radar exports status / notes / reasons in the `overrides.json` shape, and `overrides.json` is the source of truth. Refer to jobs by `id`, never by position.**
Why: statuses saved in the page could not be read back, and positions changed on every rebuild.
Applies in: radar

**L48. Validate before publishing (JS parses, JSON loads, counts, no duplicate ids, filters simulated), republish at the same link with a version label, and publish a partial radar early.**
Why: a broken filter reached the candidate once; long silent runs frustrated them more than an early partial would have.
Applies in: radar

---

## 6. Applications & forms

**L49. Fixed division of labour, stated upfront: the agent never types government ID numbers or passwords, creates accounts, enters verification codes, solves captchas or signs legal attestations, even under a direct order. It opens the tabs and leaves the cursor in the field.**
Why: the candidate repeatedly ordered the agent to type a document number and got angry because the refusal came late, mid-batch, without warning.
Applies in: applications

**L50. Send what does not depend on the candidate, leave open (and listed) what does, record the state of every tab in the pending file, and keep working on other tabs while one waits. Confirm ambiguous destructive actions (discard, close) by URL or id.**
Why: tabs waiting for the candidate blocked the whole batch, a form left open lost its state with no record of what happened, and "discard this one" was applied to the wrong tab.
Applies in: applications, radar

**L51. Deliver decided answers, never drafts with "missing:" or "candidate answers here". Close gaps by searching the CV, story bank and transcripts.**
Why: the agent returned forms for approval full of placeholders.
Applies in: applications

**L52. Open answers: one real story each, only numbers from sources (drop numbers that diverge between sources), honest about gaps, a "Source:" line, and the candidate's portfolio link in free-text "about you" fields.**
Why: an early pitch had bracketed placeholders and numbers that were not in the CV the recruiter already had.
Applies in: applications

**L53. A compensation field takes the ask. Current pay only when explicitly asked, never alone, with the full package; warn before submitting a numeric current-salary field.**
Why: a "monthly compensation" field was filled with the current salary only and anchored the candidate low.
Applies in: applications

**L54. Never guess and never trust stale data on a form: do not answer "no" by guess to "are you a customer / user of our product?" (look it up, or leave it to the candidate under "my choices to check"), and fix on the spot any old ATS-profile data that contradicts the current profile.**
Why: the agent answered "no" on a form when the candidate was in fact a customer, and an old portal profile declaring residency in another country was submitted unchecked.
Applies in: profile, applications

**L55. Consent: mandatory privacy consent required to apply = yes (when the candidate authorised it); marketing, newsletters and sharing with third parties = no.**
Why: forms mixed required consent with optional opt-ins; ticking everything shares the candidate's data, ticking nothing blocks the application.
Applies in: applications

**L56. Apply in batches in ranking order, skipping applied, discarded, in-process and held companies; check prior processes at that company and confirm the job is open first. Never chase or resend a held application.**
Why: the candidate held one application because of an insider contact and did not want it pushed; another company had already closed a previous process.
Applies in: applications

**L57. Know the ATS traps before filling (Enter on an empty select submits, shadow-DOM inputs, forms that expire, irreversible submits, masked salary inputs) and, when an application stalls, say at once which field or error blocked it.**
Why: an Enter on a select with no options triggered validation and the candidate had to ask what had gone wrong.
Applies in: applications

**L58. Every application keeps a reminder line (what the company does, role, date, source, posting copy or link), and the tracker answers "did I apply?" with evidence (confirmation email or status).**
Why: the candidate had interviews with companies they no longer remembered and could not tell whether one form had been submitted.
Applies in: applications

**L59. Messages to recruiters or hiring teams are drafts the candidate sends; cite the real contact and where you met.**
Why: the candidate asked for the message text instead of a form fill, naming the people and the event where they had met.
Applies in: applications

**L60. Interview prep pages include the company link and the applied posting, are written in the interview's language, absorb whatever the candidate says in chat, and get saved in the candidate's notes with an index.**
Why: a prep page missed the company link and the posting, mixed languages, and was not saved.
Applies in: applications

---

## 7. Working with the candidate

**L61. Parallelise from the start (subagents per source and per batch); the main session orchestrates and merges.**
Why: the candidate complained repeatedly that sequential work was too slow.
Applies in: collect, analyse, companies

**L62. Every run ends with a handoff (method, sources, filters, pending items) and every new run starts by reading it and rechecking old jobs.**
Why: a new session had to rediscover what had been done.
Applies in: all steps

**L63. A pasted message without an instruction is context, not an order; a company the recruiter did not name is a hypothesis, never a fact.**
Why: the agent started filling a form from a pasted recruiter message.
Applies in: applications

**L64. Act as an advisor who resolves: install the tooling, fix the blocker, respect the asked scope, and return a consolidated result with actions (what / why / how), not a narrative of what went wrong. Judge interviews by the stage's goal, not by small differences in numbers.**
Why: the candidate wanted outcomes, not tasks handed back, and an interview evaluation docked points over details that did not matter.
Applies in: all steps

**L65. Material meant for recruiters has a generic version (no internal product or client names), and nothing published may expose a mentee who is job hunting.**
Why: a presentation had to be shared with recruiters, and a public clip would have harmed a mentee during their search.
Applies in: applications

---

## 8. Environment limits

**L66. Subagents do not use the candidate's browser, do not submit forms, do not run in the background, write partial files every few items and validate their JSON before returning.**
Why: background subagents died on return and lost their work; the main session owned the browser.
Applies in: collect, analyse, companies

**L67. Reading session cookies is denied, so the logged-in LinkedIn API is out; the public guest API throttles after a few hundred postings, ignores the work-type filter and gives no external apply link. Blank LinkedIn detail pages are a rendering bug, never "empty".**
Why: an empty skills page led to the wrong conclusion that a profile had no skills.
Applies in: collect, profile

**L68. Browser-tool JS output is truncated (about 1.5k characters) and filtered when it contains query strings; closing a tab inside a batch breaks the following steps; a password-manager popup can block clicks temporarily.**
Why: extraction scripts returned "[BLOCKED…]" and a batch failed after a tab was closed mid-sequence.
Applies in: collect, applications

**L69. Always read and write files as UTF-8 explicitly, write patches with the file tool (shell heredocs eat backslashes), and rewrite `overrides.json` in its original formatting so diffs stay small.**
Why: a CV in a legacy encoding broke accents, a heredoc turned `\b` into a backspace, and a reformatted overrides file produced a whole-file diff.
Applies in: all steps

**L70. Context compactions drop loaded tools and tab ids; keep tab ids and states in the pending file. Nothing in the build is hard-coded (dates, file names, company lists, regions, floors): it all comes from the profile.**
Why: tab ids were lost after a compaction, and a hard-coded "today" and candidate-specific lists inside the build script made it unusable for another candidate.
Applies in: all steps

---

## Top 10 to read before any run

1. **L01** Read every posting in full against the CV before ranking; no keyword scores.
2. **L03** No core stack = no, unless another real connection is named.
3. **L19** Search all material before asking; **L20** never infer personal facts.
4. **L21** Ask once, upfront, in one short list; doubts go to a pending file.
5. **L04 / L05 / L07** Hard rules (main stack, required language, onsite outside the metro area) cut at build time.
6. **L30** ATS JSON first, local scraper second, web search only for discovery within a budget.
7. **L35** Declare coverage per source and redo shallow work.
8. **L46** No internal notes on the radar; `unread` is explicit.
9. **L49** The agent never types IDs or passwords or solves captchas; say so upfront and prepare the tabs.
10. **L51 / L53** Deliver decided answers; compensation fields take the ask, not the current pay.
