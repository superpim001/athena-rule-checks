#!/usr/bin/env python3
"""10-taste-edits-check.py: item 10 (AT7). When Jose picks a different option than the one Athena recommended, taste-edits.md must get a dated line.
usage:
  10-taste-edits-check.py mark  <taste-edits.md> --state mark.json        call at the start of a turn; remembers the line count (refuses to overwrite)
  10-taste-edits-check.py check <taste-edits.md> --state mark.json --message "<Jose's message>" --recommended "<option label>" [--today YYYY-MM-DD]
Reads Jose's message for a pick ("option C", "style b", "go with version 2", "variant a" ...). Outcomes:
  no pick detected (e.g. "looks good")  -> PASS, no line required   (vague answers must not force a line)
  pick == recommended                   -> PASS, no line required   (the rule is for DIFFERENT picks)
  pick != recommended                   -> the file must have gained, since mark, at least one line that starts with a date (today by default),
                                           has 3+ ' | ' fields (date | proposed | chose | why), and names the chosen option.
Never writes the file. READ-ONLY on taste-edits.md (the real one is /workspace/notes/athena/taste-edits.md).
Limit: after 3 similar picks Athena should propose a taste note; counting 'similar' is judgment and is not checked here.
rule: Athena profile "Taste from edits (Jose, 2026-10-30)", rules.md line 113, motion-menu.md line 10. exit 0 PASS, 1 BLOCK, 2 usage."""
import sys
sys.dont_write_bytecode = True
import os, re, json, argparse, datetime
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from _common import *
PICK = re.compile(r"\b(?:option|style|version|variant|direction|mockup|mock)\s*#?\s*([1-9]|[a-d])\b", re.I)

def label(s):
    m = PICK.search(s)
    if m: return m.group(1).lower()
    m = re.fullmatch(r"\s*([1-9]|[a-d])\s*", s, re.I)
    return m.group(1).lower() if m else None

def main():
    ap = argparse.ArgumentParser(); ap.add_argument("cmd", choices=["mark", "check"]); ap.add_argument("file"); ap.add_argument("--state", required=True)
    ap.add_argument("--message"); ap.add_argument("--recommended", default=""); ap.add_argument("--today"); a = ap.parse_args(); name = "10 taste-edits " + a.cmd
    if not os.path.isfile(a.file): return finish(name, [f"file not found: {a.file}"], "")
    lines = read_text(a.file).splitlines()
    if a.cmd == "mark":
        if os.path.exists(a.state): return finish(name, [f"mark already exists: {a.state} (never overwritten)"], "")
        write_new(a.state, json.dumps({"file": os.path.abspath(a.file), "lines": len(lines), "sha_head": sha256_file(a.file)}))
        return finish(name, [], f"marked at {len(lines)} lines")
    if not os.path.isfile(a.state) or a.message is None: return finish(name, ["need an existing --state mark and --message"], "")
    mark = json.load(open(a.state)); picked, rec = label(a.message), label(a.recommended)
    print(f"message pick: {picked}; recommended: {rec}")
    if picked is None: return finish(name, [], "no option pick detected in the message, no line required")
    if picked == rec: return finish(name, [], "pick matched the recommendation, no line required")
    today = a.today or datetime.date.today().isoformat(); new = lines[mark["lines"]:]
    named = re.compile(rf"\b(?:option|style|version|variant|direction|mockup|mock)\s*#?\s*{re.escape(picked)}\b", re.I)
    good = [l for l in new if re.match(rf"^\s*{re.escape(today)}\b", l) and l.count(" | ") >= 2 and named.search(l)]
    print(f"new lines since mark: {len(new)}; qualifying: {len(good)}")
    if len(lines) < mark["lines"]: return finish(name, ["file got SHORTER since the mark (lines removed?)"], "")
    problems = [] if good else [f"Jose picked '{picked}' over recommended '{rec}' but taste-edits.md has no new dated line (start with {today}, 'date | proposed | chose | why', naming option {picked})"]
    return finish(name, problems, "a qualifying taste-edits line was added")
sys.exit(main())
