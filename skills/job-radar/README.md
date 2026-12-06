# job-radar

Run a full job search for one candidate and end with a ranked, explained list of openings that the
candidate decides on. The candidate can be you or a mentee. The skill is driven by a profile, so the
same method runs unchanged for anyone.

## Purpose

Big job searches done by hand keep failing in the same ways:
- Keyword matches get ranked before anyone reads them.
- Preferences nobody asked about (salary floor, hybrid cities, languages, consultancies) show up
  after the first ranking and force a redo.
- Agents guess facts that were already in the CV.

job-radar writes the method down once:
1. Build the profile first and gate on it.
2. Read every posting in full against the CV, using a written rubric.
3. Score with points you can see.
4. Let the candidate's decisions override the agent's.

## Features

- **Profile intake** (`references/profile-intake.md`, `references/profile-schema.md`). The agent reads the CV,
  the LinkedIn export and any notes first. It then asks only what is missing, in one round. It writes:
  - `profile.yaml`: goals, floors, work model, stack, languages, hard no's, companies. This file is shareable
    with subagents.
  - `private/forms.yaml`: contact and pay data. This file never goes to subagents or into the radar.
- **Collectors**: stdlib Python, polite, with a raw cache and block detection. They never bypass a block.
  - `collect_ats.py`: company ATS JSON for Greenhouse, Lever, Ashby, Workday, SmartRecruiters, Workable,
    Recruitee, Gupy and others. `--discover` finds which ATS a careers page uses.
  - `collect_linkedin_guest.py`: LinkedIn's public guest endpoints.
  - `collect_boards.py`: Himalayas, HN "Who is hiring", Remotive, We Work Remotely, Getro and Consider VC
    boards, Gupy and Get on Board.
- **Full-text reading in parallel.** `make_batches.py` cuts batches of 40 postings. One `job-analyst`
  subagent per batch writes a fit verdict for each posting: `strong`, `good`, `weak`, `no` or `unread`. Each
  verdict comes with reasons, gaps and an eligibility check, following `references/fit-rubric.md`.
- **Explainable scoring** (`references/scoring.md`). Every point is shown: role family, stack, work model,
  recency, eligibility, salary floor, language and level.
- **Company dossiers** (`prompts/02-company-dossier.md`): what the company does, its stage, news, layoffs,
  engineering signals and the interview process when it is public.
- **The radar app.** `build_radar.py build` writes `out/radar.html`, one self-contained HTML file with:
  - a ranked list with filters, plus job and company pages;
  - an application status per job;
  - a pt-BR/en UI;
  - export and import of the candidate's decisions.

  It also writes `out/jobs-final.json` and `out/shortlist.md`.
- **Calibration loop.** The candidate's exported decisions become `overrides.json` and new dated rules in the
  profile, and the radar is rebuilt.
- **Application kits** (`references/applications.md`). The agent prepares the answers and the candidate
  submits. It never submits behind a captcha or login, and never types IDs, passwords or codes.
- **Lessons** (`references/lessons.md`): 70 lessons from real runs, with a Top 10 to read first.
- **Demo workspace with fictitious data** (`examples/demo-workspace/`) and `scripts/selftest.py`.

## Quick start

1. Install the skill and the subagent. Claude Code is shown here; any runtime that loads a SKILL.md works.

   ```bash
   git clone https://github.com/fhgomes/my-awesome-agents-skills.git
   mkdir -p ~/.claude/skills ~/.claude/agents
   cp -r my-awesome-agents-skills/skills/job-radar ~/.claude/skills/
   cp my-awesome-agents-skills/skills/job-radar/agents/job-analyst.md ~/.claude/agents/
   python ~/.claude/skills/job-radar/scripts/selftest.py --no-refresh   # should end with "0 failed"
   ```

   On Windows PowerShell, use the same paths under `$HOME\.claude\`.

2. Create a private workspace folder for the candidate, outside any public repository. Put the CV inside it
   (PDF, DOCX or Markdown) and, if possible, the LinkedIn data export or the profile's "Save to PDF".

3. Open your agent in that folder and paste the starter prompt from [START-PROMPT.md](START-PROMPT.md). It
   walks through the profile interview, the first sweep and the first radar.

**Requirements.** You need:
- Python 3.10+. PyYAML is optional.
- Network access from the machine. A home connection works better than a cloud runner, because some boards
  block datacenter IPs.
- Optionally, the [Scrapling](https://github.com/D4Vinci/Scrapling) CLI for HTML pages.
- Optionally, a browser tool for the logged-in LinkedIn search.

Browser-only sandboxes without outbound network cannot run the collectors.

## Privacy

- The workspace holds the candidate's data. Keep it private, and never commit `private/`.
- Subagent briefs carry an alias, not the name.
- The radar is private to the candidate. Some boards' terms forbid republishing postings.

## See also

- [event-radar](../event-radar/): the same radar pattern for tech events and CFPs.
- [redact](../redact/): run it before sharing a workspace or a radar.
