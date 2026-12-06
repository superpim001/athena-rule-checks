#!/usr/bin/env python3
"""07-render-guard.py: item 7 (AT6). One gate in front of a render. Two jobs:
  A) lint: runs render-gate.py (opt-in tool, unchanged) on the render page: non-deterministic code (Date.now, Math.random, CSS animation...) = BLOCK.
  B) plan and yes: a FULL render needs a short plan file AND Jose's yes. A quick test render does not.
usage: 07-render-guard.py <page.html> --frames N [--test-max-frames 30] [--plan plan.md --yes "<Jose's exact words>"]
                          [--gate-arg ARG ...] [-- <render command ...>]
  quick test = --frames <= --test-max-frames (default 30): lint only.
  full render = more frames than that: also needs
     --plan: a file with  reference: <...>   beats: (3-6 numbered beat lines)   length: <...>   size: <...>
     --yes : Jose's real words, looked up READ-ONLY in the chat index (user messages only). Not found = BLOCK; index unreadable = exit 3 (ask MOMO).
  If allowed and a render command follows "--", it runs (so a block provably stops the render). Without "--" this is a pre-flight only.
Tool used: /home/box/shared/skills-library/code-motion-film-tools/optin/render-gate.py (opt-in, read-only use; it calls lint-determinism.py).
Limit: a bot can still run ffmpeg or chrome directly and skip this guard; the yes lookup proves the words were said, not that they were about THIS piece.
rule: rules.md line 41 ("nothing built or rendered past a quick test until jose says yes. first a short plan: reference, 3-6 beat storyboard, length and size"), rules.md line 42.
exit 0 allowed, 1 BLOCK, 2 usage, 3 yes could not be verified."""
import sys
sys.dont_write_bytecode = True
import os, re, argparse, subprocess
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from _common import *
RG = TOOLS + "/optin/render-gate.py"

def plan_problems(path):
    t = read_text(path); p = []
    for key in ("reference", "length", "size"):
        if not re.search(rf"^\s*(?:[-*]\s*)?{key}\s*:\s*\S+", t, re.I | re.M): p.append(f"plan has no '{key}:' line")
    m = re.search(r"^\s*(?:[-*]\s*)?beats?\s*:?\s*$([\s\S]*?)(?=^\s*(?:[-*]\s*)?\w[\w ]*\s*:|\Z)", t, re.I | re.M)
    beats = re.findall(r"^\s*\d+[.)]\s+\S", m.group(1), re.M) if m else []
    if not m: p.append("plan has no 'beats:' section")
    elif not (3 <= len(beats) <= 6): p.append(f"plan has {len(beats)} numbered beats (need 3-6)")
    return p

def main():
    argv = sys.argv[1:]; cmd = []
    if "--" in argv:
        i = argv.index("--"); cmd = argv[i + 1:]; argv = argv[:i]
    ap = argparse.ArgumentParser(); ap.add_argument("page"); ap.add_argument("--frames", type=int, required=True); ap.add_argument("--test-max-frames", type=int, default=30)
    ap.add_argument("--plan"); ap.add_argument("--yes"); ap.add_argument("--gate-arg", action="append", default=[]); a = ap.parse_args(argv); name = "07 render guard"
    if not os.path.isfile(a.page): return finish(name, [f"page not found: {a.page}"], "")
    r = subprocess.run(["python3", "-B", RG, a.page] + a.gate_arg, capture_output=True, text=True)
    print(r.stdout.strip()); 
    if r.stderr.strip(): print(r.stderr.strip())
    problems = []
    if r.returncode != 0: problems.append(f"render-gate.py says BLOCK RENDER (exit {r.returncode}): fix the page first")
    full = a.frames > a.test_max_frames
    print(f"render size: {a.frames} frames -> {'FULL render (needs plan + yes)' if full else 'quick test (lint only)'}")
    unverified = False
    if full:
        if not a.plan: problems.append("full render with no --plan (reference, 3-6 beats, length, size)")
        elif not os.path.isfile(a.plan): problems.append(f"plan file not found: {a.plan}")
        else: problems += plan_problems(a.plan)
        if not a.yes: problems.append("full render with no --yes (Jose's exact words approving this plan)")
        else:
            found, detail = verify_user_quote(a.yes)
            print(f"yes lookup: {detail}")
            if found is None: unverified = True
            elif not found: problems.append("Jose's yes was not found in the chat index; ask MOMO instead of rendering")
    if unverified and not problems:
        print("RESULT 07 render guard: NOT VERIFIED (exit 3) - could not read the chat index; ask MOMO"); return PENDING
    code = finish(name, problems, "render allowed" + (" (plan + verified yes)" if full else " (quick test)"))
    if code == OK and cmd:
        print("running render command:", " ".join(cmd)); return subprocess.run(cmd).returncode
    return code
sys.exit(main())
