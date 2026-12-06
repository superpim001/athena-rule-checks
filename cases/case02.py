import os
def build(c):
    S = c.sh("02-contact-sheets.py"); clip = c.fx("video/clean.mp4"); pre = f"{c.art}/clean"
    c.run("pass", "make sheets with qa-sheets.sh and verify them", f"python3 -B {S} make {clip} {pre}", "zero")
    rep = c.write("report-good.md", f"Rendered clean.mp4.\ncontact sheet: {pre}-contact.png\nstrip: {pre}-strip.png\nphone: {pre}-phone.png\n")
    c.run("pass", "report names all three sheets, all newer than the mp4", f"python3 -B {S} check {clip} {rep}", "zero")
    stills = c.write("report-stills.md", f"Here is a still: {c.fx('img/phone-small.jpg')}\nand another {c.fx('img/not-a-jpg.png')}\n")
    c.run("fail", "report lists only stills (no contact/strip/phone sheet)", f"python3 -B {S} check {clip} {stills}", "nonzero")
    newer = c.copy(clip, "newer-take.mp4")
    c.run("fail", "stale sheets: a newer take reuses the old take's sheets", f"python3 -B {S} check {newer} {rep}", "nonzero")
    c.run("fail", "make refuses to overwrite sheets that already exist", f"python3 -B {S} make {clip} {pre}", "nonzero")
