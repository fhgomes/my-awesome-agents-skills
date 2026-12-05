# Browser automation gotchas (any lodging site)

Observed while driving the user's own signed-in browser through an extension-based browser tool
(for example claude-in-chrome; Playwright MCP in extension mode behaves similarly). As of 2026-12.

## Reading pages

- **Read too early, read nothing.** Right after `navigate`, a single-page app returns empty text
  ("No text content found"). Put a wait in the same batch: Airbnb room page ~4 s, trips page ~3 s,
  Google Travel ~5 s. Wait actions may be capped (e.g. 10 s); chain two for slow pages.
- **Anchor text searches on the panel's own words** ("Total:", the "not available" message), not on
  the first currency symbol in the page: recommendation carousels carry prices too.
- **Return `document.title` with every result** when several tabs run at once.
- **Outputs containing query strings may be replaced by a block notice** (e.g. `[BLOCKED:
  Cookie/query string data]`). Return IDs, `location.pathname` and text; strip `?...` from any
  href before returning it. Redacted parameters in tab listings are the tool's doing, not the page's.
- **`get_page_text` can pick the wrong element** (a banner instead of the results). Fall back to
  `document.querySelector('main').innerText` or `document.body.innerText` sliced between two
  known markers.
- In-page waits: JS can `await new Promise(r => setTimeout(r, 1500))` between clicks (top-level
  await works in most tools).

## Navigation inside scripts

- **"Detached while handling command"**: the script clicked a link that navigated the page and then
  tried to keep reading, or ran in the same instant as a `navigate`. Click in one call and read in
  the next, or guard on `location.pathname` so the same snippet either clicks or reads.

## Clicking

- **Coordinates are tied to the last screenshot and the viewport height.** The same button can sit
  tens of pixels lower in another tab or session. Take a fresh screenshot per tab before clicking by
  coordinates; prefer element references from `find`, or a DOM `.click()` on an element found by its
  exact text or aria-label.
- **A popover can close a picker and turn "day" clicks into listing clicks**, which open new tabs.
  Dismiss tooltips first, screenshot, then click. If stray tabs appear, list the tabs before closing
  anything.
- **Verify a changed value cheaply**: zoom into the small region that shows it (a date chip) at a
  low scale instead of a full screenshot.
- Prefer flows that need no clicking at all: URL parameters on Airbnb room pages beat any date
  picker, and do not change the user's saved state.

## Tabs and parallel workers

- Batch everything: create N tabs in one call, then one batch with N navigates, one wait, N reads.
  One-call-per-step is what makes a session slow.
- Each session's tabs may live in a tab group. Closing tabs inside a batch can change the batch's
  "current tab" and make later actions fail; closing the last tab can remove the group. Close tabs
  in the final batch, and re-list tabs (create a group if empty) before continuing.
- **A browser subagent in the same browser can share the parent's tab group.** If the parent closes
  its tabs while the subagent works, the subagent loses its group mid-task. Rules: never close tabs
  while a browser subagent runs; tell each subagent to create its own tabs, record their IDs, and
  close only those; give subagents non-browser work (HTTP, MCP) when the parent is busy in the
  browser; at the end, list any tab you could not close.

## Extensions and walls

- **"Cannot access a chrome-extension:// URL of different extension"** on screenshots or scripts:
  another extension injected an iframe (password manager, writing assistant). Accessibility-tree
  reads usually still work; navigating the tab to the site's home and back clears it.
- **Login wall or redirect to an auth domain**: report "needs login" and `availability: "unknown"`.
  Never type credentials.
- **Cookie banners**: choose essential-only / reject non-essential, never "accept all".
- **Bot challenge pages**: stop that route, report `unknown`, use another source. Never solve or
  bypass them.
