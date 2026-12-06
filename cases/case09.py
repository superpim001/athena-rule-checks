import os
LIB = """# design library
one line per item
## inspiration
### ui/ux
- kail_designs: 6 design sites | https://x.com/kail | use when a critique needs patterns
- recent.design (feed of sites) | https://recent.design | use when a critique needs top work
## checklists (pointers)
studio done checklist | /home/box/shared/done-checklists/studio.md | use before saying done
"""
def mk(c, name, extra_rows="", extra_files=()):
    d = f"{c.rdir}/{name}"; os.makedirs(f"{d}/how-to"); os.makedirs(f"{d}/inspiration")
    open(f"{d}/library.md", "x").write(LIB + extra_rows); open(f"{d}/how-to/a.md", "x").write("a")
    for f in extra_files: open(f"{d}/{f}", "x").write("x")
    return d
def build(c):
    S = c.sh("09-library-add-check.py"); real = "/home/box/shared/design-library"
    base = mk(c, "lib-base"); st = f"{c.rdir}/base.json"
    c.step(f"python3 -B {S} snapshot --library-dir {base} --state {st}")
    ap = c.write("approvals.tsv", "2026-12-03\tcool_new_tool\t\"yes add the cool_new_tool library item\"\trelayed by MOMO\n")
    noap = c.write("approvals-nomomo.tsv", "2026-12-03\tcool_new_tool\t\"yes add the cool_new_tool library item\"\trelayed by someone\n")
    c.run("pass", "unchanged library: nothing new", f"python3 -B {S} check --library-dir {base} --state {st} --approvals {ap}", "zero")
    ok = mk(c, "lib-ok", "- cool_new_tool: a new gallery | https://example.com | use when X\n")
    c.run("pass", "new row WITH an approval (quote + relayed by MOMO)", f"python3 -B {S} check --library-dir {ok} --state {st} --approvals {ap}", "zero")
    ed = mk(c, "lib-edit"); open(f"{ed}/library.md", "a").write("")
    edited = LIB.replace("use when a critique needs patterns", "use when a critique needs real patterns today")
    open(f"{c.rdir}/lib-edit/library.md", "w").write(edited)
    c.run("pass", "an edited wording of an existing row is a note, not a new item", f"python3 -B {S} check --library-dir {ed} --state {st} --approvals {ap}", "zero")
    # real library: take a baseline (read-only on the library) and check against it
    rb = f"{c.art}/real-library-baseline.json"
    c.step(f"python3 -B {S} snapshot --library-dir {real} --state {rb}")
    c.run("pass", "REAL library vs its own fresh baseline (read-only): nothing new", f"python3 -B {S} check --library-dir {real} --state {rb} --approvals {ap}", "zero")
    bad = mk(c, "lib-unapproved", "- sneaky_item: added quietly | https://example.com | use when Y\n")
    c.run("fail", "new row with NO approval is flagged", f"python3 -B {S} check --library-dir {bad} --state {st} --approvals {ap}", "nonzero")
    nf = mk(c, "lib-newfile", "", ("how-to/sneaky-article.md",))
    c.run("fail", "new how-to file with no approval is flagged", f"python3 -B {S} check --library-dir {nf} --state {st} --approvals {ap}", "nonzero")
    c.run("fail", "approval that is not relayed by MOMO does not count", f"python3 -B {S} check --library-dir {ok} --state {st} --approvals {noap}", "nonzero")
    c.run("fail", "snapshot refuses to overwrite an existing baseline", f"python3 -B {S} snapshot --library-dir {base} --state {st}", "nonzero")
