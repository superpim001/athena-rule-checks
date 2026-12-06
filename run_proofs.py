#!/usr/bin/env python3
"""run_proofs.py: runs each item's PASS test and FAIL test and saves stdout, stderr and exit code under proof/.
usage: run_proofs.py <run-id> <item> [item ...]     e.g.  run_proofs.py r1 1 2 3
Proof files: proof/NN-pass.txt and proof/NN-fail.txt (if a file already exists the run id is added: NN-pass.r2.txt).
Fixtures that a run creates go in fixtures/runs/<run-id>/ and artifacts in proof/artifacts/<run-id>/ (exclusive create, never overwritten, never deleted).
Cases are defined in cases/caseNN.py."""
import sys
sys.dont_write_bytecode = True
import os, subprocess, shlex, datetime, importlib.util, shutil
HERE = os.path.dirname(os.path.abspath(__file__)); PROOF = HERE + "/proof"; FX = HERE + "/fixtures"
PY = "python3 -B "

class Ctx:
    def __init__(self, run, item):
        self.run_id, self.item = run, item
        self.rdir = f"{FX}/runs/{run}"; self.art = f"{PROOF}/artifacts/{run}"
        os.makedirs(self.rdir, exist_ok=True); os.makedirs(self.art, exist_ok=True)
        self.records = {"pass": [], "fail": []}; self.setup_log = []; self.results = []
    def fx(self, rel): return f"{FX}/{rel}"
    def sh(self, name): return f"{HERE}/{name}"
    def write(self, rel, text):
        p = f"{self.rdir}/{rel}"; os.makedirs(os.path.dirname(p), exist_ok=True)
        with open(p, "x", encoding="utf-8") as f: f.write(text)
        self.setup_log.append(f"wrote fixture {p}"); return p
    def copy(self, src, dst_rel):
        dst = f"{self.rdir}/{dst_rel}"; os.makedirs(os.path.dirname(dst), exist_ok=True)
        if os.path.exists(dst): raise FileExistsError(dst)
        shutil.copy2(src, dst) if dst_rel.endswith(".keepmtime") else shutil.copyfile(src, dst)
        self.setup_log.append(f"copied {src} -> {dst}"); return dst
    def step(self, argv, stdin=None):
        """setup command (not graded); output goes into the next case record"""
        r = subprocess.run(argv, shell=isinstance(argv, str), capture_output=True, text=True, input=stdin)
        self.setup_log.append(f"setup $ {argv if isinstance(argv, str) else shlex.join(argv)}\n  exit {r.returncode}\n  " + (r.stdout + r.stderr).strip().replace("\n", "\n  ")[:1500])
        return r
    def run(self, kind, name, argv, expect, stdin=None):
        cmd = argv if isinstance(argv, str) else shlex.join(argv)
        r = subprocess.run(argv, shell=isinstance(argv, str), capture_output=True, text=True, input=stdin)
        ok = (r.returncode == 0) if expect == "zero" else (r.returncode != 0)
        rec = [f"=== CASE: {name}   (expect: exit {'0' if expect == 'zero' else 'nonzero'})", f"time: {datetime.datetime.now().astimezone().isoformat(timespec='seconds')}"]
        rec += self.setup_log; self.setup_log = []
        rec += [f"$ {cmd}", "--- stdout ---", r.stdout.rstrip(), "--- stderr ---", r.stderr.rstrip(), f"exit code: {r.returncode}", f"EXPECTED {expect} -> {'OK' if ok else 'UNEXPECTED'}", ""]
        self.records[kind].append("\n".join(rec)); self.results.append((kind, name, r.returncode, ok))
        return r

def load(item):
    p = f"{HERE}/cases/case{item:02d}.py"
    spec = importlib.util.spec_from_file_location(f"case{item:02d}", p); m = importlib.util.module_from_spec(spec); spec.loader.exec_module(m); return m

def main():
    run = sys.argv[1]; items = [int(x) for x in sys.argv[2:]]
    summary = []
    for it in items:
        ctx = Ctx(run, it); load(it).build(ctx)
        for kind in ("pass", "fail"):
            if not ctx.records[kind]: continue
            path = f"{PROOF}/{it:02d}-{kind}.txt"
            if os.path.exists(path): path = f"{PROOF}/{it:02d}-{kind}.{run}.txt"
            with open(path, "x", encoding="utf-8") as f: f.write("\n".join(ctx.records[kind]))
            print("wrote", path)
        for kind, name, code, ok in ctx.results:
            summary.append(f"item {it:02d} {kind:4} exit={code} {'OK' if ok else 'UNEXPECTED'}  {name}")
    print("\n".join(summary))
    sp = f"{PROOF}/SUMMARY-{run}-{'-'.join(f'{i:02d}' for i in items)}.txt"
    with open(sp, "x", encoding="utf-8") as f: f.write("\n".join(summary) + "\n")
    bad = [s for s in summary if "UNEXPECTED" in s]
    print("UNEXPECTED RESULTS:", len(bad)); return 1 if bad else 0
sys.exit(main())
