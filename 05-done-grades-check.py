#!/usr/bin/env python3
"""05-done-grades-check.py: item 5 (AT4). A report that says "done" must paste a pass/fail grade for EVERY item of the done checklist.
usage: 05-done-grades-check.py <report.md> [--checklist-dir DIR] [--checklist FILE] [--require-grades]
Which checklist: /home/box/shared/done-checklists/athena.md if it exists, else studio.md (the file Athena's profile names today).
Both names are checked every run (athena.md preferred), so a future rename does not break this. The chosen file is printed.
Blocks when the report claims done and: any item number is missing, any item is FAIL, or a line is ambiguous (both PASS and FAIL).
A report that does NOT claim done (e.g. "not done, item 4 FAIL") passes; --require-grades demands the full grade block regardless.
Grade formats understood: "1. ... PASS", "1: FAIL", "item 2 - PASS", "| 3 | ... | PASS |".
Cannot catch grades filled in by rote, only the missing/failed/ambiguous grade (same limit as Maurice's A8).
rule: Athena profile "Done checklist" and studio.md line 1 ("pass/fail each, paste grades in the report; any fail = not done"). exit 0 PASS, 1 BLOCK, 2 usage."""
import sys
sys.dont_write_bytecode = True
import os, re, argparse
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from _common import *

def resolve(dir_, explicit):
    if explicit: return explicit, f"explicit --checklist {explicit}"
    ath, stu = os.path.join(dir_, "athena.md"), os.path.join(dir_, "studio.md")
    if os.path.isfile(ath): return ath, f"athena.md EXISTS -> using {ath} (studio.md exists: {os.path.isfile(stu)})"
    if os.path.isfile(stu): return stu, f"athena.md not found -> using {stu}"
    return None, f"neither {ath} nor {stu} exists"

def claims_done(text):
    for m in re.finditer(r"\bdone\b", text, re.I):
        pre = text[max(0, m.start() - 16):m.start()].lower(); post = text[m.end():m.end() + 14].lower()
        if re.search(r"(not|isn't|isnt|n't|never|until|wasn't|aren't)\s+(yet\s+)?(be\s+)?$", pre): continue
        if re.match(r"[\s-]*checklists?\b", post): continue
        return True
    return False

def parse_grades(text):
    grades, amb = {}, set()
    for line in text.splitlines():
        m = re.match(r"^\s*(?:[-*>]\s*)?(?:item\s*)?(\d+)\s*[.:)\-\u2013]", line, re.I) or re.match(r"^\s*\|\s*(\d+)\s*\|", line)
        if not m: continue
        toks = {t.upper() for t in re.findall(r"\b(pass|fail)\b", line[m.end():], re.I)}
        n = int(m.group(1))
        if len(toks) == 2: amb.add(n)
        elif len(toks) == 1: grades[n] = toks.pop()
    return grades, amb

def main():
    ap = argparse.ArgumentParser(); ap.add_argument("report"); ap.add_argument("--checklist-dir", default=SHARED + "/done-checklists")
    ap.add_argument("--checklist"); ap.add_argument("--require-grades", action="store_true"); a = ap.parse_args(); name = "05-done-grades"
    if not os.path.isfile(a.report): return finish(name, [f"report not found: {a.report}"], "")
    cl, why = resolve(a.checklist_dir, a.checklist)
    print("checklist: " + why)
    if not cl or not os.path.isfile(cl): return finish(name, ["no done checklist file found"], "")
    items = [int(m.group(1)) for m in re.finditer(r"^\s*(\d+)\.\s+\S", read_text(cl), re.M)]
    text = read_text(a.report); grades, amb = parse_grades(text); claim = claims_done(text)
    print(f"checklist items: {items}; report grades: {dict(sorted(grades.items()))}; says done: {claim}")
    if not claim and not a.require_grades:
        return finish(name, [], "report does not claim done, nothing to block", ["a FAIL in a not-done report is fine"])
    problems = []
    for n in items:
        if n in amb: problems.append(f"item {n}: line has both PASS and FAIL (ambiguous)")
        elif n not in grades: problems.append(f"item {n}: no PASS/FAIL grade in the report")
        elif grades[n] == "FAIL": problems.append(f"item {n}: FAIL - any fail means it is not done")
    return finish(name, problems, f"all {len(items)} checklist items graded PASS ({os.path.basename(cl)})")
sys.exit(main())
