#!/usr/bin/env node
// 23-type-scale-check.mjs <url|file> [--width 390] [--min 12] [--max-sizes 7] [--json out.json]
// Rule: visible text is never under 12px on a phone, and a screen uses a small, fixed set of sizes. Sizes off the refactoring-ui scale (12 14 16 18 20 24 30 36 48 60 72) and more than 7 distinct sizes are listed as notes, not fails.
// Source ideas (ui-skills.com review, Jose yes "All 13 (skip decks)" 2026-12-16): idea 1 (s0xdk/refactoring-ui type scale, playbook), idea 6 (pbakaus/adapt)
// Exit: 0 PASS, 1 BLOCK, 2 usage/input error. Read only: it never edits the page's source and never deletes.
import { args, openPage, finish, usage } from './_page.mjs';
const a = args(process.argv.slice(2), { width: 390, height: 844, min: 12, 'max-sizes': 7 });
if (!a._[0]) usage('23-type-scale-check.mjs <url|file> [--width 390] [--min 12] [--max-sizes 7] [--json out.json]');
const SCALE = [12, 14, 16, 18, 20, 24, 30, 36, 48, 60, 72];
const p = await openPage(a._[0], a);
const rows = await p.evaluate(() => window.__uic.textEls().map((el) => {
  const s = getComputedStyle(el);
  return { size: +parseFloat(s.fontSize).toFixed(2), weight: s.fontWeight, family: s.fontFamily.split(',')[0].replace(/["']/g, ''), text: (el.innerText || '').trim().replace(/\s+/g, ' ').slice(0, 32), where: window.__uic.sel(el) };
}));
await p.close();
const sizes = {};
for (const r of rows) sizes[r.size] = (sizes[r.size] || 0) + 1;
const small = rows.filter((r) => r.size < +a.min - 0.01);
const off = Object.keys(sizes).map(Number).filter((s) => !SCALE.includes(Math.round(s)));
for (const r of small) console.log('FAIL ' + r.size + 'px "' + r.text + '" at ' + r.where);
console.log('sizes in use: ' + Object.entries(sizes).sort((x, y) => +x[0] - +y[0]).map(([s, c]) => s + 'px x' + c).join(', '));
if (off.length) console.log('NOTE off-scale sizes: ' + off.join(', '));
if (Object.keys(sizes).length > +a['max-sizes']) console.log('NOTE ' + Object.keys(sizes).length + ' distinct sizes (more than ' + a['max-sizes'] + ')');
console.log('families: ' + [...new Set(rows.map((r) => r.family))].join(', '));
finish('type-scale', { target: a._[0], width: +a.width, sizes, rows }, small.length, rows.length + ' text items, ' + Object.keys(sizes).length + ' sizes, ' + small.length + ' under ' + a.min + 'px', a.json);
