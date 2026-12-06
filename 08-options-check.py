#!/usr/bin/env python3
"""08-options-check.py: item 8 (AT8). A design / mock / motion-plan report must show Jose options, not one answer.
usage: 08-options-check.py <report.md> [--mockup file.html]
Report passes if ANY of these holds:
  - it names 2+ distinct labelled options: "option 1", "option B", "style a", "version 2", "variant 3", "direction c", "mockup 2" ...
  - it points at an existing options/variants sheet or file (name contains option/variant/sheet; .html files must really hold 2+ variant markers)
  - it has a line  "small edit: <reason of 8+ characters>"  (a tiny follow-up nudge does not need 3 versions; this is a known loophole, the reason is shown)
--mockup F.html additionally checks the mechanical part of the variants format: F is ONE file with 3+ numbered variants
  (data-variant="1", id="variant-2" ...). Whether the versions are "genuinely different" is taste and is NOT checked.
rule: Athena profile "Options" ("always show him options, even when your pick matched his last time"), rules.md line 40, rules.md line 45,
piano-coach-ui.md line 57. exit 0 PASS, 1 BLOCK, 2 usage."""
import sys
sys.dont_write_bytecode = True
import os, re, argparse
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from _common import *
LABEL = re.compile(r"\b(?:option|style|version|variant|direction|mockup|mock)\s*#?\s*([1-9]|[a-d])\b", re.I)
VARIANT = re.compile(r"""(?:data-variant\s*=\s*["']?(\w+)|id\s*=\s*["']variant[-_]?(\w+))""", re.I)

def variants_in(path):
    return {(m.group(1) or m.group(2)).lower() for m in VARIANT.finditer(read_text(path))}

def main():
    ap = argparse.ArgumentParser(); ap.add_argument("report"); ap.add_argument("--mockup"); a = ap.parse_args(); name = "08-options"
    if not os.path.isfile(a.report): return finish(name, [f"report not found: {a.report}"], "")
    text = read_text(a.report); problems, notes = [], []
    labels = {m.group(1).lower() for m in LABEL.finditer(text)}
    sheets = [p for p in re.findall(r"(/[^\s`'\"|)<>]+\.(?:png|jpg|jpeg|html|pdf))", text) if re.search(r"option|variant|sheet", os.path.basename(p), re.I) and os.path.isfile(p)]
    good_sheets = [p for p in sheets if not p.endswith(".html") or len(variants_in(p)) >= 2]
    small = re.search(r"^\s*(?:[-*]\s*)?small edit\s*:\s*(.{8,})$", text, re.I | re.M)
    if len(labels) >= 2: notes.append(f"options named: {sorted(labels)}")
    elif good_sheets: notes.append(f"options sheet/file referenced: {good_sheets[0]}")
    elif small: notes.append(f"small-edit exemption used, reason: {small.group(1).strip()[:80]} (loophole: a person should glance at this)")
    else: problems.append(f"fewer than 2 labelled options (found {sorted(labels) or 'none'}), no options sheet, and no 'small edit: <reason>' line: show Jose options")
    if a.mockup:
        if not os.path.isfile(a.mockup): problems.append(f"mockup file not found: {a.mockup}")
        else:
            v = variants_in(a.mockup)
            if len(v) < 3: problems.append(f"mockup file has {len(v)} numbered variant(s) {sorted(v)}; the variants format needs 3 in one file")
            else: notes.append(f"mockup holds variants {sorted(v)} in one file")
    return finish(name, problems, "options are shown", notes)
sys.exit(main())
