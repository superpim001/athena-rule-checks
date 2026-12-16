# Athena rules-to-checks: delivery pack, built 2026-12-03 (Jose via MOMO: "athena builds all 16 as-is")

Wrappers and small scripts only. The 5 existing tools (qa-sheets.sh, check-video.py, duck-mix.py, revision_check.py, render-gate.py) are called, never changed.
Nothing under /home/box/shared was edited. Nothing installed, sent, posted or uploaded. No script here deletes anything (see proof/no-delete-scan.txt).
Exit codes everywhere: 0 PASS, 1 BLOCK, 2 usage/input error, 3 not run / needs a person.
Run any script with no args or `-h` to see its usage line. Each script's header has the rule it enforces and its known limits.
Proofs: proof/NN-pass.txt and NN-fail.txt (final versions are the .r2 files for items 4, 5, 6, 13, 14). Fixtures: fixtures/. Per-run artifacts: proof/artifacts/.
Run all cases for an item again: `python3 -B run_proofs.py <new-run-id> <item numbers>` (never overwrites; adds a .<run> suffix).

| # | script | what it blocks |
|---|---|---|
| 1 | 01-attach-image-check.py | a picture that is not a real .jpg, or is over 5,000,000 bytes (optional --max-edge) |
| 2 | 02-contact-sheets.py make / check | a report with no -contact/-strip/-phone sheets, missing or stale (older than the mp4) sheets; wraps qa-sheets.sh |
| 3 | 03-making-of-check.py | making-of.mp4 missing, not 8-20 s, not h264, over 10,000,000 bytes, not 720 short side, not 9:16 (--square), no fresh contact sheet |
| 4 | 04-video-mix-gate.py video / mix / verify / report | video with a jump or bad tags (check-video.py); a mix outside -14 LUFS +-1 / TP -1 (duck-mix.py, then re-measured by the wrapper); a report with no matching pass log |
| 5 | 05-done-grades-check.py | a "done" report without a PASS grade on every item of the done checklist (athena.md if it exists, else studio.md) |
| 6 | 06-footage-edit-gate.py validate / compare / deliver | no ledger, protected reaction cut, a revision that changed more than the named scope, a crashing/malformed ledger (fail closed); wraps revision_check.py |
| 7 | 07-render-guard.py | page with non-deterministic code (render-gate.py); a full render without a 3-6 beat plan and Jose's verified yes; quick tests stay free |
| 8 | 08-options-check.py | a design report with fewer than 2 labelled options (small-edit exemption needs a reason); a mockup file with fewer than 3 variants |
| 9 | 09-library-add-check.py snapshot / check | new library rows or how-to/inspiration files with no approval line (quote + relayed by MOMO) |
| 10 | 10-taste-edits-check.py mark / check | Jose picked a different option than recommended and taste-edits.md got no dated line naming it |
| 11 | 11-unslop-log.py record / check | copy files with no unslop log entry for their current contents; a typed "unslop ran" claim |
| 12 | 12-local-only-scan.py | command logs calling paid/cloud generators (runway, replicate, fal, kling, ...) or uploading/posting off-box without a verified yes |
| 13 | 13-ledger-check.py rows / snapshot / verdict / model / download-guard | incomplete idea-ledger rows; a take-the-idea verdict with no new row; a model download with an empty model-ledger row (command not run) |
| 14 | 14-writeup-check.py critique / handoff / motion-proof | critique without ship line / coverage / finding fields / existing capture / label; handoff without S#/H#/R# values or [TBD] and a verified approval quote; motion table with blank measured or result |
| 15 | 15-phone-landing-check.py page / grades / landing | user-scalable=no, maximum-scale=1, ungated :hover, inputs under 16px, user-select none on body; phone-only PASS from a desktop window; landing directions that share a skeleton or overuse left/right columns |
| 16 | 16-no-app-edit-check.py snapshot / check / cmdlog | any added/removed/changed file in the app tree, git HEAD moving, a grok / Grok Build call, writes into the app trees. `routines` is a STUB (exit 3): pending Maurice's linter |

## Notes
- Item 5 checklist: at the start of the build only studio.md existed. At 18:00:49 today someone else renamed it to athena.md (same 6 items). The script prefers athena.md and falls back to studio.md; all real-file proofs used athena.md, the fallback is proven with a fixture folder.
- Item 16: piano-coach is not a git repo on this box, so the check uses a file manifest (size + mtime), not `git status`.
- Item 13: `rows` on the whole real idea-ledger flags 46 existing rows (37 use other wording such as "pass, opt-in", 9 have no file path in the landing cell). Use `--rows-from <first new row>` going forward. See proof/13-info-real-ledger-all-rows.r2.txt.
- Item 12: the "yes clears a flagged line" path is proven only up to the chat-index lookup (no real Jose quote naming a paid tool exists to test it with).
- These are nets and format checks. A bot can skip running them. Taste is not checked anywhere.

## ui-skills checks (ui/, branch ui-skills-checks, 2026-12-16; waits on Jose's yes)

From the ui-skills.com review, Jose via MOMO: "All 13 (skip decks)". Dependency-free: Node 24 (built-in fetch + WebSocket) driving the box's headless Chrome over CDP, and python3 stdlib. Same exit codes: 0 PASS, 1 BLOCK, 2 usage. Read only; nothing deletes. Chrome's profile goes in `$UI_CHECK_WORK` (default /tmp/athena-ui-checks/chrome-profile) and is reused.

| # | script | what it blocks | idea |
|---|---|---|---|
| 17 | ui/17-contrast-check.mjs <url> | visible text under WCAG AA (4.5:1, 3:1 large); text over an image prints NEEDS-A-PERSON | 1, 7 |
| 18 | ui/18-tap-target-check.mjs <url> | controls under 44x44 px (links inside sentences exempt) | 6, 7 |
| 19 | ui/19-focus-style-check.mjs <url> | a control reached by Tab with no visible change (outline none and nothing else) | 7 |
| 20 | ui/20-overflow-check.mjs <url> | sideways scroll, elements past the edge, text cut with no ellipsis, at 320 and 390, as loaded and with long strings | 6 |
| 21 | ui/21-motion-lint.py <files/folders> | transition: all, UI motion over 300 ms, ease-in, scale(0); layout-property transitions are notes | 9 |
| 22 | ui/22-caption-safe-zone.py <boxes.json> | 9:16 text outside 13-80% height, in the right 140 px lane of the lower half, two big embeds at once | 12 |
| 23 | ui/23-type-scale-check.mjs <url> | visible text under 12 px; off-scale sizes and more than 7 sizes are notes | 1, 6 |

Tests: `bash tests/ui/run-tests.sh` (good fixture passes, bad fixture blocks with the expected FAIL count, no args exits 2). Logs in tests/ui/logs/.
Known limits: contrast composites ancestor backgrounds only (overlapping siblings and images need a person); tap size can't see invisible hit-area extensions; focus check compares the element and its parent only; motion lint is a line-by-line text scan.
