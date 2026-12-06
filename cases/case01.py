def build(c):
    S = c.sh("01-attach-image-check.py")
    c.run("pass", "small phone jpg (89 KB) is accepted", f"python3 -B {S} {c.fx('img/phone-small.jpg')}", "zero")
    c.run("fail", "11.9 MB jpg is blocked", f"python3 -B {S} {c.fx('img/big-over-5mb.jpg')}", "nonzero")
    c.run("fail", "a png is blocked (not a jpg)", f"python3 -B {S} {c.fx('img/not-a-jpg.png')}", "nonzero")
    c.run("fail", "missing file is blocked", f"python3 -B {S} {c.fx('img/nope.jpg')}", "nonzero")
