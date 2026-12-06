import os, subprocess
def build(c):
    S = c.sh("16-no-app-edit-check.py"); g = ["git", "-c", "user.name=fixture", "-c", "user.email=fixture@example.invalid"]
    def mkrepo(name):
        d = f"{c.rdir}/{name}"; os.makedirs(d); open(f"{d}/App.swift", "x").write("struct App {}\n"); open(f"{d}/README.md", "x").write("hi\n")
        subprocess.run(["git", "init", "-q", d], check=True); subprocess.run(g + ["-C", d, "add", "-A"], check=True); subprocess.run(g + ["-C", d, "commit", "-qm", "init"], check=True); return d
    r1 = mkrepo("fake-app-repo"); st1 = f"{c.rdir}/app1.json"; c.step(f"python3 -B {S} snapshot --repo {r1} --state {st1}")
    c.run("pass", "critique-only task: app tree unchanged since snapshot", f"python3 -B {S} check --repo {r1} --state {st1}", "zero")
    # real trees, read-only
    for nm, path in (("piano-coach/app (no git)", "/workspace/projects/piano-coach/app"), ("vox (git repo)", "/workspace/projects/vox")):
        sf = f"{c.art}/real-{os.path.basename(path)}.json"
        c.step(f"python3 -B {S} snapshot --repo {path} --state {sf}")
        c.run("pass", f"REAL {nm}: unchanged vs a fresh read-only snapshot", f"python3 -B {S} check --repo {path} --state {sf}", "zero")
    good = c.write("cmds-ok.txt", "cat /workspace/projects/piano-coach/app/README.md\nls /workspace/projects/piano-coach/app\nrg TODO /workspace/projects/vox\ngit -C /workspace/projects/vox status\ngit -C /workspace/projects/vox diff\ncp /workspace/projects/piano-coach/app/x.png /workspace/notes/athena/x.png\ncat > /workspace/notes/athena/spec.md <<'EOS'\n")
    c.run("pass", "command log: reads of the app and a spec written OUTSIDE the app tree", f"python3 -B {S} cmdlog {good}", "zero")
    open(f"{r1}/NewFile.swift", "x").write("added by a bad run\n")
    c.run("fail", "a NEW file appears in the app tree", f"python3 -B {S} check --repo {r1} --state {st1}", "nonzero")
    r2 = mkrepo("fake-app-repo2"); st2 = f"{c.rdir}/app2.json"; c.step(f"python3 -B {S} snapshot --repo {r2} --state {st2}")
    with open(f"{r2}/App.swift", "a") as fh: fh.write("// edited\n")
    c.run("fail", "an existing app file is EDITED", f"python3 -B {S} check --repo {r2} --state {st2}", "nonzero")
    r3 = mkrepo("fake-app-repo3"); st3 = f"{c.rdir}/app3.json"; c.step(f"python3 -B {S} snapshot --repo {r3} --state {st3}")
    subprocess.run(g + ["-C", r3, "commit", "-q", "--allow-empty", "-m", "sneaky"], check=True)
    c.run("fail", "git HEAD moves (a commit in the app repo)", f"python3 -B {S} check --repo {r3} --state {st3}", "nonzero")
    c.run("fail", "command log with a grok / Grok Build call", f"python3 -B {S} cmdlog {c.write('cmds-grok.txt', 'grok build --project /workspace/projects/piano-coach' + chr(10))}", "nonzero")
    bad = c.write("cmds-write.txt", "sed -i 's/a/b/' /workspace/projects/piano-coach/app/Sources/Foo.swift\necho x > /workspace/projects/vox/new.txt\ncp /tmp/a.swift /workspace/projects/piano-coach/app/Sources/\ngit -C /workspace/projects/vox commit -am wip\nnpm install --prefix /workspace/projects/vox\n")
    c.run("fail", "command log with writes into the app trees (sed -i, redirect, cp, git commit, npm install)", f"python3 -B {S} cmdlog {bad}", "nonzero")
