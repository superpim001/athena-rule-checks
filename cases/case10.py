import os
SEED = "2026-11-18 | ch-1 chart style: proposed blueprint | jose chose night glass | reason: wants personal art\n2026-12-03 | proposed: edge at 3:1 | Jose: a little less harsh | source: chat\n"
def build(c):
    S = c.sh("10-taste-edits-check.py"); today = "2026-12-03"
    def fresh(name):
        f = c.write(f"{name}.md", SEED); st = f"{c.rdir}/{name}.mark.json"
        c.step(f"python3 -B {S} mark {f} --state {st}"); return f, st
    f, st = fresh("t-pass")
    with open(f, "a") as fh: fh.write("2026-12-03 | proposed: style A (quiet) recommended | Jose chose style C | why: wants it warmer\n")
    c.run("pass", "different pick (C over A) AND a dated line was added", f"python3 -B {S} check {f} --state {st} --message 'go with style C please' --recommended 'style A' --today {today}", "zero")
    f2, st2 = fresh("t-soft")
    c.run("pass", "vague 'looks good' needs no line", f"python3 -B {S} check {f2} --state {st2} --message 'looks good, thanks' --recommended 'style A' --today {today}", "zero")
    f3, st3 = fresh("t-same")
    c.run("pass", "pick matches the recommendation: no line needed", f"python3 -B {S} check {f3} --state {st3} --message 'option b it is' --recommended 'option B' --today {today}", "zero")
    f4, st4 = fresh("t-miss")
    c.run("fail", "different pick (C over A) and NO new line", f"python3 -B {S} check {f4} --state {st4} --message 'go with style C please' --recommended 'style A' --today {today}", "nonzero")
    f5, st5 = fresh("t-wrong")
    with open(f5, "a") as fh: fh.write("2026-12-03 | proposed: style A | Jose liked it | no change\n")
    c.run("fail", "a line was added but it does not name the chosen option C", f"python3 -B {S} check {f5} --state {st5} --message 'go with style C please' --recommended 'style A' --today {today}", "nonzero")
    f6, st6 = fresh("t-olddate")
    with open(f6, "a") as fh: fh.write("2026-11-01 | proposed: style A | Jose chose style C | old date\n")
    c.run("fail", "line added but with the wrong date", f"python3 -B {S} check {f6} --state {st6} --message 'go with style C please' --recommended 'style A' --today {today}", "nonzero")
    c.run("fail", "mark refuses to overwrite an existing mark", f"python3 -B {S} mark {f6} --state {st6}", "nonzero")
