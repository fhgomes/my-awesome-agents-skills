// deck-metrics.js — one pass over every slide of an open deck; returns what to look at.
//
// Paste the whole function as the `function` of the Playwright MCP `browser_evaluate`
// (page at 1920×1080, deck already loaded over http). It switches off transitions so the
// pass takes a second or two, walks the slides through the hash, measures, and puts the
// deck back on the slide it was on. All lengths are stage pixels (1920×1080).
//
// Per slide it reports, only when something is off:
//   overflow     the card's content is taller than the card (px)
//   offstage     elements that leave the 1920×1080 slide
//   clippedPre   <pre> blocks whose longest line is cut on the right (px)
//   fill         on a titled slide (.card.top): share of the height under the title that
//                the content covers, from the top of the first block to the bottom of the
//                last (text, images, code, tables, boxes with a background or border, cast).
//                Listed under 0.75 = look at the slide; under 0.60 = fix it (larger type,
//                stretched blocks, the missing element). For calibration: the reviewed
//                reference deck has slides between 0.62 and 0.75 that read as full
//                because the block is centred and the type is at its ceiling.
//   above/below  empty px above and below that content; flagged when the two differ by
//                more than 120 (content parked at the top or at the bottom). Skipped on
//                slides with a cast member.
//   wrapped      rows meant to be one line (.eg, .pills, .chips, or anything marked
//                data-one-line) that wrapped
//   castOnTitle  a cast member (.peek/.perch) whose image meets the title's text
//   hidden       .reveal blocks that did not reach opacity 1
// A slide with none of these is not listed. `summary` counts each kind.
//
// Metrics first, pixels second: after this passes, still look at the slides.
async () => {
  const slides = [...document.querySelectorAll('section.slide')];
  if (!slides.length) return { error: 'no section.slide on this page' };
  const startHash = location.hash;
  const off = document.createElement('style');
  off.textContent = '*,*::before,*::after{transition:none!important;animation:none!important}';
  document.head.appendChild(off);
  const frame = () => new Promise(r => requestAnimationFrame(() => requestAnimationFrame(r)));
  const px = n => Math.round(n);
  const rows = [];
  const summary = { slides: slides.length, overflow: 0, offstage: 0, clippedPre: 0, lookFill: 0, lowFill: 0, lopsided: 0, wrapped: 0, castOnTitle: 0, hidden: 0 };

  for (let i = 0; i < slides.length; i++) {
    location.hash = '#' + (i + 1);
    await frame(); await frame();
    const s = slides[i];
    const sr = s.getBoundingClientRect();
    const k = sr.width / 1920 || 1;                      // stage scale
    const row = { n: i + 1, label: s.dataset.label || '' };
    const card = s.querySelector('.card');

    if (card && card.scrollHeight - card.clientHeight > 1) { row.overflow = card.scrollHeight - card.clientHeight; summary.overflow++; }

    const out = [];
    for (const el of s.querySelectorAll('*')) {
      if (el.closest('.peek, .perch')) continue;          // cast members are clipped on purpose
      const r = el.getBoundingClientRect();
      if (!r.width || !r.height) continue;
      if (r.left < sr.left - 1 || r.top < sr.top - 1 || r.right > sr.right + 1 || r.bottom > sr.bottom + 1) {
        out.push((el.tagName.toLowerCase() + (el.className && typeof el.className === 'string' ? '.' + el.className.trim().split(/\s+/).join('.') : '')).slice(0, 50));
        if (out.length >= 4) break;
      }
    }
    if (out.length) { row.offstage = out; summary.offstage++; }

    const pres = [...s.querySelectorAll('pre')].map(p => p.scrollWidth - p.clientWidth).filter(d => d > 1);
    if (pres.length) { row.clippedPre = pres; summary.clippedPre++; }

    const h1 = card && card.classList.contains('top') ? card.querySelector(':scope > h1, :scope > h2') : null;
    if (h1) {
      const cs = getComputedStyle(card), cr = card.getBoundingClientRect();
      const top = h1.getBoundingClientRect().bottom;
      const bottom = cr.bottom - parseFloat(cs.paddingBottom) * k - parseFloat(cs.borderBottomWidth) * k;
      let lo = Infinity, hi = -Infinity;
      const isContent = el => el.matches('img, svg, pre, table, canvas, video') ||
        [...el.childNodes].some(n => n.nodeType === 3 && n.textContent.trim()) ||
        (getComputedStyle(el).backgroundColor !== 'rgba(0, 0, 0, 0)' && el !== card) ||
        parseFloat(getComputedStyle(el).borderTopWidth) > 0;
      for (const el of card.querySelectorAll('*')) {
        if (el === h1 || h1.contains(el)) continue;
        if (!isContent(el)) continue;                     // a cast member counts: it fills the space it stands in
        const r = el.getBoundingClientRect();
        if (!r.width || !r.height) continue;
        lo = Math.min(lo, r.top); hi = Math.max(hi, r.bottom);
      }
      if (hi > lo && bottom > top) {
        const fill = (Math.min(hi, bottom) - Math.max(lo, top)) / (bottom - top);
        const above = (lo - top) / k, below = (bottom - hi) / k;
        if (fill < 0.75) { row.fill = +fill.toFixed(2); fill < 0.6 ? summary.lowFill++ : summary.lookFill++; }
        if (Math.abs(above - below) > 120 && !s.querySelector('.peek, .perch')) { row.above = px(above); row.below = px(below); summary.lopsided++; }
      }
      const t = document.createRange(); t.selectNodeContents(h1);
      const tr = t.getBoundingClientRect();
      const hit = [...s.querySelectorAll('.peek img, .perch img')].some(im => {
        const r = im.getBoundingClientRect();
        return r.left < tr.right && r.right > tr.left && r.top < tr.bottom && r.bottom > tr.top;
      });
      if (hit) { row.castOnTitle = true; summary.castOnTitle++; }
    }

    const wrapped = [];
    for (const rowEl of s.querySelectorAll('.eg, .pills, .chips, [data-one-line]')) {
      const kids = [...rowEl.children].map(c => c.getBoundingClientRect()).filter(r => r.height);
      if (kids.length < 2) continue;
      const mid = kids.map(r => (r.top + r.bottom) / 2);
      if (Math.max(...mid) - Math.min(...mid) > Math.min(...kids.map(r => r.height)) * 0.6) wrapped.push(rowEl.className);
    }
    if (wrapped.length) { row.wrapped = wrapped; summary.wrapped++; }

    const hidden = [...s.querySelectorAll('.reveal')].filter(e => parseFloat(getComputedStyle(e).opacity) < 0.99).length;
    if (hidden) { row.hidden = hidden; summary.hidden++; }

    if (Object.keys(row).length > 2) rows.push(row);
  }

  off.remove();
  location.hash = startHash || '#1';
  return { summary, flagged: rows };
}
