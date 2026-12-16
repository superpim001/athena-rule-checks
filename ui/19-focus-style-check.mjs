#!/usr/bin/env node
// 19-focus-style-check.mjs <url|file> [--width 1280] [--max 80] [--json out.json]
// Rule: pressing Tab must show where focus is. For each control reached by Tab, something visible has to change on it or its parent (outline, box-shadow ring, border, background, text colour or underline). 'outline: none' with nothing in its place is a fail.
// Source ideas (ui-skills.com review, Jose yes "All 13 (skip decks)" 2026-12-16): idea 7 (accesslint keyboard and focus checks, pbakaus/audit), idea 1 (baseline-ui accessible primitives)
// Exit: 0 PASS, 1 BLOCK, 2 usage/input error. Read only: it never edits the page's source and never deletes.
import { args, openPage, finish, usage, sleep } from './_page.mjs';
const a = args(process.argv.slice(2), { width: 1280, height: 800, max: 80 });
if (!a._[0]) usage('19-focus-style-check.mjs <url|file> [--width 1280] [--max 80] [--json out.json]');
const p = await openPage(a._[0], a);
const n = await p.evaluate(() => {
  const U = window.__uic;
  const pick = (el) => { const s = getComputedStyle(el); return [s.outlineStyle + ' ' + s.outlineWidth + ' ' + s.outlineColor, s.boxShadow, s.borderColor, s.backgroundColor, s.color, s.textDecorationLine]; };
  let i = 0;
  for (const el of document.querySelectorAll(U.INTERACTIVE)) {
    el.setAttribute('data-uic-i', String(i++));
    el.__uicBefore = pick(el); el.__uicParent = el.parentElement ? pick(el.parentElement) : null;
  }
  if (document.activeElement && document.activeElement.blur) document.activeElement.blur();
  return i;
});
const seen = new Map();
for (let step = 0; step < Math.min(+a.max, n + 5); step++) {
  await p.key('Tab', 'Tab', 9);
  await sleep(180);
  const r = await p.evaluate(() => {
    const U = window.__uic; const el = document.activeElement;
    if (!el || el === document.body || !el.hasAttribute('data-uic-i')) return null;
    const pick = (e) => { const s = getComputedStyle(e); return [s.outlineStyle + ' ' + s.outlineWidth + ' ' + s.outlineColor, s.boxShadow, s.borderColor, s.backgroundColor, s.color, s.textDecorationLine]; };
    const now = pick(el); const names = ['outline', 'box-shadow', 'border', 'background', 'color', 'underline'];
    const changed = names.filter((_, i) => now[i] !== el.__uicBefore[i]);
    const s = getComputedStyle(el);
    const outlineShows = s.outlineStyle !== 'none' && parseFloat(s.outlineWidth) > 0;
    const parentNow = el.parentElement ? pick(el.parentElement) : null;
    const parentChanged = parentNow && el.__uicParent ? names.filter((_, i) => parentNow[i] !== el.__uicParent[i]) : [];
    return { i: el.getAttribute('data-uic-i'), where: U.sel(el), label: U.label(el), visibleFocus: outlineShows || changed.length > 0 || parentChanged.length > 0,
      outlineShows, changed, parentChanged, focusVisible: el.matches(':focus-visible'), vis: U.vis(el) };
  });
  if (!r) continue;
  if (seen.has(r.i)) break;
  seen.set(r.i, r);
}
await p.close();
const rows = [...seen.values()].filter((r) => r.vis);
const fails = rows.filter((r) => !r.visibleFocus);
for (const r of fails) console.log('FAIL no visible focus on "' + r.label + '" at ' + r.where);
if (!rows.length) console.log('NOTE Tab reached no visible control');
finish('focus-style', { target: a._[0], controls: n, rows }, fails.length, n + ' controls, ' + rows.length + ' reached by Tab, ' + fails.length + ' with no visible focus', a.json);
