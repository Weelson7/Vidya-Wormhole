// node layout.mjs <cdpPort> <app> <outDir> [widths=1920,1440,1280,1024] [themes=wormhole,plain]
import { connect, sleep } from "./cdp.mjs";
import { writeFileSync } from "node:fs";
const [PORT, APP, OUT, W = "1920,1440,1280,1024", T = "wormhole,plain", ONLY = ""] = process.argv.slice(2);
const HEIGHTS = { 1920: 1080, 1440: 900, 1280: 800, 1024: 768 };
const c = await connect(PORT);
await c.size(1440, 900);
await c.send("Page.navigate", { url: `${APP}/` });
await c.waitFor("!document.querySelector('.landing') && Boolean(document.querySelector('#view-static:not([hidden])'))", 90000);
const VIEWS = (await c.evaluate("[...document.querySelectorAll('#main > section.view')].map((s) => s.id.slice(5))")).filter((v) => !ONLY || ONLY.split(",").includes(v));

// what sticks out: main sideways, the page sideways, and clipped text (an element whose text is cut
// by its own box: overflow hidden/clip without an ellipsis, or a scrollWidth past its width)
const PROBE = `(() => { const m = document.querySelector('main'), out = { main: m.scrollWidth - m.clientWidth, page: document.documentElement.scrollWidth - document.documentElement.clientWidth, wide: [], clipped: [] };
  const mr = m.getBoundingClientRect();
  const vis = (e) => e.getClientRects().length && getComputedStyle(e).visibility !== 'hidden';
  if (out.main > 0) for (const e of m.querySelectorAll('*')) { if (!vis(e)) continue; const r = e.getBoundingClientRect(); if (r.right > mr.right - (m.offsetWidth - m.clientWidth) + 1 && !e.closest('[style*=overflow], .tbl-wrap')) { let p = e.parentElement, inScroll = false; while (p && p !== m) { const o = getComputedStyle(p).overflowX; if (o === 'auto' || o === 'scroll' || o === 'hidden') { inScroll = true; break; } p = p.parentElement; } if (!inScroll) out.wide.push([e.tagName.toLowerCase() + (e.className && typeof e.className === 'string' ? '.' + e.className.split(' ').join('.') : '') + (e.id ? '#' + e.id : ''), Math.round(r.right - mr.right), (e.textContent || '').trim().slice(0, 40)]); } }
  out.wide = out.wide.slice(0, 12);
  for (const e of document.querySelectorAll('.topbar *, .rail *, main *, .dock *')) { if (!vis(e) || e.closest('.sr')) continue; const cs = getComputedStyle(e);
    const own = [...e.childNodes].some((n) => n.nodeType === 3 && n.textContent.trim()); if (!own) continue;
    if (e.scrollWidth > e.clientWidth + 1 && (cs.overflowX === 'hidden' || cs.overflowX === 'clip') && cs.textOverflow !== 'ellipsis') out.clipped.push([e.tagName.toLowerCase() + '.' + (typeof e.className === 'string' ? e.className : ''), e.textContent.trim().slice(0, 30), e.scrollWidth, e.clientWidth]);
    else { const r = e.getBoundingClientRect(), p = e.parentElement.getBoundingClientRect(); if (e.matches('button, .btn, .chip, .badge') && e.scrollWidth > e.clientWidth + 1) out.clipped.push([e.tagName.toLowerCase() + '.' + e.className, e.textContent.trim().slice(0, 30), e.scrollWidth, e.clientWidth]); } }
  out.clipped = out.clipped.slice(0, 15);
  return out; })()`;

const report = {};
for (const theme of T.split(",")) {
  await c.evaluate(`import('./js/theme.js').then((m) => m.setTheme('${theme}'))`); await sleep(300);
  for (const w of W.split(",").map(Number)) {
    await c.size(w, HEIGHTS[w] || 800); await sleep(300);
    for (const v of VIEWS) {
      await c.evaluate(`location.hash = '#${v}'`); await sleep(900);
      const r = await c.evaluate(PROBE);
      await c.evaluate("document.querySelector('main').scrollTop = 0");
      const key = `${theme}/${w}/${v}`;
      if (r.main > 0 || r.page > 0 || r.wide.length || r.clipped.length) report[key] = r;
      await c.shot(`${OUT}/${theme}-${w}-${v}.png`);
    }
  }
}
writeFileSync(`${OUT}/layout.json`, JSON.stringify({ report, errors: c.errors }, null, 1));
console.log(JSON.stringify({ report, errors: c.errors }, null, 1));
c.ws.close();
