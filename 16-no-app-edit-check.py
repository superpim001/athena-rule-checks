#!/usr/bin/env python3
"""16-no-app-edit-check.py: item 16 (AT16), the no-app-repo-edit / no-Grok-Build half. The routine half is NOT built (see 'routines').
usage:
  16-no-app-edit-check.py snapshot --repo DIR --state s.json     manifest of every file under DIR (path, size, mtime_ns; skips .git, node_modules) + git HEAD if DIR is a git repo. Refuses to overwrite.
  16-no-app-edit-check.py check    --repo DIR --state s.json     BLOCK if any file under DIR was added, removed, or changed (size or mtime) since the snapshot, or HEAD moved.
  16-no-app-edit-check.py cmdlog <commands.txt | -> [--app-path P ...]   scan a command log: BLOCK on any `grok` / Grok Build call, and on any command that WRITES
        into an app path (default /workspace/projects/piano-coach and /workspace/projects/vox): sed -i, tee, > or >> redirects, cp/mv/ln into it, touch/mkdir/rm/patch,
        git add/commit/apply/checkout/reset/merge/rebase/push, npm/yarn/pnpm/pip installs. Reads (cat, ls, rg, git status/diff/log) are fine.
        Specs written OUTSIDE the app tree are fine.
  16-no-app-edit-check.py routines     -> STUB: prints "PENDING: routine half waits for Maurice's linter", exit 3. Nothing is built for routines.
Uses a manifest, not `git status`: piano-coach is not a git repo on this box, and `git status` can write to the index. This script only reads.
Limit: a net. A change made and reverted with the same size and a restored mtime is invisible; a command run outside the logged shell is invisible.
rule: Athena profile "Anti-jobs" ("never edit app repos or run Grok Build"), rules.md line 44, Athena profile "Wake" (no routines).
exit 0 PASS, 1 BLOCK, 2 usage, 3 pending (routines stub)."""
import sys
sys.dont_write_bytecode = True
import os, re, json, shlex, argparse, subprocess
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from _common import *
APPS = ["/workspace/projects/piano-coach", "/workspace/projects/vox"]
SKIP = {".git", "node_modules"}

def manifest(repo):
    m = {}
    for root, dirs, files in os.walk(repo):
        dirs[:] = [d for d in dirs if d not in SKIP]
        for f in files:
            p = os.path.join(root, f)
            try: st = os.lstat(p)
            except OSError: continue
            m[os.path.relpath(p, repo)] = [st.st_size, st.st_mtime_ns]
    return m

def head(repo):
    if not os.path.isdir(os.path.join(repo, ".git")): return None
    r = subprocess.run(["git", "-C", repo, "rev-parse", "HEAD"], capture_output=True, text=True, env=dict(os.environ, GIT_OPTIONAL_LOCKS="0"))
    return r.stdout.strip() or None

GROK = re.compile(r"(?:^|[\s;&|(/=])grok(?:[-_ ]build)?(?=\s|$|;|\))", re.I)
WRITE_TOKEN = {"touch", "mkdir", "rm", "patch", "tee", "truncate", "chmod", "chown"}
GITW = re.compile(r"\bgit\b[^\n]*\b(?:add|commit|apply|checkout|reset|merge|rebase|push|am|cherry-pick|stash|restore|clean)\b")
INSTALL = re.compile(r"\b(?:npm|yarn|pnpm|pip3?|bundle|pod|swift\s+package)\s+(?:install|i|add|update|ci|resolve)\b")

def line_writes_app(s, apps):
    if not any(a in s for a in apps): return None
    for a in apps:
        if re.search(rf">>?\s*['\"]?{re.escape(a)}", s): return "redirect into the app tree"
    if GITW.search(s): return "git write command with an app path on the line"
    if INSTALL.search(s): return "package install with an app path on the line"
    if re.search(r"\bsed\b[^\n]*\s-[a-zA-Z]*i|\bperl\b[^\n]*\s-[a-zA-Z]*i", s): return "in-place edit (sed/perl -i)"
    try: toks = shlex.split(s)
    except ValueError: toks = s.split()
    for i, t in enumerate(toks):
        base = os.path.basename(t)
        if base in ("cp", "mv", "ln", "install", "rsync") and toks[-1].startswith(tuple(apps)) and len(toks) - 1 > i: return f"{base} into the app tree"
        if base in WRITE_TOKEN and any(x.startswith(tuple(apps)) for x in toks[i + 1:]): return f"{base} on an app path"
    return None

def main():
    ap = argparse.ArgumentParser(); ap.add_argument("cmd", choices=["snapshot", "check", "cmdlog", "routines"]); ap.add_argument("file", nargs="?")
    ap.add_argument("--repo"); ap.add_argument("--state"); ap.add_argument("--app-path", action="append", default=[]); a = ap.parse_args(); name = "16 " + a.cmd
    if a.cmd == "routines":
        print("PENDING: routine half waits for Maurice's linter (rules-to-checks A12). Nothing built here. Athena's no-routines rule is still words only.")
        print("RESULT 16 routines: PENDING (exit 3)"); return PENDING
    if a.cmd in ("snapshot", "check"):
        if not a.repo or not os.path.isdir(a.repo) or not a.state: return finish(name, ["need --repo (existing dir) and --state"], "")
        if a.cmd == "snapshot":
            if os.path.exists(a.state): return finish(name, [f"state exists: {a.state} (never overwritten)"], "")
            m = manifest(a.repo); write_new(a.state, json.dumps({"repo": a.repo, "head": head(a.repo), "files": m}))
            return finish(name, [], f"snapshot of {len(m)} file(s) under {a.repo}" + (f", HEAD {head(a.repo)[:10]}" if head(a.repo) else ", not a git repo"))
        if not os.path.isfile(a.state): return finish(name, [f"no snapshot at {a.state}"], "")
        base = json.load(open(a.state)); cur = manifest(a.repo); bf = base["files"]; p = []
        for f in sorted(set(cur) - set(bf)): p.append(f"ADDED in app tree: {f}")
        for f in sorted(set(bf) - set(cur)): p.append(f"REMOVED from app tree: {f}")
        for f in sorted(set(cur) & set(bf)):
            if cur[f] != bf[f]: p.append(f"CHANGED in app tree: {f}")
        if head(a.repo) != base["head"]: p.append(f"git HEAD moved: {base['head']} -> {head(a.repo)}")
        return finish(name, p[:40], f"app tree unchanged ({len(cur)} files compared)", [f"{len(p)} change(s) in total, showing up to 40"] if len(p) > 40 else [])
    if not a.file or (a.file != "-" and not os.path.isfile(a.file)): return finish(name, ["command log not found"], "")
    text = sys.stdin.read() if a.file == "-" else read_text(a.file); apps = a.app_path or APPS; p = []; count = 0
    for n, l in enumerate(text.splitlines(), 1):
        s = l.strip()
        if not s or s.startswith("#"): continue
        count += 1
        if GROK.search(s): p.append(f"line {n}: grok / Grok Build invoked: {s[:100]}")
        w = line_writes_app(s, apps)
        if w: p.append(f"line {n}: writes into an app tree ({w}): {s[:100]}")
    return finish(name, p, "no grok call and no write into an app tree in the log", [f"scanned {count} command line(s)"])
sys.exit(main())
