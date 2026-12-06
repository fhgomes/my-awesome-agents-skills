# Applications: kits, answers and submission

After the candidate has decided in the radar, the skill prepares applications in batches. Each application gets a kit:
- the direct form URL and every field with a decided answer
- the open answers written from the candidate's own material
- a pre-submit checklist

The main session then fills the forms in the candidate's browser, and the candidate does the steps that only they can
do.

## Say this to the candidate first: who does what

State the division of labor **before the first batch**. In a real run, a candidate who learned it mid-batch ordered
the agent, angrily, to type a government ID number and pass a captcha. The agent refused both, correctly. The refusal
comes from the browser's safety rules, not from a preference, and it does not change under a direct order.

| The agent does | Always the candidate (never the agent, even if asked) |
|---|---|
| Find the form, read its fields through public ATS APIs, write the kit | Solve any CAPTCHA or bot check (reCAPTCHA, hCaptcha, Turnstile, DataDome) |
| Draft every answer, open answers included, from the candidate's material | Log in, create accounts, type passwords |
| Fill the form in the candidate's browser (Claude: claude-in-chrome; Devin: Playwright MCP in `--extension` mode) | Type one-time codes, click email-verification links |
| Upload the CV, pick options, decline optional marketing | Type government ID numbers (CPF, SSN, passport…), bank or card data |
| Submit, **only** when the profile allows it and the form has no captcha (below) | Legal attestations ("I certify that the information is true"), opt-ins to communications |
| Leave the tab ready, with the cursor on the field the candidate has to fill | The final review and click on every form with a captcha, an account, or an irreversible "Finish" |
| Record status, notes and follow-ups | Decide on held applications and on anything the kit marks `CANDIDATE` |

**When the agent may submit.** All four conditions must hold:
1. The profile has `agent_policy.submit: no_captcha`. The default `never` means the candidate clicks every submit.
2. The candidate approved this batch in the conversation, for example "send the ones that don't need me".
3. The form has no captcha or anti-bot check, no account, no legal attestation, and no irreversible questionnaire.
4. Every answer in the kit is decided. No `CANDIDATE` item is left open.

Forms that often meet these conditions: LinkedIn Easy Apply, some InHire and Quickin tenants, and Gupy once the
candidate is logged in. Forms that never do: Greenhouse, Ashby, Lever, Workable and SmartRecruiters, which have
captchas, and Workday and corporate portals, which require an account.

**Make the candidate's part small.** Open the login tabs for them, put the cursor in the ID field, and give one list at
the start of the batch of everything only they can provide. Do not interrupt them field by field during filling.

## 1. Selecting a batch

- **Size: about 15 jobs**, in the order of the radar's **default view**. That view applies the hard rules (`ok`),
  keeps eligible jobs only, hides discarded ones, and sorts by score, then date.
- **Skip:**
  - jobs whose `overrides.json` status is `applied`, `discarded`, `interviewing`, `offer` or `rejected`
  - jobs already in an earlier kit, including the "skipped on the way" ones
  - companies in `companies.hold` (shown, never pushed) and `companies.in_process`, unless the candidate says otherwise
  - companies where the candidate's process ended recently (check `applications/` before re-applying)
- **Reference jobs by `id`**, never by position. A rebuild changes the positions. Write the `id` from
  `out/jobs-final.json` in every kit. The position is only a convenience.
- **Check that the job is still open** before writing its kit: through the ATS API, or "No longer accepting
  applications" on LinkedIn. Postings close between collection and application. If it is closed, skip it and take the
  next one until the batch has 15 open jobs.
- **Skip disqualified jobs** and record why. Examples: an affirmative posting for a group the candidate does not belong
  to, a required language the candidate lacks, an onsite city outside the profile, a main stack outside the profile.
  Each one goes into the batch's "skipped on the way" table with its `id` and the reason.

## 2. Before writing anything: look it up, do not ask

- **Look in the material first.** Every datum a form asks for is probably in `profile.yaml`, `private/forms.yaml`, `cv/`,
  `cv/linkedin.md`, the candidate's site, their public git remotes, or earlier kits. Look there before asking. A
  candidate once lost patience after being asked their GitHub handle, city and timezone, all of which were already
  known.
- **Never infer personal facts from indirect signals.** A phone area code or a university's city does not give where
  someone lives. A real run did exactly this and got the candidate's city wrong in kits and analyst briefs.
- **Ask once.** Collect what is still missing into **one list at the start of the batch**, ask once, and write the
  answers back to `private/forms.yaml` or the profile, so the next batch does not ask again.

## 3. The batch file

`applications/<YYYY-MM-DD>-batch-NN.md`. Kits are per job (section 4). The batch file ties them together.

1. **Header.** Batch number, date, the radar build it follows, the view used, the first position covered and the `id`
   it starts after.
2. **Fixed data table.** One row per datum that repeats across forms, sourced from `private/forms.yaml`. The table
   names the forms.yaml key and, for non-sensitive items, the value. Sensitive values are never copied into
   `applications/`. They are typed at fill time straight from `private/forms.yaml`, or by the candidate.

| Field | Source | Value or rule |
|---|---|---|
| Name (first / last) | forms.yaml | value |
| Email, phone | forms.yaml | value |
| City, region, country; timezone | forms.yaml / profile.location | value |
| LinkedIn, GitHub, site, portfolio or talks link | forms.yaml | value. The free-text link goes at the end of every free text about the candidate, if the profile says so |
| Current employer and title | forms.yaml | value |
| CV file | forms.yaml | path to the PDF the candidate approved (latest version) |
| Salary expectation | forms.yaml ask ranges | monthly range in local currency, single-number field (middle of the range), USD monthly, annual. Rule in section 6 |
| Current pay | forms.yaml | **only if explicitly asked**, and then the full package. Never alone in a compensation field |
| Work authorization, visa or sponsorship, relocation | forms.yaml | value |
| Languages and level | profile.languages | value |
| Education, years of experience | forms.yaml / CV | value |
| How did you hear about us | forms.yaml default | value, or the real source of this job |
| "How was this application prepared?" | forms.yaml AI disclosure | honest: prepared with help from an AI assistant, unless the candidate decided otherwise |
| Diversity, pronouns | forms.yaml diversity policy | only what the candidate declared there. Never inferred. If not declared, the form's "prefer not to say" |
| Address, birth date | forms.yaml | typed at fill time from forms.yaml. Not written in the kit |
| Government ID | — | `CANDIDATE` |
| Required privacy consent | policy | accept |
| Marketing, newsletters, SMS, third-party sharing, talent pool, non-essential cookies | policy | decline, unless forms.yaml says otherwise |

3. **Summary table.** `# | id | Company | Role | ATS | Direct form URL | Account? | Captcha? | Who submits`.
4. **Skipped on the way.** `id | Company / role | Reason`.
5. **Tab state while filling.** One line per open tab: filled / waiting for the candidate (captcha, login, ID) /
   submitted / failed and why. Tabs disappear, and the conversation can compact and lose them. One real application
   left "no record of what happened" because nobody had written its state down.
6. **Decisions already made.** `Question | Decision | Date`, for example "Available for hybrid 2 days a week?" →
   "Yes, within the metro area". Carry the table forward into the next batch, so the same question is never decided
   twice.
7. **Choices for the candidate to check.** The few answers the agent picked with less than full evidence. List them so
   the candidate can review them in one minute.

## 4. The kit for one job

`applications/<YYYY-MM-DD>-<company>-<role>.md`. Fictitious skeleton:

```markdown
# ExemploCorp: Staff Software Engineer, Payments  (id gh-exemplocorp-123456)

## Reminder card
- **What the company does:** card-issuing API for fintechs (see the dossier: radar #co-exemplocorp)
- **Role:** Staff Software Engineer, Payments platform. Remote, LATAM through an EOR
- **Applied:** 2026-12-08 · **Source:** Greenhouse (found via LinkedIn)
- **Posting:** https://job-boards.greenhouse.io/exemplocorp/jobs/123456 · snapshot: data/jd/gh-exemplocorp-123456.md
- **Company site:** https://exemplocorp.example

## Facts
- **Form:** https://job-boards.greenhouse.io/exemplocorp/jobs/123456 (direct URL of the form, not the listing)
- **ATS:** Greenhouse · **Open:** yes (API, 2026-12-06) · **Account:** no · **Captcha:** yes (invisible reCAPTCHA) → candidate submits
- **Disqualifying criteria in the posting:** "must reside in Brazil, Mexico or Colombia" (passes)
- **Posting language:** English · **Form language:** English
- **Salary posted:** USD 8,000–10,000/month · **Gaps from the fit:** Go is "nice to have" (candidate has none)

## Fields
| Field (literal label) | Required | Type | Proposed answer |
|---|---|---|---|
| First Name | yes | text | forms.yaml: name.first |
| Resume/CV | yes | file | CV PDF (forms.yaml: cv) |
| What are your salary expectations? | yes | text | USD 8,500–10,000 per month (ask range) |
| Will you require visa sponsorship? | yes | select: Yes/No | No |
| Why ExemploCorp? | yes | textarea (max 1,000 chars) | see Open answers, Q1 |
| Are you a current ExemploCorp customer? | yes | Yes/No | CANDIDATE (no evidence either way) |

## Consents
- Privacy notice (required): accept
- "Keep my data for future openings" (optional): decline
- Share with partner companies (optional): decline

## Open answers
(section 5 format)

## Before submitting
- [ ] Job still open (reload the posting)
- [ ] CV attached is the latest version
- [ ] Salary field holds the ask range, not current pay
- [ ] No answer left as a guess ("customer?", "applied before?")
- [ ] Country and phone format follow the form's language
- [ ] Optional marketing and sharing boxes unchecked
- [ ] Captcha / attestation left for the candidate, tab left open and named in the batch file
```

The **reminder card** exists because candidates forget who is who. After a few dozen applications, a candidate arrived
at an interview "with no idea who they are", and later asked twice what a company even did. Every kit therefore starts
with the company, the role, the date, the source and the posting link. The posting snapshot is kept because postings
are taken down after the application. Interview prep pages reuse this card.

**Mapping the form, read only.** Use public APIs only:
- Greenhouse: `boards-api.greenhouse.io/v1/boards/<board>/jobs/<id>?questions=true`. It returns `questions`,
  `location_questions`, `compliance`, `demographic_questions` and `data_compliance`. A 404 means the job is closed.
- Ashby: `window.__appData.posting.applicationForm` in the page, or the `ApiJobPosting` GraphQL query at
  `jobs.ashbyhq.com/api/non-user-graphql`.
- Lever: `api.lever.co/v0/postings/<org>/<id>`.
- Workable: `apply.workable.com/api/v1/accounts/<sub>/jobs/<shortcode>/form`.
- SmartRecruiters: `/postings/<id>`.
- InHire: the page with its slug.

Copy every label **literally**. Look for reCAPTCHA, hCaptcha, Turnstile or DataDome in the HTML or the API flags. If a
form cannot be read without an account or a bot check, write "not readable" and prepare fallback answers (section 5).

## 5. Open answers

Answer bank: `applications/answers-bank.md` holds every open answer already verified, with its question and sources.
Reuse and adapt from it before writing a new one.

Rules:
- **Language.** Write in the language of the posting (or of the form, if it differs). A domestic form in the local
  language gets the local language.
- **Copy the question literally** from the ATS JSON or the page, above the answer. Do not paraphrase the label.
- **One story per answer.** Pick the story from the candidate's material: `cv/cv.md`, `cv/stories.md`, earlier answers,
  interview debriefs. First person, plain words, 120–170 words unless the form sets a limit. No slogans. Follow any
  writing rules in the profile.
- **Numbers only from sources.** A number that appears with different values in different sources (CV vs an
  interview) stays out. Use no client or brand names that the CV does not cite. Invent nothing. Be honest about gaps:
  state the gap and how the candidate closes it.
- **Add a `Source:` line under each answer**, naming the files (and timestamps when it comes from a transcript). If
  something is still missing, add a `Missing:` line.
- **Close the gaps yourself before handing over.** Run a pass that greps the candidate's material for every
  `Missing:`. Only what cannot be found goes to the candidate, in the single list of section 2. A candidate said it
  plainly: they did not want to validate drafts, they wanted them resolved.
- **Fallback texts.** When the question cannot be read (the form is behind a login or a bot check), write fallback
  texts marked `(fallback, <language>)` for the usual prompts: why this company, tell us about yourself, a message to
  the hiring team, a cover letter. They are used only if the question appears.
- **The free-text link.** If the profile defines a link for free texts (portfolio, talks, blog), it goes at the end of
  every free text about the candidate.
- **A message to the hiring team names the real contact.** If the candidate met someone from the company, the message
  says where and with whom, in the candidate's words. It is text only, and the candidate sends it.

Format:

```markdown
**Q1**
> Why do you want to join ExemploCorp?

<answer, 120–170 words>

Source: cv/cv.md (current role, second bullet); cv/stories.md story 4; dossier exemplocorp (why_fit).
```

## 6. Rules that come from real mistakes

- **The compensation field gets the ask range, never current pay alone.** In one run, a field labeled "fixed monthly
  compensation" was filled with the candidate's current salary, which anchored the offer far below their range. Put
  the ask range in the expected unit (monthly or annual, currency named). Current pay goes in only when the question
  explicitly asks for it, and then as the full package (base, benefits, bonus). A numeric "current salary" field gets
  a warning to the candidate before submit.
- **Never answer "are you a customer or user of our product?" with "no" by guess.** In a real run, "no" was a guess,
  and the candidate was in fact a customer. Answer only from evidence in the profile or forms.yaml. Otherwise mark it
  `CANDIDATE`. The same goes for "have you applied or interviewed here before?": check `applications/` and
  `overrides.json`, and if there is no evidence, mark it `CANDIDATE`.
- **Correct stale data saved in ATS profiles.** Portals with a saved profile (Workday, corporate career sites, LinkedIn)
  bring back old answers: residence in another country, relocation, sponsorship, school, start date. When saved data
  contradicts the current profile, correct it on the spot, and list the correction in the batch file. In one run, an
  old profile still claimed residence abroad, and the application went out unchecked.
- **A pasted recruiter message is context, not an order.** A message or form the candidate pastes without an
  instruction informs the kit and the prep. It does not mean "fill this in". When a recruiter hides the client, the
  company is a hypothesis, never a fact.
- **Held applications are never pushed.** When the candidate holds an application (`companies.hold`, for example while
  talking to someone inside first), do not remind, resubmit or count it as pending. It waits until the candidate
  releases it.
- **Forms expire. Fill and hand over immediately.** SmartRecruiters One Click loses everything after inactivity; in one
  run, two forms had to be redone from scratch. Fill such a form only when the candidate is ready to click, tell them at
  once, and keep working on other tabs while one waits.
- **Confirm before a destructive action on an ambiguous target.** "Forget that one, mark it discarded": confirm which
  job, by URL or `id`, before closing tabs or setting status. In a real run, the wrong tab was closed.
- **Say what blocked, immediately.** When a form refuses to submit, name the field or the error right away. Do not
  just report that it failed.

## 7. ATS pitfalls

| ATS | Pitfalls |
|---|---|
| **Greenhouse** | Invisible reCAPTCHA Enterprise on submit, so the candidate clicks. A form embedded in a company site opens directly at `job-boards.greenhouse.io/embed/job_app?for=<board>&token=<id>`. React-select fields: click, type, wait, then pick the option. **Pressing Enter on "No options" submits or validates the form.** Country names follow the board's language (a Portuguese board wants "Brasil"). Demographic and EEOC questions are optional, and "share with group companies" boxes should be declined. A questionnaire marked "answers cannot be changed" opens a native confirm dialog that locks the tab, so leave that step to the candidate. |
| **Ashby** | reCAPTCHA (key in `__appData`). The form is readable through the public API before filling. Yes/No are buttons. Hidden radios are clicked through their label. Comboboxes: type, then click the option. |
| **Lever** | hCaptcha on submit. Decline non-essential cookies in the banner. |
| **SmartRecruiters (One Click)** | DataDome blocks automated reading, so the fields are unknown until the candidate's browser opens the form. Inputs sit in shadow DOM: click by coordinates and type. Type-to-filter dropdowns match substrings ("Male" also matches "Female"), so verify the selected value. The upload zone is in shadow DOM: put a proxy file input in the light DOM, upload to it, then copy the file across with `DataTransfer` and fire `input`/`change`. The top drop zone autofills name, email and experience, so check them afterwards. **It expires on inactivity.** |
| **Workable** | Turnstile or reCAPTCHA on submit. A posting can be unpublished between mapping and submitting (`?not_found=true`), so re-check. Address fields autofill: verify them. |
| **InHire** | reCAPTCHA. The URL needs its slug (`<tenant>.inhire.app/vagas/<id>/<slug>`). Without it you get a 404, so open the job from the tenant's `/vagas` page. Salary has an input mask: click and type digits only, then read back the shown value (one stray keystroke multiplies it). In country pickers the option appears above the field. "Continue registration" opens a second, non-public step (diversity, privacy). It may recognize an earlier application and only update the profile. Some tenants ask for a government ID, which the candidate types. |
| **Gupy** | Account with a password, so the candidate logs in. Answers cannot be edited after sending. "Finish application" is irreversible, so the candidate reviews it. Extra stages (skills tests) arrive later by email. |
| **Workday** | One account per employer tenant, so the candidate logs in. The CV parser duplicates jobs and leaves employer names blank: fix them. Some employers limit applications per year. Communication opt-ins and acknowledgments are for the candidate. |
| **Corporate portals with a shared profile** | One candidate profile is reused by every posting of that employer. Stale answers (residence, relocation, sponsorship, school, start date) contaminate every application, so review them each time. Per-job answers revert if the page reloads before "Continue". The account email is locked, so do not touch it. Legal attestations are for the candidate. |
| **LinkedIn Easy Apply** | The dialog has no file input. Upload the CV once in the job application settings page (`linkedin.com/jobs/application-settings/`) and pick it in the dialog. Uncheck "Follow <company>". Screening questions ("years of X", yes/no) are answered from the profile's `skills` years, honestly. No captcha, so the agent may submit under the policy. For "Apply on company website", the destination is encoded in `linkedin.com/safety/go/?url=`. |
| **Cornerstone (CSOD)** | Several steps (about six). The CV is parsed into jobs and education with MM/YYYY dates, so check the parse. Pages are huge (`read_page` is costly). It may need an account. The browser extension can stall on "Next", in which case hand the tab to the candidate. |
| **Account-free forms with email confirmation** | Sending works without an account, but the candidate must click a confirmation email. Phone widgets may default to another country, so set the country selector first. A "Remote" posting may still carry a disqualifying city question. |
| **Date pickers (various)** | `form_input` may not stick. Click, type, then close the picker. |

General browser notes:
- A password-manager popup can block clicks and screenshots ("Cannot access a chrome-extension:// URL"). `find`,
  `form_input`, `navigate` and file upload keep working, and a reload usually clears it.
- Do not close or switch tabs in the middle of a batched sequence of browser actions. Do it in a separate call.
- JavaScript tool output is truncated (about 1.5k characters) and blocks text containing query strings. Return only
  hostname and pathname.

## 8. After submitting

1. **Confirm the success page** or the confirmation email, then close the tab.
2. **Set the status in `overrides.json`.** Set `"status": {"<id>": "applied"}` and add a note with the date and the
   channel (`"notes": {"<id>": "2026-12-08 via Greenhouse"}`). The radar keeps its own status in the browser, and the
   agent cannot read that back. `overrides.json` is the source of truth. Keep the file's existing formatting, so the
   diff stays small.
3. **Rebuild and republish** the radar, so applied jobs leave the "to do" view.
4. **Write the follow-up.** Sort the candidate's email into an action folder or label (replies that need something:
   scheduling, tests, documents) and an informational one (confirmations, rejections). Keep a table of
   `company | what to do | deadline`. The question "did I apply to this one?" must be answerable with evidence: a
   confirmation email or the status plus its note.
5. **Open a folder when a process gets real.** At two or more conversations, create
   `applications/<company>/` for a state-of-the-process note, prep pages and debriefs. Move the status to
   `interviewing`, `offer` or `rejected` as it changes.
6. **Log inbound approaches separately** in `applications/inbound-log.md`. Recruiters who reach out are a market sample.

### Inbound log template

Record each approach in 60 seconds or not at all: one line, the minute it arrives, including the ones the candidate
declines.

| Date | Company | Who / channel | Role + range | Hook | Status |
|---|---|---|---|---|---|
| 2026-01-02 | *(fictitious)* ExemploCorp | sourcer, LinkedIn InMail | Staff Backend Engineer, remote LATAM, USD 8–10k/month | cited the candidate's talk on event-driven payments | declined: requires onsite outside the metro area |
| 2026-01-03 | *(fictitious)* Agency (client not disclosed) | recruiter, LinkedIn DM | "Senior Developer", local contract, n/i | generic | declined: level below target |

- **Company.** For an agency, write `Agency (client: X)` or `Agency (client not disclosed)`.
- **Role + range.** The exact title as written, plus location or eligibility, plus range and currency if stated
  (`n/i` if not).
- **Hook.** What the message **cited** from the candidate's profile, or `generic`. This field closes the loop between
  profile changes and results.
- **Status.** One of `new` / `replied YYYY-MM-DD` / `in conversation` / `declined: reason` / `died` /
  `→ applications/<company>/`.

Monthly review, 15 minutes:
- volume and its trend
- level mix (target level vs below). If below-target dominates, the profile reads below target.
- currency and eligibility mix
- the top 3 hooks
- the share of generic messages. Above about 70%, the candidate is found by stack keyword, not by positioning.
- the median offered range, from the rows that stated one

End with one line of conclusion per month.
