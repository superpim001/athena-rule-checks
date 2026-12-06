#!/usr/bin/env python3
"""13-ledger-check.py: item 13 (AT13). Idea-ledger rows, take-the-idea verdicts, and the model-download hard stop. READ-ONLY on the ledger.
usage (all take --file, default /home/box/shared/design-library/idea-ledger.md):
  13-ledger-check.py rows      [--rows-from N]        every idea row (# source | idea | landing file + section | status | last used) is complete:
        # is a number, source/idea/landing non-empty, landing names an absolute path, status starts with `done/tested: <log path that exists>`,
        `done/doc-only`, or `not done: <why>`. --rows-from N checks only rows numbered N and up (so old rows are not re-judged).
  13-ledger-check.py snapshot  --state s.json         remember the highest row number (refuses to overwrite)
  13-ledger-check.py verdict   <report.md> --state s.json
        if the report holds a take-the-idea verdict (take the idea / keeper / steal / adopt / copy an idea / "verdict: keep"), the ledger must have
        gained at least one NEW row since the snapshot, and every new row must pass the row check. (Counts rows, cannot tell WHICH idea a row is for.)
  13-ledger-check.py model     --name X               the model ledger has a row for X with source url, license, size, sha256 (or 'not published'), saved-to, ISO date, approved-by.
  13-ledger-check.py download-guard --model X -- <command ...>   (or without --model)
        if the command looks like a model download (curl/wget/git lfs/huggingface-cli/hf download/civitai or a .safetensors/.ckpt/.gguf/.onnx/.pt/.pth URL),
        it only runs when `model --name X` passes. Otherwise BLOCK and the command is NOT run.
Limit: only commands passed through the guard are seen; a direct wget from a shell is not. A net, not a lock.
rule: idea-ledger.md line 3 ("every take-the-idea verdict must add a row here naming its landing file"), idea-ledger.md line 263 ("no model is downloaded on any machine until its row here is filled in"), rules.md line 109.
exit 0 PASS, 1 BLOCK, 2 usage."""
import sys
sys.dont_write_bytecode = True
import os, re, json, argparse, subprocess
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from _common import *
LEDGER = SHARED + "/design-library/idea-ledger.md"
STATUS = re.compile(r"^(done/tested\s*:\s*(\S+).*|done/doc-only\b.*|not done\s*:\s*\S.*)$", re.I)

def cells(line): return [c.strip() for c in line.strip().strip("|").split("|")]

def sections(path):
    t = read_text(path); i = t.lower().find("## model ledger")
    return (t[:i] if i >= 0 else t), (t[i:] if i >= 0 else "")

def idea_rows(path):
    out = []
    for l in sections(path)[0].splitlines():
        if re.match(r"^\|\s*\d+\s*\|", l): out.append((int(re.match(r"^\|\s*(\d+)", l).group(1)), cells(l)))
    return out

def row_problems(num, c):
    p = []
    if len(c) != 6: return [f"row {num}: {len(c)} cells (need 6: #, source, idea, landing, status, last used)"]
    if not c[1]: p.append(f"row {num}: no source bookmark")
    if not c[2]: p.append(f"row {num}: no idea text")
    if not re.search(r"/[\w.-]+", c[3]): p.append(f"row {num}: landing cell names no file path")
    m = STATUS.match(c[4])
    if not m: p.append(f"row {num}: status '{c[4][:50]}' is not done/tested: <log>, done/doc-only, or not done: <why>")
    elif m.group(2) and not os.path.isfile(m.group(2).rstrip(".,;)")): p.append(f"row {num}: done/tested log does not exist: {m.group(2)}")
    return p

def model_problems(path, name):
    rows = [cells(l) for l in sections(path)[1].splitlines() if l.startswith("|") and name.lower() in l.split("|")[1].lower() and "---" not in l]
    if not rows: return [f"no model-ledger row for '{name}'"]
    c = rows[0]
    if len(c) < 8: return [f"model row for '{name}' has {len(c)} cells (need model, url, license, size, sha256, saved, date, approved-by)"]
    p = []
    if not re.match(r"https?://", c[1]): p.append("source url missing")
    if not c[2]: p.append("license (commercial ok?) missing")
    if not re.search(r"\d", c[3]): p.append("size missing")
    if not (re.search(r"\b[0-9a-f]{64}\b", c[4], re.I) or re.search(r"not published", c[4], re.I)): p.append("sha256 missing (64 hex, or the words 'not published')")
    if not c[5]: p.append("where it's saved missing")
    if not re.match(r"\d{4}-\d{2}-\d{2}", c[6]): p.append("date missing or not YYYY-MM-DD")
    if not c[7]: p.append("approved-by missing")
    return [f"model '{name}': {x}" for x in p]

DL = re.compile(r"\b(?:curl|wget|aria2c)\b|git\s+lfs|huggingface-cli|\bhf\s+download|civitai|\.(?:safetensors|ckpt|gguf|onnx|pth?)\b|from_pretrained", re.I)

def main():
    argv = sys.argv[1:]; cmd = []
    if "--" in argv: i = argv.index("--"); cmd = argv[i + 1:]; argv = argv[:i]
    ap = argparse.ArgumentParser(); ap.add_argument("sub", choices=["rows", "snapshot", "verdict", "model", "download-guard"]); ap.add_argument("report", nargs="?")
    ap.add_argument("--file", default=LEDGER); ap.add_argument("--rows-from", type=int, default=0); ap.add_argument("--state"); ap.add_argument("--name"); ap.add_argument("--model"); a = ap.parse_args(argv); name = "13 ledger " + a.sub
    if not os.path.isfile(a.file): return finish(name, [f"ledger not found: {a.file}"], "")
    if a.sub == "rows":
        rows = [(n, c) for n, c in idea_rows(a.file) if n >= a.rows_from]; p = []
        for n, c in rows: p += row_problems(n, c)
        return finish(name, p, f"{len(rows)} idea row(s) complete (rows from {a.rows_from})")
    if a.sub == "snapshot":
        if not a.state or os.path.exists(a.state): return finish(name, ["need a --state path that does not exist yet (never overwritten)"], "")
        top = max([n for n, _ in idea_rows(a.file)] or [0]); write_new(a.state, json.dumps({"file": a.file, "max_row": top}))
        return finish(name, [], f"snapshot: highest row {top}")
    if a.sub == "verdict":
        if not a.report or not os.path.isfile(a.report) or not a.state or not os.path.isfile(a.state): return finish(name, ["need <report.md> and an existing --state snapshot"], "")
        t = read_text(a.report); top = json.load(open(a.state))["max_row"]
        claim = re.search(r"take(?:n)? the idea|take ideas|\bkeepers?\b|\bsteal\b|\badopt(?:ed)?\b|copy an idea|verdict\s*:\s*keep", t, re.I)
        new = [(n, c) for n, c in idea_rows(a.file) if n > top]
        if not claim: return finish(name, [], "no take-the-idea verdict in the report, no row required")
        print(f"verdict wording found: '{claim.group(0)}'; new rows since snapshot: {[n for n, _ in new]}")
        p = [] if new else ["report holds a take-the-idea verdict but the ledger has no new row (a verdict without a row has not landed)"]
        for n, c in new: p += row_problems(n, c)
        return finish(name, p, f"{len(new)} new complete row(s) back the verdict")
    if a.sub == "model":
        if not a.name: return finish(name, ["--name required"], "")
        return finish(name, model_problems(a.file, a.name), f"model row for '{a.name}' is complete")
    if not cmd: return finish(name, ["no command after --"], "")
    line = " ".join(cmd)
    if not DL.search(line):
        print("command does not look like a model download; running it"); return subprocess.run(cmd).returncode
    print("command looks like a model download: " + line[:120])
    p = ["no --model given: fill the model-ledger row first, then pass --model <name>"] if not a.model else model_problems(a.file, a.model)
    code = finish(name, p, f"model row for '{a.model}' is complete; download allowed")
    if code != OK: print("command NOT run"); return code
    return subprocess.run(cmd).returncode
sys.exit(main())
