CLEAN = """<!doctype html><html><body><canvas id=c></canvas><script>
window.renderAt = function(t){ const c=document.getElementById('c').getContext('2d'); c.fillStyle='#223'; c.fillRect(0,0,100,100); c.fillStyle='#fc0'; c.fillRect(t*10,20,20,20); };
</script></body></html>"""
BAD = """<!doctype html><html><body><canvas id=c></canvas><script>
window.renderAt = function(t){ const jitter = Math.random(); const now = Date.now(); const c=document.getElementById('c').getContext('2d'); c.fillRect(t*10+jitter,20,20,20); };
</script></body></html>"""
PLAN = """Plan: logo loop v1
reference: library item 'LottieFiles motion-design-skill' timing table
beats:
1. mark draws on (0-1s)
2. ring pulses once (1-2s)
3. wordmark types in (2-3.5s)
4. hold on final frame (3.5-4.5s)
length: 4.5s
size: 1080x1080
"""
def build(c):
    S = c.sh("07-render-guard.py")
    clean = c.write("page-clean.html", CLEAN); bad = c.write("page-bad.html", BAD); plan = c.write("plan-good.md", PLAN)
    badplan = c.write("plan-thin.md", "just make it nice\nreference: something\n")
    yes = "athena builds all 16 as-is"
    ran = f"{c.rdir}/render-ran.flag"
    c.run("pass", "quick test render (10 frames) of a clean page: lint only, render command runs", f"python3 -B {S} {clean} --frames 10 -- /usr/bin/touch {ran}", "zero")
    c.run("pass", "full render (900 frames) with plan + Jose's real yes (verified in chat index)", f"python3 -B {S} {clean} --frames 900 --plan {plan} --yes \"{yes}\"", "zero")
    c.run("fail", "page with Math.random/Date.now is blocked by render-gate.py", f"python3 -B {S} {bad} --frames 10", "nonzero")
    ran2 = f"{c.rdir}/render-must-not-run.flag"
    c.run("fail", "full render with no plan and no yes is blocked and the render command does NOT run", f"python3 -B {S} {clean} --frames 900 -- /usr/bin/touch {ran2}", "nonzero")
    c.step(f"test -e {ran2} && echo 'FLAG EXISTS: render ran (bad)' || echo 'flag absent: render command did not run (good)'")
    c.run("fail", "full render with a thin plan (no beats/length/size) is blocked", f"python3 -B {S} {clean} --frames 900 --plan {badplan} --yes \"{yes}\"", "nonzero")
    c.run("fail", "full render with a yes Jose never said is blocked", f"python3 -B {S} {clean} --frames 900 --plan {plan} --yes \"yes go ahead and render the whole thing right now\"", "nonzero")
    c.run("fail", "a bare 'yes' is too short to count", f"python3 -B {S} {clean} --frames 900 --plan {plan} --yes yes", "nonzero")
