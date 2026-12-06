#!/usr/bin/env python3
"""11-unslop-log.py: item 11 (AT9). Copy (captions, scripts, text) needs a wrapper log entry that the unslop pass was done on THAT version of the file.
usage:
  11-unslop-log.py record <copy-file> --notes <unslop-notes-file> [--log logs/unslop-log.tsv]
        run right after the unslop skill. notes = a non-empty file with what unslop changed or "nothing to change" (the diff or a short note).
        appends one tab line: time, sha256 of the copy, copy path, notes path, notes sha256. Append-only, never rewrites the log.
  11-unslop-log.py check [--report report.md] [--copy FILE ...] [--log ...]
        every copy file must have a log line whose sha256 equals the file as it is NOW (edit after unslop = needs a new record).
        --report: paths in the report whose file name has caption/script/copy/subtitle/.srt/.vtt are checked too. If the report says
        "unslop" but no copy file can be found or named, that is a BLOCK (a typed claim with nothing behind it).
What it proves: that a log entry exists for the exact file contents. It cannot prove the unslop skill really ran, or that the copy is good.
rule: Athena profile, Design pstack: "unslop: run it on every caption, script and piece of copy before Jose sees it." exit 0 PASS, 1 BLOCK, 2 usage."""
import sys
sys.dont_write_bytecode = True
import os, re, argparse, datetime
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from _common import *
COPYISH = re.compile(r"caption|script|copy|subtitle|\.srt$|\.vtt$", re.I)

def log_entries(log):
    out = {}
    if os.path.isfile(log):
        for l in read_text(log).splitlines():
            f = l.split("\t")
            if len(f) >= 5: out.setdefault(f[2], set()).add(f[1])
    return out

def main():
    ap = argparse.ArgumentParser(); ap.add_argument("cmd", choices=["record", "check"]); ap.add_argument("file", nargs="?")
    ap.add_argument("--notes"); ap.add_argument("--log", default=LOGS + "/unslop-log.tsv"); ap.add_argument("--report"); ap.add_argument("--copy", action="append", default=[]); a = ap.parse_args()
    name = "11 unslop " + a.cmd
    if a.cmd == "record":
        if not a.file or not os.path.isfile(a.file): return finish(name, ["copy file not found"], "")
        if not a.notes or not os.path.isfile(a.notes) or not read_text(a.notes).strip(): return finish(name, ["--notes must be an existing, non-empty file saying what unslop changed (or 'nothing to change')"], "")
        p = os.path.abspath(a.file); now = datetime.datetime.now().astimezone().isoformat(timespec="seconds")
        append_line(a.log, "\t".join([now, sha256_file(p), p, os.path.abspath(a.notes), sha256_file(a.notes)]))
        return finish(name, [], f"logged {p} at {now}")
    files = [os.path.abspath(f) for f in a.copy]; claims = False; notes = []
    if a.report:
        if not os.path.isfile(a.report): return finish(name, [f"report not found: {a.report}"], "")
        t = read_text(a.report); claims = bool(re.search(r"unslop", t, re.I))
        for p in re.findall(r"(/[^\s`'\"|)<>]+)", t):
            if COPYISH.search(os.path.basename(p)) and os.path.isfile(p) and p not in files: files.append(p)
    problems = []; ent = log_entries(a.log)
    for p in files:
        if p not in ent: problems.append(f"no unslop log entry for {p}")
        elif sha256_file(p) not in ent[p]: problems.append(f"{p} changed after its unslop log entry (sha256 differs): run unslop again and record")
        else: notes.append(f"logged and unchanged: {p}")
    if not files:
        if claims: problems.append("report says unslop ran but names no copy file with a log entry (a typed claim does not count)")
        else: notes.append("no copy files named in the report; nothing to check (limit: copy not named in the report is invisible here)")
    return finish(name, problems, "every copy file has an unslop log entry for its current contents", notes)
sys.exit(main())
