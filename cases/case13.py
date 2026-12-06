import os
HEAD = "# idea ledger\n\n| # | source bookmark | idea | landing file + section | status | last used |\n|---|---|---|---|---|---|\n"
GOOD = "| 1 | #1 [x](https://x.com/a) | free CC0 3D icons | /home/box/shared/design-library/library.md line 17 | done/doc-only | - |\n"
MH = "\n## model ledger\n\n| model | source url | license (commercial ok?) | size | sha256 | where it's saved | date | approved-by | status |\n|---|---|---|---|---|---|---|---|---|\n"
FULLM = "| FakeNet (test model) | https://huggingface.co/x/fakenet/fakenet.safetensors | MIT, commercial ok | 1,000 bytes | " + "ab"*32 + " | /tmp/models/fakenet.safetensors | 2026-12-03 | Jose via MOMO (fixture) | planned |\n"
EMPTYM = "| EmptyNet (test model) | | | | | | | | |\n"
def build(c):
    S = c.sh("13-ledger-check.py"); real = "/home/box/shared/design-library/idea-ledger.md"
    ok = c.write("ledger-ok.md", HEAD + GOOD + "| 2 | #2 | tested idea | /home/box/shared/design-library/rules.md line 5 | done/tested: /home/box/shared/skills-library/code-motion-film-tools/tests/logs/test_qa.log | - |\n" + MH + FULLM + EMPTYM)
    c.run("pass", "ledger rows complete (done/doc-only and done/tested with a real log)", f"python3 -B {S} rows --file {ok}", "zero")
    st = f"{c.rdir}/snap.json"; c.step(f"python3 -B {S} snapshot --file {ok} --state {st}")
    rep = c.write("rep-verdict.md", "Verdict: take the idea (keeper).\n")
    after = c.write("ledger-after.md", open(ok).read().replace("\n## model ledger", "| 3 | #3 | new keeper idea | /home/box/shared/design-library/rules.md line 9 | done/doc-only | - |\n\n## model ledger", 1))
    c.run("pass", "verdict AND a new complete row since the snapshot", f"python3 -B {S} verdict {rep} --file {after} --state {st}", "zero")
    c.run("pass", "model row is complete (fixture ledger)", f"python3 -B {S} model --file {ok} --name FakeNet", "zero")
    flag = f"{c.rdir}/dl-ran.flag"
    c.run("pass", "download-guard: complete model row -> allowed, command runs", f"python3 -B {S} download-guard --file {ok} --model FakeNet -- /usr/bin/touch {flag} fakenet.safetensors", "zero")
    c.step(f"test -e {flag} && echo 'flag exists: command ran (good)' || echo 'flag absent (unexpected)'")
    c.run("pass", "REAL ledger: BiRefNet model row is complete (read-only)", f"python3 -B {S} model --file {real} --name BiRefNet", "zero")
    bad = c.write("ledger-bad.md", HEAD + GOOD + "| 2 | #2 | no landing | nowhere | done/tested: /nope/no.log | - |\n| 3 | | idea with no source | /home/box/shared/x.md | maybe later | - |\n" + MH)
    c.run("fail", "ledger rows with no path, a missing log, no source, and a made-up status", f"python3 -B {S} rows --file {bad}", "nonzero")
    c.run("fail", "verdict in the report but NO new ledger row", f"python3 -B {S} verdict {rep} --file {ok} --state {st}", "nonzero")
    c.run("fail", "model row exists but is empty", f"python3 -B {S} model --file {ok} --name EmptyNet", "nonzero")
    flag2 = f"{c.rdir}/dl-must-not-run.flag"
    c.run("fail", "download-guard: empty model row -> BLOCK, command not run", f"python3 -B {S} download-guard --file {ok} --model EmptyNet -- /usr/bin/touch {flag2} emptynet.safetensors", "nonzero")
    c.run("fail", "download-guard: no --model at all -> BLOCK", f"python3 -B {S} download-guard --file {ok} -- /usr/bin/touch {flag2} wget https://example.com/m.safetensors", "nonzero")
    c.step(f"test -e {flag2} && echo 'FLAG EXISTS: download ran (bad)' || echo 'flag absent: download command did not run (good)'")
    c.run("fail", "download-guard: model with no row at all", f"python3 -B {S} download-guard --file {ok} --model GhostNet -- /usr/bin/touch {flag2} ghostnet.ckpt", "nonzero")
