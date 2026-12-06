#!/usr/bin/env python3
"""09-library-add-check.py: item 9 (AT5). New library items need Jose's yes, relayed by MOMO. Detects after the fact; it does not lock the file.
usage:
  09-library-add-check.py snapshot [--library-dir D] [--state baseline.json]     remember today's library rows + how-to/inspiration file list (refuses to overwrite)
  09-library-add-check.py check    [--library-dir D] [--state baseline.json] [--approvals approvals.tsv] [--verify-chat]
defaults: D=/home/box/shared/design-library (READ ONLY here), state=state/library-baseline.json, approvals=state/library-approvals.tsv.
Row = a line of library.md that starts with "- " or contains " | " (headings ignored). File = any non-.bak file under how-to/ or inspiration/.
check blocks every NEW row or NEW file that no approval covers. A row that only edits an existing row (same first 40 chars) is a note, not a block.
approvals.tsv: tab-separated  date <TAB> title <TAB> Jose's quoted yes <TAB> relayed by  (the relayed-by cell must say MOMO; the quote must be 12+ chars).
A new row/file is covered when an approval's title appears in the row text (first 200 chars) or in the file path. --verify-chat also looks the quote up (read-only) in the chat index.
Limit: a wording change that crosses 40 chars can look new; a yes that does not use the item's title will miss. Same-user box: this reports, it cannot stop a write.
rule: library.md line 2 ("add only with jose's yes (passed on by MOMO)"), Athena profile "Shared files" and "Anti-jobs" ("Never add to the library unasked").
exit 0 PASS, 1 BLOCK, 2 usage."""
import sys
sys.dont_write_bytecode = True
import os, re, json, argparse
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from _common import *

def rows_of(libdir):
    p = os.path.join(libdir, "library.md")
    return [l.rstrip() for l in read_text(p).splitlines() if l.strip() and not l.lstrip().startswith("#") and (re.match(r"^\s*- ", l) or " | " in l)]

def files_of(libdir):
    out = []
    for sub in ("how-to", "inspiration"):
        for root, _, fs in os.walk(os.path.join(libdir, sub)):
            for f in fs:
                if ".bak" not in f: out.append(os.path.relpath(os.path.join(root, f), libdir))
    return sorted(out)

def load_approvals(path, verify):
    ok, notes = [], []
    if not os.path.isfile(path): return ok, [f"no approvals file at {path} (nothing is approved)"]
    for i, l in enumerate(read_text(path).splitlines(), 1):
        if not l.strip() or l.startswith("#"): continue
        f = l.split("\t")
        if len(f) < 4 or not f[1].strip() or len(f[2].strip().strip('"')) < 12 or "momo" not in f[3].lower():
            notes.append(f"approvals line {i} ignored (needs date, title, a 12+ char quoted yes, and 'MOMO' in relayed-by)"); continue
        if verify:
            found, detail = verify_user_quote(f[2])
            if not found: notes.append(f"approvals line {i} ignored: quote {detail}"); continue
        ok.append(f[1].strip().lower())
    return ok, notes

def main():
    ap = argparse.ArgumentParser(); ap.add_argument("cmd", choices=["snapshot", "check"]); ap.add_argument("--library-dir", default=SHARED + "/design-library")
    ap.add_argument("--state", default=STATE + "/library-baseline.json"); ap.add_argument("--approvals", default=STATE + "/library-approvals.tsv"); ap.add_argument("--verify-chat", action="store_true"); a = ap.parse_args()
    name = "09 library-add " + a.cmd
    if not os.path.isfile(os.path.join(a.library_dir, "library.md")): return finish(name, [f"no library.md in {a.library_dir}"], "")
    if a.cmd == "snapshot":
        if os.path.exists(a.state): return finish(name, [f"baseline already exists: {a.state} (never overwritten)"], "")
        rows, files = rows_of(a.library_dir), files_of(a.library_dir)
        write_new(a.state, json.dumps({"library_dir": a.library_dir, "rows": rows, "files": files}))
        return finish(name, [], f"baseline saved: {len(rows)} rows, {len(files)} files -> {a.state}")
    if not os.path.isfile(a.state): return finish(name, [f"no baseline at {a.state}; run snapshot first"], "")
    base = json.load(open(a.state)); brows = set(base["rows"]); bheads = {norm(r)[:40] for r in base["rows"]}
    cur, cfiles = rows_of(a.library_dir), files_of(a.library_dir)
    appr, notes = load_approvals(a.approvals, a.verify_chat); problems = []
    new_rows = [r for r in cur if r not in brows]; new_files = [f for f in cfiles if f not in set(base["files"])]
    for r in new_rows:
        if norm(r)[:40] in bheads: notes.append(f"edited existing row (not new): {r[:70]}"); continue
        if not any(t in norm(r)[:200] for t in appr): problems.append(f"NEW library row with no approval from Jose via MOMO: {r[:110]}")
    for f in new_files:
        if not any(t in f.lower() for t in appr): problems.append(f"NEW library file with no approval from Jose via MOMO: {f}")
    notes.append(f"compared {len(cur)} rows / {len(cfiles)} files against baseline of {len(brows)} rows / {len(base['files'])} files; {len(appr)} valid approval(s)")
    return finish(name, problems, "no unapproved library additions", notes)
sys.exit(main())
