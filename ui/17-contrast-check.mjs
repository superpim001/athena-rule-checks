#!/usr/bin/env node
// 17-contrast-check.mjs <url|file> [--width 390] [--height 844] [--json out.json]
// Rule: every visible text reaches WCAG AA contrast against what is behind it: 4.5:1 body, 3:1 large (24px+, or 18.66px+ bold). Disabled controls are exempt. Text over an image or gradient is listed as needs-a-person, not passed.
// Source ideas (ui-skills.com review, Jose yes "All 13 (skip decks)" 2026-12-16): idea 1 (playbook, refactoring-ui 4.5:1), idea 7 (accesslint audit-and-fix, pbakaus/audit)
// Exit: 0 PASS, 1 BLOCK, 2 usage/input error. Read only: it never edits the page's source and never deletes.
import { args, openPage, finish, usage } from './_page.mjs';
const a = args(process.argv.slice(2), { width: 390, height: 844 });
if (!a._[0]) usage('17-contrast-check.mjs <url|file> [--width 390] [--height 844] [--json out.json]');
const p = await openPage(a._[0], a);
const rows = await p.evaluate(() => {
  const U = window.__uic; const out = [];
  for (const el of U.textEls()) {
    const s = getComputedStyle(el);
    const size = parseFloat(s.fontSize), weight = parseInt(s.fontWeight, 10) || 400;
    const large = size >= 24 || (size >= 18.66 && weight >= 700);
    const need = large ? 3 : 4.5;
    const fg = U.rgba(s.color); const bg = U.bgOf(el);
    const alpha = fg[3] * U.opacityChain(el);
    const fgOn = fg.slice(0, 3).map((v, i) => v * alpha + bg.rgb[i] * (1 - alpha));
    const r = U.ratio(fgOn, bg.rgb);
    const disabled = !!el.closest(':disabled,[aria-disabled="true"]');
    const rect = el.getBoundingClientRect();
    out.push({ where: U.sel(el), text: (el.innerText || '').trim().replace(/\s+/g, ' ').slice(0, 40), ratio: +r.toFixed(2), need,
      fg: U.hex(fgOn), bg: U.hex(bg.rgb), size, weight, disabled, unknown: bg.unknown, assumedWhite: bg.assumedWhite,
      box: [Math.round(rect.x), Math.round(rect.y), Math.round(rect.width), Math.round(rect.height)] });
  }
  return out;
});
await p.close();
const fails = rows.filter((r) => r.ratio < r.need && !r.disabled && !r.unknown);
const person = rows.filter((r) => r.unknown && r.ratio < r.need);
for (const r of fails) console.log('FAIL ' + r.ratio + ':1 (needs ' + r.need + ') ' + r.fg + ' on ' + r.bg + ' ' + r.size + 'px "' + r.text + '" at ' + r.where + ' box=' + r.box.join(','));
for (const r of person) console.log('NEEDS-A-PERSON ' + r.ratio + ':1 est. "' + r.text + '" (' + r.unknown + ')');
finish('contrast', { target: a._[0], width: +a.width, rows }, fails.length, rows.length + ' text items, ' + fails.length + ' below AA, ' + person.length + ' need a person', a.json);
