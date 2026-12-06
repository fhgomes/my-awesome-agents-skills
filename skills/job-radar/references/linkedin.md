# LinkedIn: guest API, logged-in UI, hiring posts, and what is denied

LinkedIn is usually the largest discovery source, but it gives the least structure: no reliable work
model, no reliable eligibility, no external apply link. The method is: **guest API for volume and text,
the user's logged-in UI for the work model, posts search by hand for early openings**. Never the internal
API.

## 1. Guest API (no login, no cookies): `scripts/collect_linkedin_guest.py`

| Call | URL | Gives |
|---|---|---|
| Search | `GET https://www.linkedin.com/jobs-guest/jobs/api/seeMoreJobPostings/search?keywords=<q>&geoId=<geo>&start=<0,10,20…>` | HTML fragment of `<li>` cards, 10 per page: id (`jobPosting:<id>`), title (`base-search-card__title`), company and company slug (`base-search-card__subtitle`, `linkedin.com/company/<slug>`), location (`job-search-card__location`), date (`<time datetime>`), sometimes a salary (`job-search-card__salary-info`) |
| Posting | `GET https://www.linkedin.com/jobs-guest/jobs/api/jobPosting/<id>` | full description (`show-more-less-html__markup`), criteria (seniority, employment type, function, industries), applicants (`num-applicants__caption`), relative date, closed flag ("No longer accepting applications" / `closed-job`), sometimes `compensation__salary` |

Useful parameters: `f_TPR=r86400|r604800|r2592000` (posted in the last day/week/month: `--posted
day|week|month`), `f_E` (experience levels), `location=<name>` instead of `geoId`.
GeoIds: Brazil `106057199`, Latin America `91000011`, Worldwide `92000000`. Find others by running a search
in the public UI and reading `geoId` from the URL; put them in `profile.search.linkedin.geo_ids`.

Plan comes from the profile: each `search.terms[] = {q, scopes}` runs in each scope's geoId, up to
`search.linkedin.max_pages` pages; a search stops early when a page brings fewer than 2 relevant titles.
Titles are filtered with the profile's titles/regex. Run it in phases when the plan is big:

```
python scripts/collect_linkedin_guest.py --ws <ws> --phase search --budget-min 20
python scripts/collect_linkedin_guest.py --ws <ws> --phase details --budget-min 30
python scripts/collect_linkedin_guest.py --ws <ws> --phase build        # rewrite the jobs file only
```

State (resumable, never re-fetched): `data/raw/linkedin/cards.json` (every card ever seen, with the
searches that hit it), `details.json` (parsed postings; a posting is fetched once), and
`searches-<YYYYMMDD>.json` (searches done today). Output: `data/jobs/linkedin-<date>.json` with ids
`li-<id>` and `data/jd/li-<id>.md`.

### What the guest API ignores or no longer gives

- **`f_WT` (remote/hybrid/on-site) is ignored**: results are the same with or without it, so the script
  does not send it and `work_model` stays `unknown`. The work model comes from the logged-in UI (§2) or
  from the posting text read by the analyst.
- **The external apply link is gone** (`<code id="applyUrl">` is empty since late 2026): `apply_url` is
  `null`; find the posting on the company's ATS before applying.
- Location is a city/country string; it says nothing about eligibility for remote roles.
- A country search saturates: one country returns at most a few hundred unique postings across terms.

### Throttling

- Fine at ~1 request per second at first; after ~500 calls the rate drops from ~80 to ~20 per minute.
- Throttled answers are HTTP 429 or 999 with an obfuscated JS page. The block is per IP and can start at
  the **first** call of the day.
- The script waits 15 s × attempt (3 attempts), stops the phase after 2 throttled calls in a row, records
  `blocked` in coverage and leaves the rest for a later run. Do not loop it, do not lower `--interval`
  below 1 s, do not rotate IPs. If blocked: run later, run from another network the user controls (for
  example a server they own), or use the UI recipe.

## 2. Logged-in UI recipe (the user's browser): work model and recommendations

Needs the user's logged-in browser and the user's presence. Claude: **claude-in-chrome**; Devin and other
agents: **Playwright MCP in `--extension` mode** (attached to the user's browser). Only the main loop
does this, never a subagent, one tab at a time, closed at the end.

1. Open `https://www.linkedin.com/jobs/search-results/?keywords=<natural-language phrase>&geoId=<geo>&start=0`
   (25 cards per page; `start=25, 50…`). The new search understands phrases such as
   "Staff Software Engineer Python, remote Brazil or Latin America".
2. On each page, read the cards from the DOM: the job id (link `/jobs/view/<id>` or `data-job-id`; if
   neither exists, 10-digit ids in the result list's HTML) and the work-model suffix in the card text:
   `(Remote)`, `(Hybrid)`, `(On-site)`. Accumulate in `sessionStorage`, page by page:

   ```js
   (() => {
     const acc = JSON.parse(sessionStorage.getItem('jr_wm') || '{}');
     document.querySelectorAll('a[href*="/jobs/view/"], [data-job-id]').forEach(el => {
       const id = el.getAttribute('data-job-id') || ((el.getAttribute('href') || '').match(/\/jobs\/view\/(\d+)/) || [])[1];
       if (!id) return;
       const m = ((el.closest('li') || el).innerText || '').match(/\((Remote|Hybrid|On-site)\)/);
       if (!acc[id] || m) acc[id] = { work_model: m ? m[1] : null };
     });
     sessionStorage.setItem('jr_wm', JSON.stringify(acc));
     return Object.keys(acc).length;
   })()
   ```

   Selectors change: check on the first page that the count grows and spot-check two cards by eye.
3. Export. The JS tool's return value is truncated (~1.5k characters) and filtered when it contains query
   strings, so do not return the JSON: inject it into the page (`<pre id="jr-out">` with
   `JSON.stringify(...)`) and read it with the page-text tool, in chunks if needed. Long loops: run them
   as an IIFE that stores progress in `window.__jr` and query it afterwards (tool timeout ~45 s).
4. Save as `data/raw/linkedin/ui-ids.json` (`{ "<id>": { "work_model": "Remote" } }`) and run
   `collect_linkedin_guest.py --ws <ws> --ids data/raw/linkedin/ui-ids.json`: the guest API fetches the
   text of the new ids and the jobs file gets `work_model` from the UI (tag `ui:<value>`).
5. Optional, with the user's OK: the "jobs that match your profile" / recommended list of the user's own
   account is a good signal; collect its ids the same way and tag them.

Return only ids and work models from the page. Nothing from storage or cookies.

## 3. Hiring posts search (manual, early openings)

Hiring managers often announce a role in a post days before the official posting, with few applicants and
a direct contact. This is a **manual** method in the user's browser (or the agent reading the open page
with the user present); it is not automated.

1. Search box → the phrase **in quotes**, tab **Posts** (not Jobs), sort **Latest**, date **past 24 h /
   past week**. Direct URL:
   `https://www.linkedin.com/search/results/content/?keywords=%22Hiring%3A%20Backend%20Engineer%22&sortBy=%22date_posted%22`
2. Vary the wording: `"Hiring: <role>"`, `"We're hiring" <role>`, `"I'm hiring"`, `"join my team" <role>`,
   `"growing my team" <stack>`, `"hiring" "Latin America" <role>`, `"fully remote" "<role>"`, stack
   combinations with AND/OR/NOT.
3. Record each find as a job (source `LinkedIn post`, `url` = the post, `apply_url` = the link in the post
   or `null`) and the poster's public role as a contact in the company dossier. The message to the person
   is written with the candidate and sent by the candidate.

## 4. Denied: do not do it

- **Reading the session cookie (`document.cookie`, `JSESSIONID`) or calling LinkedIn's internal API
  (`/voyager/api/...`, GraphQL) from automation.** It was refused by the tool's safety classifier in a real
  run, and it uses the user's session as an API key. This includes job cards
  (`voyagerJobsDashJobCards`), posting details, company lookups and posts search through voyager. Any
  recipe that calls LinkedIn's internal "voyager" API with the session cookie is out of scope for job-radar;
  to read the candidate's own profile during intake, read the rendered page with the user present.
- Bulk scraping of the logged-in UI (hundreds of pages in a loop, background tabs left running).
- Logging in, typing the user's password, solving the "verify you are human" check, creating accounts.
- Sending connection requests, messages or "Easy Apply" on the user's behalf.
- Storing people's profiles: the dossier keeps public role, public URL and why they matter, nothing else.

## 5. Company page (dossier only)

`https://www.linkedin.com/company/<slug>` answers without login (name, industry, size, headquarters in
the meta tags / JSON-LD). Fine for a few dossiers at a slow pace; not a volume source.
