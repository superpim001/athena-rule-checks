#!/usr/bin/env node
// 18-tap-target-check.mjs <url|file> [--width 390] [--min 44] [--json out.json]
// Rule: every visible control (links, buttons, inputs, role=button...) is at least 44x44 CSS px. A link inside a sentence is listed as inline, not failed (WCAG exception). An invisible hit-area extension (::before, padding on a parent) can't be seen here: a fail there needs a person.
// Source ideas (ui-skills.com review, Jose yes "All 13 (skip decks)" 2026-12-16): idea 6 (pbakaus/adapt 44px, emilkowalski/mobile-native), idea 7 (accesslint touch targets)
// Exit: 0 PASS, 1 BLOCK, 2 usage/input error. Read only: it never edits the page's source and never deletes.
import { args, openPage, finish, usage } from './_page.mjs';
const a = args(process.argv.slice(2), { width: 390, height: 844, min: 44 });
if (!a._[0]) usage('18-tap-target-check.mjs <url|file> [--width 390] [--min 44] [--json out.json]');
const p = await openPage(a._[0], a);
const rows = await p.evaluate((min) => {
  const U = window.__uic; const out = [];
  for (const el of document.querySelectorAll(U.INTERACTIVE)) {
    if (!U.vis(el)) continue;
    if (el.closest('[aria-hidden="true"],[inert]')) continue;
    const r = el.getBoundingClientRect();
    const parentText = el.tagName === 'A' && el.parentElement && /^(P|LI|SPAN|TD|DD)$/.test(el.parentElement.tagName) &&
      el.parentElement.innerText.trim().length > (el.innerText || '').trim().length + 10;
    out.push({ where: U.sel(el), label: U.label(el), w: Math.round(r.width), h: Math.round(r.height), x: Math.round(r.x), y: Math.round(r.y),
      small: r.width < min - 0.5 || r.height < min - 0.5, inline: !!parentText, disabled: !!el.closest(':disabled,[aria-disabled="true"]') });
  }
  return out;
}, +a.min);
await p.close();
const fails = rows.filter((r) => r.small && !r.inline);
for (const r of fails) console.log('FAIL ' + r.w + 'x' + r.h + ' "' + r.label + '" at ' + r.where + ' (x=' + r.x + ' y=' + r.y + ')' + (r.disabled ? ' [disabled]' : ''));
for (const r of rows.filter((r) => r.small && r.inline)) console.log('INLINE ' + r.w + 'x' + r.h + ' "' + r.label + '" (link in a sentence, exempt)');
finish('tap-targets', { target: a._[0], width: +a.width, min: +a.min, rows }, fails.length, rows.length + ' controls, ' + fails.length + ' under ' + a.min + 'px', a.json);
