# my-awesome-agent-skills

A collection of agent skills and configurations for AI assistants, built for [OpenClaw](https://openclaw.ai).

> **Design principle — every item is self-contained.** You can take just one
> `skills/<name>/` folder and install it (Claude, OpenClaw, Devin, or any runtime that loads
> a SKILL.md), or just one agent/area under `openclaw/<area>/`, without needing
> anything from the other trees. In Devin, skills load from the global skills
> directory (`~/.config/devin/skills/`, `%APPDATA%\devin\skills` on Windows) or
> as a plugin folder with `skills/` inside — the same SKILL.md works unchanged. Cross-links between items are optional "see also"
> pointers, never prerequisites. Content is deliberately duplicated between variants
> when needed — isolation beats DRY here.

> **Contributing / editing with an AI agent:** this repository is public. Read
> [CLAUDE.md](CLAUDE.md) (Claude Code) or [AGENTS.md](AGENTS.md) (any agent) first —
> English only, no personal or machine-specific data, and a `redact` + `warden`
> security pass before every commit.

## Structure

```
skills/          # Universal, self-contained skills — each folder works standalone
  <name>/
    SKILL.md     # Skill definition (routing, tools, examples)
    references/  # Reference material bundled with the skill (when needed)
    scripts/     # Helper scripts (when needed)

guides/          # Vendor-neutral engineering guides — each area self-contained
  testing/       # Guides + enforcement/ (per-AI-tool configs, git hooks, CI gate)
  performance/   # Guides + enforcement/ (per-AI-tool configs, grep hook, Lighthouse CI, k6)
  model-selection/  # Which LLM and reasoning level, per-vendor facts, refresh procedure

claude/          # Claude-format variants (SKILL.md + references/ loaded on demand)
  skills/
    <name>/
      SKILL.md
      references/

openclaw/        # OpenClaw-specific agents, guides, and areas — each self-contained
  ghost/         # Ghost blog admin + content pipeline
  guides/        # Best practice guides for OpenClaw deployments
  security/      # Security agents and hardening guides
    agents/sentinel/   # Sentinel full agent config (SOUL.md, TOOLS.md, playbooks)
    good-practices/    # Hardening guides and best practices
```

## Skills

| Skill | Description |
|-------|-------------|
| [andela-profile](skills/andela-profile/SKILL.md) | Fill in or rewrite an Andela talent profile from the user's CV through the logged-in browser — field map and limits, markdown rules per field, automatic skill extraction, site-specific automation traps (Enter submits from the skills box, checkbox ignores programmatic input), reload-and-verify |
| [award-search](skills/award-search/SKILL.md) | Miles and points redemptions and whether they are worth it — seats.aero MCP (cached, Smiles and Azul), read-only recipes for Smiles, Azul Fidelidade and LATAM Pass, value per 1,000 miles against both the cash flight and the cheapest real alternative (often the bus) and against the cost of acquiring the miles; ships `miles_value.py` |
| [bus-search](skills/bus-search/SKILL.md) | Intercity bus fares, Brazil first — Buser agent pages over plain HTTP, carrier sites in the user's browser at human pace, marketplaces by deep link, ANTT seat-class normalization (compare sleeper with sleeper), overnight bus as a saved hotel night, passenger rules; notes for Flix, Busbud, Omio, Distribusion |
| [companion-map](skills/companion-map/SKILL.md) | Map the companion repositories of a system (back end, front end, E2E tests, the services they call) into one cross-linked harness: one card per repo with evidence, an index with the call graph, and a "Companions" router in each repo's AGENTS.md, with a worked multi-repo example |
| [config-guardian](skills/config-guardian/SKILL.md) | Safe OpenClaw config updates — backup, validate, diff, rollback |
| [consistent-visual-generation](skills/consistent-visual-generation/SKILL.md) | Consistent AI character/persona generation — Character Bible, canonical references, 6-round interview, file/version conventions, canon promotion, calibration of subtle identity cues, a local face metric (OpenCV YuNet + SFace) with a bundled script, and layered graphic artifacts (banners, posters, stories) — Brand Bible + Layout Spec + content rendered to PNG and layered PSD with an automated checklist |
| [event-radar](skills/event-radar/SKILL.md) | Map tech events and CFPs by area (Java, AI, cloud, security…) and region (BR, LatAm, US/CA, EU, online) over N months — plain-HTTP scraping of public calendars (developers.events, confs.tech, javaconferences.org, Café Bugado), CFP deadline verification on Sessionize/PaperCall, acceptance-chance heuristic, HTML panel, and a playbook for parallel per-region research agents (PT-BR) |
| [flight-search](skills/flight-search/SKILL.md) | Cash airfares by source as of 2026 — Kiwi and Skiplagged MCP servers (Skiplagged for date calendars), fli, SerpApi, Travelpayouts cached calendars, Google Flights `?q=` links and a logged-in browser fallback; what died in 2026 (Amadeus Self-Service, Google Flights calendar endpoints); door-to-door comparison with airport transfers and bags |
| [ghost-blog-ops](skills/ghost-blog-ops/SKILL.md) | Run, maintain and evolve a self-hosted Ghost blog — theme dev/deploy (gscan, zip-name trap, two custom-settings tables), Admin API from behind Cloudflare (stdlib JWT, `?source=html`, `updated_at` lock, theme upload), MySQL fallbacks, custom pages and HTML-card safe edits, native-Members lead magnets, draft-only review loop |
| [ghost-seo-install](skills/ghost-seo-install/SKILL.md) | Ghost CMS SEO without code injection — the theme becomes the "plugin" (Google/Bing/Meta verification, GA4, Pixel as Admin fields), read-only audit script, social cover generator, MySQL fallback for settings the Admin API refuses; backup + prove-on-served-HTML guardrails |
| [google-seo-data](skills/google-seo-data/SKILL.md) | Search Console + GA4 from the terminal via a service account — verify, add property, share ownership, submit sitemap, top queries/pages, URL inspection, traffic by page/source/country; one-time setup guide and how to read the numbers into a decision |
| [harness-engineer](skills/harness-engineer/SKILL.md) | Identify a repo deeply and harvest its patterns, conventions, and business rules into an AI harness — router AGENTS.md + vendor files + routed guides so any coding agent works with more context and quality. Also available in [Claude skill format](claude/skills/harness-engineer/) (SKILL.md + on-demand references) |
| [job-radar](skills/job-radar/SKILL.md) | Full job search for one candidate (yourself or a mentee): profile intake gated before any collection, stdlib collectors for company ATS JSON (Greenhouse, Lever, Ashby, Workday, Gupy...), LinkedIn guest and remote boards, every posting read in full against the CV by parallel `job-analyst` subagents, explainable scoring, company dossiers, a single-file HTML radar where the candidate decides, a calibration loop and application kits the candidate submits; ships a [starter prompt](skills/job-radar/START-PROMPT.md) and a fictitious demo |
| [lodging-search](skills/lodging-search/SKILL.md) | Lodging quotes for exact dates and guests — Booking.com, Expedia and trivago official MCP servers, Airbnb via community MCP, library or the user's browser (room totals, month availability from day labels, past stays), Google Hotels, low-confidence routes for Decolar/Hostelworld/Vrbo, and split stays across two listings when the favourite is blocked |
| [magic-questionnaire](skills/magic-questionnaire/SKILL.md) | One-question-per-screen qualification wizards that feel like a diagnosis — discovery before questions, pain-ladder answers with label + sub-label, a reaction per answer and one "problem / solution" block, scored routing to honest endings (fit / early / not-a-fit) with a read-back, single-accent UI contract and accessibility; ships a JSON config, a validator that proves every route is reachable, and a dependency-free HTML demo |
| [media-transcription](skills/media-transcription/SKILL.md) | Audio/video transcription — faster-whisper large-v3 on GPU (local) or YouTube transcript (remote), with environment detection, fail-fast, and a quality/QA playbook |
| [mood-avatar-rotation](skills/mood-avatar-rotation/SKILL.md) | Turn a character's canonical references into a mood-based Discord avatar rotation — Haar face detection validated by an eye cascade, hand-checked overrides, zoom by framing, contact-sheet check, a mood -> roles manifest built from library tags, and a no-repeat daily switch (busy day -> focus, Monday -> briefing) that also accepts a `reference_id` |
| [obsidian-daily](skills/obsidian-daily/SKILL.md) | Manage Obsidian daily notes via obsidian-cli |
| [openclaw-specialist](skills/openclaw-specialist/SKILL.md) | End-to-end OpenClaw ops — config protocol, cron authoring, channels, upgrades, diagnostics |
| [parity-check](skills/parity-check/SKILL.md) | Prove an old integration path and its replacement return equivalent data before switching callers: two test-only routes, the same inputs, a field-by-field comparison (names, nesting, lists, null vs empty, dates, numbers, defaults, error shapes) and a generic k6 script that fails on any difference |
| [perf-engineer](skills/perf-engineer/SKILL.md) | Performance engineer persona — measures before claiming, reviews diffs for N+1 / unpaged reads / missing indexes / unmeasured claims, answers as Diagnosis / Evidence / Fix / Verification / Budget; bundled checklists and Day 1 / Week 1 plans |
| [reverse-trace](skills/reverse-trace/SKILL.md) | Trace backwards from one final integration call (SOAP/REST client, query, publish) through services, endpoints, jobs and workflow steps to the front-end screens and the tests, grade each path covered / happy-path / not-covered, and turn the result into a test plan, with a worked example |
| [slides-html](skills/slides-html/SKILL.md) | HTML slide decks as one self-contained file on a fixed 1920×1080 stage (never reflows), generated from reusable design-system files (palette with accent rules, type scale in stage px, components, 30 slide recipes in the bundled `nightsky-java` system) — style round with real previews, PPTX/PDF import, Playwright PDF/PNG export, a one-pass layout check of every slide (overflow and fill), and a bundled cast of characters (two cats, a duck in 12 themes) anchored to the slide's own blocks |
| [test-engineer](skills/test-engineer/SKILL.md) | Test engineering specialist — picks the layer (integration-first, mocks for pure logic), demands red-then-green with pasted output, refuses weakened assertions / `@Disabled` / `.only`, 403-never-404 ownership probes, fake-coverage greps, review checklist |
| [trip-planner](skills/trip-planner/SKILL.md) | Orchestrates the travel kit: intake, calendar check, scenarios (stay straight vs go and return N times vs short stay vs split stay), parallel fan-out to the search skills, quote normalization, and `trip_costs.py` for transport + lodging = total, cost per night, marginal cost per extra night and the break-even nightly price; never books |
| [video-editing](skills/video-editing/SKILL.md) | CLI video editing with ffmpeg — frame-accurate cuts, 9:16/1:1/4:5 formats, CapCut-style word-level captions, xfade catalog, zoom+flash+whoosh transitions, color grading, runtime GPU/NVENC detection, with a [parameterized example pipeline](skills/video-editing/examples/interview-clip-pipeline/) |

## Legacy modernization kit

Three skills for replacing an integration in a system that spans several repositories (for example
SOAP to REST, or one client library to another). Use them in this order:

1. [companion-map](skills/companion-map/) — map the back end, front end, E2E tests and the services
   they call into one cross-linked harness, so the agent sees the whole system.
   Example: [orders-ecosystem](skills/companion-map/examples/orders-ecosystem/).
2. [reverse-trace](skills/reverse-trace/) — start at the final integration call and walk back to the
   endpoints, the screens and the tests that reach it; the coverage map becomes the test plan.
   Example: [catalog-get-item](skills/reverse-trace/examples/catalog-get-item/).
3. [parity-check](skills/parity-check/) — call the old path and the new path with the same input and
   compare the data field by field before any caller is switched.

Each skill works on its own; together they cover map, trace and proof.

## Travel planning kit

Five skills for planning and pricing a trip without booking anything. `trip-planner` asks the
questions, checks the calendar, builds the scenarios and fans the searches out in parallel; the four
search skills each return the same quote record, so their results can be compared directly.

1. [trip-planner](skills/trip-planner/) — scenarios, normalization, cost tables and the break-even
   line (`scripts/trip_costs.py`).
2. [lodging-search](skills/lodging-search/) — official MCP servers first, Airbnb and split stays.
3. [bus-search](skills/bus-search/) — intercity bus, Brazil first, seat classes compared like with like.
4. [flight-search](skills/flight-search/) — cash fares and flexible-date calendars.
5. [award-search](skills/award-search/) — miles and points, valued against the real alternative.

Each skill works on its own; together they answer "is it cheaper to stay, to go twice, or to fly?".

## Security

| Resource | Description |
|----------|-------------|
| [sentinel](skills/sentinel/SKILL.md) | Security & DevSecOps specialist agent — hardening, audits, incident response, AI/agent security, CVE triage, hardening machines and CI that run coding agents |
| [warden](skills/warden/SKILL.md) | Malware & threat analysis — static triage of files, folders, PoCs, URLs and dependencies; layered deobfuscation; AI coding-agent config (hooks, MCP servers, permissions, hidden unicode) triaged before an agent opens a repo; incident response. Never executes the sample |
| [redact](skills/redact/SKILL.md) | Pre-publication privacy audit — secrets, PII/PCI/PHI and internal infra in the working tree **and git history**, plus AI coding-agent config files (`.claude/settings.local.json`, `.mcp.json`), with remediation (env vars, `.env.example`, history rewrite, rotation) |
| [openclaw-agent-hardening](openclaw/security/good-practices/openclaw-agent-hardening.md) | Practical hardening guide: inbound message security, prompt injection defense, secrets management, allowlisting |

### The three security skills — which one to use

They are complementary, each answering a different question:

| Skill | Question it answers |
|-------|---------------------|
| [sentinel](skills/sentinel/) | *"How do I protect my server?"* — infrastructure hardening |
| [warden](skills/warden/) | *"Is this file malicious?"* — malware and threat analysis |
| [redact](skills/redact/) | *"If I publish this, what leaks?"* — secret and PII exposure |

Each one works on its own. All three can also **offer open-source companion tools** and let
you pick: run the skill alone, or together with a scanner you already have (Betterleaks,
gitleaks, Trivy, YARA-X, capa, GuardDog, OSV-Scanner, Lynis, Checkov, zizmor and others).
Every tool listed in a skill's `references/companion-tools.md` is free, under an open-source
license, runs locally, and has its license, install and command checked; anything that sends
content to a vendor is offered only when you ask for it by name.

### Sentinel — Security Agent

Sentinel is a cybersecurity specialist agent focused on:
- Linux server hardening (SSH, UFW, fail2ban, kernel)
- Nginx/Docker/Spring Boot security audits
- Log analysis and incident response
- DNS/TLS/certificate audits
- **AI/LLM/Agent security** — prompt injection, Ollama exposure, MCP token security, OWASP Top 10 LLM
- CVE feed triage and vulnerability backlog hygiene
- Coding-agent environments — keeping credentials out of approved commands and agent config, `.gitignore`/`.dockerignore`, pre-commit and CI gates

Two self-contained variants:
- [skills/sentinel/](skills/sentinel/) — drop-in skill (SKILL.md + bundled playbooks) for any runtime
- [openclaw/security/agents/sentinel/](openclaw/security/agents/sentinel/) — full OpenClaw agent config (SOUL.md, TOOLS.md, playbooks)

## Engineering Guides

Vendor-neutral guides for teams that ship with AI coding tools. Each area separates **recommendations** (the guides) from **enforcement** (instruction blocks, hooks and CI gates for Claude Code, Codex, Gemini CLI, GitHub Copilot, Cursor, Cline and aider — so any model, DeepSeek included, is held to the same rules). Every AI-tool config block is either verified against the vendor's docs on a stated date or marked unverified.

| Area | Description |
|------|-------------|
| [Testing](guides/testing/README.md) | From zero to a trusted suite: layers, Day 1 / Week 1 for greenfield and legacy, Spring (Testcontainers, MockMvc), React (vitest, Testing Library), Flutter, Playwright E2E with a production guard, the AI prompt template and a 12-smell catalogue |
| [Testing Enforcement](guides/testing/enforcement/README.md) | Making the rules mandatory: instruction blocks, post-edit and stop hooks per AI tool, git `pre-commit` + `commit-msg` scripts, a GitHub Actions required check with a feat/fix-needs-a-test guard |
| [Performance](guides/performance/README.md) | Measure first, budgets in CI, the eight ways an AI silently writes slow code, backend (Spring Boot + PostgreSQL), frontend (React + Vite) and mobile (Flutter) practice, Day 1 / Week 1 for greenfield and legacy |
| [Performance Enforcement](guides/performance/enforcement/README.md) | Instruction blocks, verified hook configs per AI tool, a grep checklist hook, Lighthouse CI + k6 thresholds and a GitHub Actions workflow |
| [Model Selection](guides/model-selection/README.md) | Which LLM and which reasoning level: vendor-neutral rules (effort before model, middle tier by default), a cross-vendor tier map for Anthropic, OpenAI, Google, xAI and Moonshot, which models can turn reasoning off, an evaluation protocol, and a refresh procedure with official sources and a staleness check so the facts stay current |

## Best Practice Guides

Comprehensive operational guides for OpenClaw deployments — generic, shareable, no infrastructure-specific details.

| Guide | Description |
|-------|-------------|
| [Token Economy](openclaw/guides/token-economy.md) | Bootstrap diet, model selection, context pruning, compaction, cost optimization |
| [Multi-Agent Setup](openclaw/guides/multi-agent-setup.md) | Agent architecture, workspace structure, bindings, permissions, event bus |
| [Memory Architecture](openclaw/guides/memory-architecture.md) | 2-layer memory system, security rules, maintenance, cross-agent awareness |
| [Security & Guardrails](openclaw/guides/security-guardrails.md) | Passphrase guard, secrets, prompt injection defense, server hardening |
| [Providers & Models](openclaw/guides/providers-and-models.md) | Anthropic/OpenAI/Gemini/Ollama auth, model selection, fallbacks, thinking |
| [Cron & Automation](openclaw/guides/cron-and-automation.md) | Payload types, schedules, delivery, heartbeats, async exec |
| [Tools & Skills](openclaw/guides/tools-and-skills.md) | Native tools, web search hierarchy, skills system |
| [Audio & Transcription](openclaw/guides/audio-and-transcription.md) | Whisper setup, TTS providers, transcription organization |
| [External Integrations](openclaw/guides/external-integrations.md) | Google, Atlassian, Slack, Discord setup and usage |
| [Media Organization](openclaw/guides/media-organization.md) | Directory structure, naming conventions, backup rules |
| [Git Backup Strategy](openclaw/guides/git-backup-strategy.md) | What to version, .gitignore, automation, disaster recovery |
| [Ollama Setup](openclaw/guides/ollama-setup.md) | Step-by-step local (Docker) and cloud Ollama provider setup with quick-test agent and rollback |

Full index: [openclaw/guides/README.md](openclaw/guides/README.md)

### Good Practices

[`openclaw/security/good-practices/openclaw-agent-hardening.md`](openclaw/security/good-practices/openclaw-agent-hardening.md) covers:

- Inbound message security (untrusted data, indirect injection)
- Config file protection and version control
- Tool and permission hardening (least privilege, Docker socket, MCP scoping)
- Secrets management (.env, billing alerts)
- Agent allowlisting
- Prompt injection defense patterns with real examples

---

Maintained by [@fhgomes](https://github.com/fhgomes)
