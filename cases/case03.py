import os, shutil
def build(c):
    S = c.sh("03-making-of-check.py"); S2 = c.sh("02-contact-sheets.py")
    good = f"{c.rdir}/piece-good"; os.makedirs(good)
    shutil.copyfile(c.fx("making-of/good/making-of.mp4"), f"{good}/making-of.mp4")
    c.step(f"python3 -B {S2} make {good}/making-of.mp4 {good}/making-of")
    c.run("pass", "12 s 720x1280 h264 replay with a contact sheet", f"python3 -B {S} {good}", "zero")
    nosheet = f"{c.rdir}/piece-nosheet"; os.makedirs(nosheet)
    shutil.copyfile(c.fx("making-of/good/making-of.mp4"), f"{nosheet}/making-of.mp4")
    c.run("fail", "good replay but no contact sheet", f"python3 -B {S} {nosheet}", "nonzero")
    c.run("fail", "6 s replay is too short", f"python3 -B {S} {c.fx('making-of/short6')} --no-sheet", "nonzero")
    c.run("fail", "25 s replay is too long", f"python3 -B {S} {c.fx('making-of/long25')} --no-sheet", "nonzero")
    c.run("fail", "missing making-of.mp4", f"python3 -B {S} {c.fx('making-of/missing')}", "nonzero")
