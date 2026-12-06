import json
HTML3 = '<html><body><section data-variant="1">A</section><section data-variant="2">B</section><section data-variant="3">C</section></body></html>'
HTML1 = '<html><body><section data-variant="1">only</section></body></html>'
def build(c):
    S = c.sh("08-options-check.py")
    good = c.write("rep-options.md", "Edit card, three directions:\nOption 1: quiet border\nOption 2: soft fill\nOption 3: tinted\nMy pick: option 2.\n")
    m3 = c.write("mock-3.html", HTML3); m1 = c.write("mock-1.html", HTML1)
    sheet = c.write("edit-card-options.html", HTML3)
    viasheet = c.write("rep-sheet.md", f"Mocks are in {sheet} , pick is named in the file name when you send it back.\n")
    small = c.write("rep-small.md", "Nudged the label 4px up.\nsmall edit: 4px nudge you asked for, one value\n")
    one = c.write("rep-one.md", "Here is the design. It is final and looks great.\n")
    bare = c.write("rep-bare.md", "I considered some options but only built this version.\n")
    weak = c.write("rep-smallnoreason.md", "small edit: x\n")
    c.run("pass", "report with option 1/2/3", f"python3 -B {S} {good}", "zero")
    c.run("pass", "report points at an options sheet that holds 2+ variants", f"python3 -B {S} {viasheet}", "zero")
    c.run("pass", "small follow-up edit with a real reason is exempt", f"python3 -B {S} {small}", "zero")
    c.run("pass", "mockup file holds 3 numbered variants in one file", f"python3 -B {S} {good} --mockup {m3}", "zero")
    c.run("fail", "report that shows only one design", f"python3 -B {S} {one}", "nonzero")
    c.run("fail", "report that says 'options' but labels none", f"python3 -B {S} {bare}", "nonzero")
    c.run("fail", "'small edit:' with no real reason does not exempt", f"python3 -B {S} {weak}", "nonzero")
    c.run("fail", "mockup file with only 1 variant", f"python3 -B {S} {good} --mockup {m1}", "nonzero")
