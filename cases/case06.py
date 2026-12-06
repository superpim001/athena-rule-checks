import json
def seg(i, a, b, dec="keep", prot=False, why="", src="a.mp4"):
    return {"id": i, "src": src, "in": a, "out": b, "decision": dec, "protected": prot, "why": why, "layer": "picture"}
def build(c):
    S = c.sh("06-footage-edit-gate.py"); clip = c.fx("video/clean-bt709.mp4")
    base = {"segments": [seg("seg1", 0.0, 4.2), seg("seg2", 4.2, 6.0, "cut", False, "dead air"), seg("seg3", 6.0, 7.0, "keep", True, "laugh reaction")], "layers": {"captions": {"style": "a"}}}
    ok_new = json.loads(json.dumps(base)); ok_new["segments"][0]["out"] = 4.0
    bad_new = json.loads(json.dumps(base)); bad_new["segments"][0]["out"] = 4.0; bad_new["segments"][1]["out"] = 6.5
    prot_cut = json.loads(json.dumps(base)); prot_cut["segments"][2]["decision"] = "cut"
    old = c.write("old.json", json.dumps(base)); okn = c.write("new-ok.json", json.dumps(ok_new)); badn = c.write("new-outside-scope.json", json.dumps(bad_new)); pc = c.write("protected-cut.json", json.dumps(prot_cut))
    c.run("pass", "valid ledger validates", f"python3 -B {S} validate {old}", "zero")
    c.run("pass", "revision changes only seg1 (the named scope)", f"python3 -B {S} compare {old} {okn} --scope seg1", "zero")
    c.run("pass", "deliver: video + valid ledger + in-scope revision", f"python3 -B {S} deliver --video {clip} --ledger {okn} --old {old} --scope seg1", "zero")
    c.run("fail", "protected reaction segment marked cut -> validate FAIL", f"python3 -B {S} validate {pc}", "nonzero")
    c.run("fail", "revision also changed seg2, which was not in scope", f"python3 -B {S} compare {old} {badn} --scope seg1", "nonzero")
    c.run("fail", "deliver with NO ledger is blocked", f"python3 -B {S} deliver --video {clip}", "nonzero")
    c.run("fail", "deliver with an out-of-scope revision is blocked", f"python3 -B {S} deliver --video {clip} --ledger {badn} --old {old} --scope seg1", "nonzero")
    junk = c.write("junk.json", "{not json")
    c.run("fail", "malformed ledger fails closed (tool crash = block)", f"python3 -B {S} validate {junk}", "nonzero")
