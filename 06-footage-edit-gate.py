#!/usr/bin/env python3
"""06-footage-edit-gate.py: item 6 (AT12). Wraps revision_check.py (unchanged) so footage edits keep a cut/keep ledger and revisions stay in scope.
usage:
  06-footage-edit-gate.py validate <ledger.json>
  06-footage-edit-gate.py compare  <old.json> <new.json> --scope seg3,seg4 [--layer captions]
  06-footage-edit-gate.py deliver  --video <edit.mp4> --ledger <ledger.json> [--old <old.json> --scope seg3 [--layer captions]]
        deliver is the gate before showing Jose an edit: the video must exist, a ledger must exist and validate
        (unique ids, in < out, no overlapping keeps, protected pauses kept, every cut has a why); with --old the revision
        may only change the named scope. A delivery with no ledger is blocked.
Tool used: /home/box/shared/skills-library/footage-edit/revision_check.py (read-only use). Wrapper deletes nothing.
Fail-closed: if the tool crashes (bad JSON / missing keys) that is a BLOCK, not a pass.
rule: rules.md line 24 (source-time cut/keep record, mark meaningful pauses protected) and rules.md line 25 (revision isolation). exit 0 PASS, 1 BLOCK, 2 usage."""
import sys
sys.dont_write_bytecode = True
import os, argparse, subprocess
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from _common import *
RC = SHARED + "/skills-library/footage-edit/revision_check.py"

def tool(args):
    r = subprocess.run(["python3", "-B", RC] + args, capture_output=True, text=True)
    out = (r.stdout + r.stderr).strip(); print(out)
    fails = [l[5:] for l in r.stdout.splitlines() if l.startswith("FAIL ")]
    # fail closed: only a clean exit 0 whose output says PASS counts as a pass; a crash (python also exits 1 on an uncaught error) is a BLOCK
    if r.returncode == 0 and r.stdout.strip().endswith("PASS") and not fails: return []
    if r.returncode == 1 and fails: return fails
    return [f"revision_check.py did not give a clean PASS/FAIL answer (exit {r.returncode}); ledger malformed? {(r.stderr.strip() or r.stdout.strip())[-160:]}"]

def need(paths):
    return [f"file not found: {p}" for p in paths if not os.path.isfile(p)]

def main():
    ap = argparse.ArgumentParser(); sub = ap.add_subparsers(dest="cmd", required=True)
    v = sub.add_parser("validate"); v.add_argument("ledger")
    c = sub.add_parser("compare"); c.add_argument("old"); c.add_argument("new"); c.add_argument("--scope", default=""); c.add_argument("--layer", default="")
    d = sub.add_parser("deliver"); d.add_argument("--video", required=True); d.add_argument("--ledger"); d.add_argument("--old"); d.add_argument("--scope", default=""); d.add_argument("--layer", default="")
    a = ap.parse_args()
    if a.cmd == "validate":
        p = need([a.ledger]) or tool(["validate", a.ledger]); return finish("06 validate", p, "ledger is valid")
    if a.cmd == "compare":
        p = need([a.old, a.new]) or tool(["compare", a.old, a.new, "--scope", a.scope] + (["--layer", a.layer] if a.layer else []))
        return finish("06 compare", p, "revision changed only the requested scope")
    p = need([a.video])
    if not a.ledger: p.append("no cut/keep ledger given: footage edits are not delivered without one (rules.md line 24)")
    elif not os.path.isfile(a.ledger): p.append(f"ledger not found: {a.ledger}")
    if not p:
        p = tool(["validate", a.ledger])
        if not p and a.old:
            if not a.scope: p.append("--old given without --scope: a revision must name what it may change")
            else: p = tool(["compare", a.old, a.ledger, "--scope", a.scope] + (["--layer", a.layer] if a.layer else []))
    return finish("06 deliver", p, "edit has a valid ledger" + (" and stayed in scope" if a.old else ""))
sys.exit(main())
