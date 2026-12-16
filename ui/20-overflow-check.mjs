#!/usr/bin/env node
// 20-overflow-check.mjs <url|file> [--widths 320,390] [--height 844] [--no-stress] [--stress-selector css] [--shots dir] [--json out.json]
// Rule: at 320px and 390px wide, nothing spills sideways: no page-wide horizontal scroll, no element sticking past the screen edge, and no text cut off without an ellipsis. Run twice per width: as loaded, then with worst-case but realistic strings (a long piece title, a long name, 999,999) swapped into every short piece of user content (titles, names, metadata; app chrome keeps its own words).
// Source ideas (ui-skills.com review, Jose yes "All 13 (skip decks)" 2026-12-16): idea 6 (emilkowalski/break-ui, mrstev3n/balise-content-test, pbakaus/adapt)
// Exit: 0 PASS, 1 BLOCK, 2 usage/input error. Read only: it never edits the page's source and never deletes.
import { args, openPage, finish, usage } from './_page.mjs';
import path from 'node:path';
const a = args(process.argv.slice(2), { widths: '320,390', height: 844 });
if (!a._[0]) usage('20-overflow-check.mjs <url|file> [--widths 320,390] [--height 844] [--no-stress] [--stress-selector css] [--shots dir] [--json out.json]');
const widths = String(a.widths).split(',').map(Number);
const LONG = 'Rachmaninoff: Piano Concerto No. 2 in C minor, Op. 18 (II. Adagio sostenuto, arr. solo piano)';
const p = await openPage(a._[0], { ...a, width: widths[0] });
const measure = () => p.evaluate(() => {
  const U = window.__uic; const W = document.documentElement.clientWidth;
  const pageOver = Math.max(0, document.scrollingElement.scrollWidth - W);
  const clippedBy = (el) => { for (let e = el.parentElement; e && e !== document.body; e = e.parentElement) { const s = getComputedStyle(e); if (/(auto|scroll|hidden|clip)/.test(s.overflowX)) return true; } return false; };
  const sticks = []; const cut = []; const truncated = [];
  for (const el of document.body.querySelectorAll('*')) {
    if (!U.vis(el) || /^(SCRIPT|STYLE)$/.test(el.tagName)) continue;
    const r = el.getBoundingClientRect();
    if (r.left < W - 1 && r.right > W + 1 && !clippedBy(el) && getComputedStyle(el).position !== 'fixed') {
      if (!sticks.some((s) => s.el.contains(el))) sticks.push({ el, where: U.sel(el), right: Math.round(r.right), label: U.label(el) });
    }
    const s = getComputedStyle(el);
    const ownText = [...el.childNodes].some((n) => n.nodeType === 3 && n.textContent.trim());
    if (ownText && /(hidden|clip)/.test(s.overflowX) && el.scrollWidth > el.clientWidth + 1) {
      (s.textOverflow === 'ellipsis' ? truncated : cut).push({ where: U.sel(el), label: U.label(el), over: el.scrollWidth - el.clientWidth });
    }
  }
  return { W, pageOver, sticks: sticks.map(({ el, ...x }) => x), cut, truncated };
});
// Worst-case but realistic: only content the user owns (titles, names, metadata). App chrome (header, nav,
// footer, buttons, labels, links) and short all-caps badges keep their own text. --stress-selector overrides.
const stress = (arg) => p.evaluate((arg) => {
  let n = 0;
  const cands = arg.sel ? document.querySelectorAll(arg.sel) : document.body.querySelectorAll('h2,h3,h4,h5,h6,p,li,td,th,dd,dt,span,div,strong,em,small');
  for (const el of cands) {
    if (el.children.length || !window.__uic.vis(el)) continue;
    if (!arg.sel && el.closest('header,nav,footer,button,a,label,[role=navigation],[role=tablist],[role=button]')) continue;
    const t = (el.textContent || '').trim();
    if (t.length < 3 || t.length > 60) continue;
    if (!arg.sel && t.length <= 12 && (t === t.toUpperCase() || getComputedStyle(el).textTransform === 'uppercase')) continue; // badges, eyebrows
    el.textContent = /^[\d.,:%\s]+$/.test(t) ? '999,999' : arg.LONG;
    n++;
  }
  for (const el of document.querySelectorAll('input[type=text],input:not([type]),input[type=search]')) { el.value = arg.LONG; n++; }
  return n;
}, arg);
const runs = [];
for (const w of widths) {
  await p.setViewport(w, a.height); await p.goto(a._[0]);
  const m = await measure(); runs.push({ width: w, mode: 'as-loaded', ...m });
  if (a.shots) await p.screenshot(path.join(a.shots, 'overflow-' + w + '-as-loaded.png'));
  if (!a['no-stress']) {
    const swapped = await stress({ LONG, sel: typeof a['stress-selector'] === 'string' ? a['stress-selector'] : null });
    await new Promise((r) => setTimeout(r, 300));
    const s = await measure(); runs.push({ width: w, mode: 'long-strings', swapped, ...s });
    if (a.shots) await p.screenshot(path.join(a.shots, 'overflow-' + w + '-long-strings.png'));
  }
}
await p.close();
let fails = 0;
for (const r of runs) {
  const bad = (r.pageOver > 1 ? 1 : 0) + r.sticks.length + r.cut.length;
  fails += bad;
  console.log((bad ? 'FAIL ' : 'ok   ') + r.width + 'px ' + r.mode + ': page overflow ' + r.pageOver + 'px, ' + r.sticks.length + ' past the edge, ' + r.cut.length + ' cut text, ' + r.truncated.length + ' ellipsis-truncated');
  for (const s of r.sticks.slice(0, 8)) console.log('    past edge: "' + s.label + '" right=' + s.right + ' at ' + s.where);
  for (const c of r.cut.slice(0, 8)) console.log('    cut text: "' + c.label + '" +' + c.over + 'px at ' + c.where);
}
finish('overflow', { target: a._[0], LONG, runs }, fails, runs.length + ' runs, ' + fails + ' problems', a.json);
