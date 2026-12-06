GOODPAGE = """<!doctype html><html><head>
<meta name="viewport" content="width=device-width, initial-scale=1, viewport-fit=cover">
<meta name="theme-color" content="#101820">
<style>
html { overscroll-behavior: none; } button { touch-action: manipulation; user-select: none; }
.shell { height: 100dvh; } .hero { min-height: 80svh; }
input, select, textarea { font-size: 16px; }
@media (hover: hover) and (pointer: fine) { .card:hover { transform: translateY(-2px); } }
</style></head><body><div class="shell"><input></div></body></html>"""
def build(c):
    S = c.sh("15-phone-landing-check.py")
    g = c.write("page-good.html", GOODPAGE)
    c.run("pass", "page: hover inside the hover/pointer media query, 16px inputs, zoom allowed", f"python3 -B {S} page {g}", "zero")
    c.run("fail", "page: user-scalable=no", f"python3 -B {S} page {c.write('page-noscale.html', GOODPAGE.replace('initial-scale=1,', 'initial-scale=1, user-scalable=no,'))}", "nonzero")
    c.run("fail", "page: maximum-scale=1", f"python3 -B {S} page {c.write('page-maxscale.html', GOODPAGE.replace('initial-scale=1,', 'initial-scale=1, maximum-scale=1,'))}", "nonzero")
    c.run("fail", "page: naked :hover rule (stuck hover on tap)", f"python3 -B {S} page {c.write('page-hover.html', GOODPAGE.replace('@media (hover: hover) and (pointer: fine) { .card:hover { transform: translateY(-2px); } }', '.card:hover { transform: translateY(-2px); }'))}", "nonzero")
    c.run("fail", "page: input at 14px", f"python3 -B {S} page {c.write('page-input.html', GOODPAGE.replace('font-size: 16px', 'font-size: 14px'))}", "nonzero")
    c.run("fail", "page: user-select none on body", f"python3 -B {S} page {c.write('page-select.html', GOODPAGE.replace('html {', 'body { user-select: none; } html {'))}", "nonzero")
    gr = """Web on a phone, graded:
1. drawers and sheets: PASS (library sheet, builder's call)
2. gesture: NEEDS A REAL DEVICE
3. phone tells: PASS (page scan clean: hover gated, 16px inputs, zoom allowed)
4. smoothness with a long list: NEEDS A REAL DEVICE
5. reduced motion: PASS
"""
    c.run("pass", "grades: gesture items honestly marked needs a real device", f"python3 -B {S} grades {c.write('grades-good.md', gr)}", "zero")
    c.run("fail", "grades: gesture item PASS from a desktop window resized to 390 px", f"python3 -B {S} grades {c.write('grades-desktop.md', gr.replace('2. gesture: NEEDS A REAL DEVICE', '2. gesture: PASS (checked in a desktop window resized to 390 px)'))}", "nonzero")
    c.run("fail", "grades: phone-only item PASS with no evidence at all", f"python3 -B {S} grades {c.write('grades-bare.md', gr.replace('4. smoothness with a long list: NEEDS A REAL DEVICE', '4. smoothness with a long list: PASS'))}", "nonzero")
    c.run("fail", "grades: item 5 missing", f"python3 -B {S} grades {c.write('grades-missing.md', gr.replace('5. reduced motion: PASS', ''))}", "nonzero")
    land = """Landing round for the future app:
Direction 1: skeleton: full-bleed image with type on top
Direction 2: skeleton: one object, centered
Direction 3: skeleton: left and right columns why: the product screenshot is the strong lead image
"""
    c.run("pass", "landing: three different skeletons, left/right used once with a why", f"python3 -B {S} landing {c.write('land-good.md', land)}", "zero")
    c.run("fail", "landing: every direction uses left and right columns", f"python3 -B {S} landing {c.write('land-lr.md', 'Direction 1: skeleton: left and right columns why: x' + chr(10) + 'Direction 2: skeleton: left and right columns why: y' + chr(10) + 'Direction 3: skeleton: left and right columns why: z' + chr(10))}", "nonzero")
    c.run("fail", "landing: left/right columns with no why", f"python3 -B {S} landing {c.write('land-nowhy.md', land.replace(' why: the product screenshot is the strong lead image', ''))}", "nonzero")
    c.run("fail", "landing: two directions share a skeleton", f"python3 -B {S} landing {c.write('land-dup.md', land.replace('one object, centered', 'full-bleed image with type on top'))}", "nonzero")
    c.run("fail", "landing: names a skeleton but describes a headline beside a caption", f"python3 -B {S} landing {c.write('land-disguise.md', land.replace('Direction 2: skeleton: one object, centered', 'Direction 2: skeleton: stacked full width, a wide headline beside a narrow caption'))}", "nonzero")
