#!/usr/bin/env python3
"""14-writeup-check.py: item 14 (AT14). Field checks for three writeups. Checks fields only, never whether a finding is right.
usage:
  14-writeup-check.py critique <writeup.md>
      ship line:  Ready to ship: yes|no. <reason> (blocking N, should-fix N, N questions for a person).
      coverage line: "coverage: ..." that also says what was NOT reviewed (the word "not" must appear).
      ranked findings (numbered list under a "Findings" heading), each with: severity: blocking|should-fix|question, criterion:, capture:, location:,
      and exactly ONE label: "seen in capture" or "needs a real device". A "seen in capture" finding needs a capture path that EXISTS (relative paths are
      resolved from the writeup's folder). "needs a real device" may use capture: n/a. The N counts in the ship line must equal the severities listed.
      (Severity per finding is my reading of the ship-line counts; the rule file names criterion, capture, location, label.)
  14-writeup-check.py handoff <sheet.md> [--approval-quote-optional]
      S#/H#/R# codes present; every line with a code carries a value (number + unit) or [TBD]; an "approval:" line quoting Jose's yes that is found
      in the chat index (read-only); if the sheet has motion rows, the columns what moves, tier, curve, duration, interrupt, start, stagger, source, why exist.
  14-writeup-check.py motion-proof <report.md>
      a table with columns row | approved | measured | pass/fail; at least one row; every row has approved, a measured value (not blank or [TBD]) and PASS or FAIL.
rule: piano-coach-ui.md lines 47-49, 58, 73, 100-102; rules.md lines 30, 35, 36, 90, 92; piano-coach-ui.md line 37.
exit 0 PASS, 1 BLOCK, 2 usage, 3 approval quote could not be verified."""
import sys
sys.dont_write_bytecode = True
import os, re, argparse
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from _common import *
SHIP = re.compile(r"Ready to ship:\s*(yes|no)\.\s*\S.*\(\s*blocking\s+(\d+)\s*,\s*should-fix\s+(\d+)\s*,\s*(\d+)\s+questions?\s+for a person\s*\)\s*\.?\s*$", re.I | re.M)

def findings_block(t):
    m = re.search(r"^#{0,6}\s*\**findings\**\s*:?\s*$([\s\S]*?)(?=^#{1,6}\s|^\s*\**coverage|\Z)", t, re.I | re.M)
    return m.group(1) if m else ""

def critique(path):
    t = read_text(path); p = []; base = os.path.dirname(os.path.abspath(path))
    m = SHIP.search(t); b = s = q = None
    if not m: p.append("no ship line in the shape 'Ready to ship: no. <reason> (blocking N, should-fix N, N questions for a person).'")
    else: b, s, q = int(m.group(2)), int(m.group(3)), int(m.group(4))
    cov = re.search(r"^\s*(?:[-*]\s*)?\**coverage\**\s*:\s*(.+)$", t, re.I | re.M)
    if not cov: p.append("no 'coverage:' line (routes, widths, states reviewed, then what was not)")
    elif not re.search(r"\bnot\b|\bnone\b|nothing left out", cov.group(1), re.I): p.append("coverage line does not say what was NOT reviewed")
    blk = findings_block(t); items = re.split(r"(?m)^\s*\d+[.)]\s+", blk)[1:]
    if not items: p.append("no numbered findings under a 'Findings' heading")
    counts = {"blocking": 0, "should-fix": 0, "question": 0}
    for i, it in enumerate(items, 1):
        def field(k): 
            mm = re.search(rf"{k}\s*:\s*(\S[^\n]*)", it, re.I); return mm.group(1).strip() if mm else ""
        for k in ("criterion", "location"):
            if not field(k): p.append(f"finding {i}: no '{k}:'")
        sev = field("severity").lower().split()[0].strip(".,;") if field("severity") else ""
        if sev not in counts: p.append(f"finding {i}: severity must be blocking, should-fix or question")
        else: counts[sev] += 1
        seen, dev = bool(re.search(r"seen in capture", it, re.I)), bool(re.search(r"needs a real device", it, re.I))
        if seen == dev: p.append(f"finding {i}: needs exactly one label ('seen in capture' or 'needs a real device'); has {'both' if seen else 'neither'}")
        cap = field("capture").split()[0].strip("`'\".,;") if field("capture") else ""
        if not cap: p.append(f"finding {i}: no 'capture:' (a path, or n/a for needs a real device)")
        elif seen:
            cp = cap if os.path.isabs(cap) else os.path.join(base, cap)
            if not os.path.isfile(cp): p.append(f"finding {i}: capture file does not exist: {cap}")
        elif dev and cap.lower() not in ("n/a", "none", "na") and not os.path.isfile(cap if os.path.isabs(cap) else os.path.join(base, cap)):
            p.append(f"finding {i}: capture named but does not exist: {cap}")
    if m and items and (b, s, q) != (counts["blocking"], counts["should-fix"], counts["question"]):
        p.append(f"ship line counts (blocking {b}, should-fix {s}, questions {q}) do not match the findings listed ({counts['blocking']}, {counts['should-fix']}, {counts['question']})")
    return p, [f"{len(items)} finding(s) parsed"]

def handoff(path, need_quote):
    t = read_text(path); p = []; notes = []
    lines = [l for l in t.splitlines() if re.search(r"\b[SHR]\d+\b", l)]
    codes = {c[0] for l in lines for c in re.findall(r"\b([SHR])\d+\b", l)}
    for k in "SHR":
        if k not in codes: p.append(f"no {k}# measurement code in the sheet")
    for l in lines:
        if not re.search(r"\[TBD\]|\d+(?:\.\d+)?\s*(?:px|pt|rem|em|%|dp)\b", l, re.I): p.append(f"code with no value or [TBD]: {l.strip()[:90]}")
    if re.search(r"\bmotion\b", t, re.I):
        miss = [c for c in ("what moves", "tier", "curve", "duration", "interrupt", "start", "stagger", "source", "why") if not re.search(re.escape(c), t, re.I)]
        if miss: p.append(f"motion rows missing columns: {', '.join(miss)}")
    q = re.search(r"^\s*(?:[-*]\s*)?approval\s*:\s*[\"“](.{12,}?)[\"”]", t, re.I | re.M)
    unverified = False
    if need_quote:
        if not q: p.append("no 'approval: \"<Jose's exact words>\"' line (nothing goes to Maurice until Jose approves)")
        else:
            found, detail = verify_user_quote(q.group(1)); notes.append(f"approval quote: {detail}")
            if found is None: unverified = True
            elif not found: p.append("approval quote not found in the chat index")
    return p, notes, unverified

def motion(path):
    t = read_text(path); p = []; rows = [l for l in t.splitlines() if l.strip().startswith("|")]
    hdr = next((l for l in rows if re.search(r"row", l, re.I) and re.search(r"approved", l, re.I) and re.search(r"measured", l, re.I)), None)
    if not hdr: return ["no table with columns row | approved | measured | pass/fail"], []
    cols = [c.strip().lower() for c in hdr.strip().strip("|").split("|")]
    try: ia, im = [next(i for i, c in enumerate(cols) if k in c) for k in ("approved", "measured")]; ir = next(i for i, c in enumerate(cols) if "pass" in c or "result" in c)
    except StopIteration: return ["table has no pass/fail column"], []
    data = [r for r in rows[rows.index(hdr) + 1:] if not re.match(r"^\s*\|[\s:|-]+\|?\s*$", r)]
    if not data: p.append("table has no rows")
    for r in data:
        c = [x.strip() for x in r.strip().strip("|").split("|")]
        if len(c) <= max(ia, im, ir): p.append(f"short row: {r.strip()[:70]}"); continue
        if not c[ia]: p.append(f"row '{c[0]}': no approved value")
        if not c[im] or re.search(r"\[TBD\]|^n/?a$", c[im], re.I): p.append(f"row '{c[0]}': measured is blank/[TBD]/n-a")
        if not re.fullmatch(r"(?i)pass|fail", c[ir].strip("*` ")): p.append(f"row '{c[0]}': result must be PASS or FAIL")
    return p, [f"{len(data)} row(s)"]

def main():
    ap = argparse.ArgumentParser(); ap.add_argument("kind", choices=["critique", "handoff", "motion-proof"]); ap.add_argument("file"); ap.add_argument("--approval-quote-optional", action="store_true"); a = ap.parse_args(); name = "14 " + a.kind
    if not os.path.isfile(a.file): return finish(name, [f"file not found: {a.file}"], "")
    if a.kind == "critique": p, n = critique(a.file); return finish(name, p, "ship line, coverage and every finding have their fields", n)
    if a.kind == "motion-proof": p, n = motion(a.file) if True else ([], []); return finish(name, p, "every row has approved, measured, PASS/FAIL", n)
    p, n, unv = handoff(a.file, not a.approval_quote_optional)
    if unv and not p: print("RESULT 14 handoff: NOT VERIFIED (exit 3) - chat index unreadable; ask MOMO"); return PENDING
    return finish(name, p, "S#/H#/R# have values or [TBD]; approval quote verified", n)
sys.exit(main())
