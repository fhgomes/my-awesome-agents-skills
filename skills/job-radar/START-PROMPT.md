# Starter prompt for a new candidate

Paste the block below into your agent (Claude Code, Devin, Codex or similar), opened in your private workspace
folder, after installing job-radar (see [README.md](README.md)). Replace everything in `<angle brackets>`. You
can write it in your own language; the agent works in whatever language you set in step 1.

Mentors: send this file to the mentee together with the link to this folder. Each mentee runs it on their own
machine, with their own data; nothing from your profile carries over.

---

```text
Use the job-radar skill to run a full job search for me, from my profile to a ranked radar of openings
I decide on. Read the skill's SKILL.md and references/lessons.md (Top 10) before anything else.

WHO I AM
- Alias for files and subagents: <a short alias, e.g. "ana">
- Language for questions and reports: <pt-BR | en | es | ...>
- Workspace: this folder. Create the layout from references/profile-schema.md here.

MY MATERIAL (read all of it before asking me anything)
- CV: <path to cv.pdf / cv.docx / cv.md>
- LinkedIn: <path to the LinkedIn data export zip or the profile PDF, or "I will paste it">
- Anything else: <portfolio, GitHub, story bank, notes from past interviews, list of applications in progress>

WHAT I WANT (rough is fine; the interview will sharpen it)
- Roles I am aiming at: <e.g. Senior Backend Engineer, Staff Engineer, Data Engineer>
- Roles I want as practice only: <or "none">
- Where I live and where I would work: <city/country; remote only? hybrid in which cities? relocation?>
- Salary floor: <amount + currency + per month/year>, per contract type if it differs <CLT, PJ, contractor, ...>
- Hard no's: <stacks, domains, company types, on-call, travel, languages I do not speak...>
- Companies I like / companies to skip / processes already running: <...>
- How many applications per week I can really follow: <n>

HOW TO RUN IT
1. Profile first. Fill every field you can from my material, then ask me what is missing in ONE round, block
   by block, saying why each answer matters. Never infer my location from a phone code or school. Write
   profile.yaml (shareable) and private/forms.yaml (contact and pay data: never sent to subagents, never in
   the radar). Show me a one-page summary with every assumption marked and WAIT for my OK.
2. Plan the sweep: target companies (data/targets.yaml), search terms per scope (my country, my region,
   worldwide), sources, and a time budget. Tell me the plan in a few lines before collecting.
3. Collect with the bundled scripts (ATS JSON first, then LinkedIn guest, then boards). A captcha, login wall
   or "verify you are human" page is a result: record it and tell me the URL; never solve or bypass it.
4. Read every posting in full against my CV with job-analyst subagents in parallel (batches of 40). Nothing is
   ranked before it is read.
5. Research the companies that have a strong or good fit.
6. Build out/radar.html and, if your tool can publish private pages, publish it and keep the same link on every
   run. Publish a partial radar as soon as the first batches are read and tell me what is still running.
7. After I review the radar I will export my decisions from it and give you the file: merge it into
   overrides.json, turn my corrections into dated rules in profile.yaml, rebuild.
8. For the jobs I mark to apply: prepare application kits in batches of about 15. I submit them myself.

RULES
- Unknown stays null: no invented salary, location policy, company fact or skill.
- Never add a skill I do not have to make a job fit. Suggest CV changes only for skills I really have.
- Never type government IDs, passwords, one-time codes or card data; never create accounts or accept terms
  for me; never submit an application.
- Keep my workspace private. Do not commit it to any public repository.
- When you finish a step, tell me in two or three lines what is done, what is pending and what you need from me.
```

---

## Later runs

```text
Use the job-radar skill to refresh my radar in this workspace: merge any decisions file I exported, collect only
new postings since the last run, read them, rebuild and republish on the same link. Tell me what is new.
```
