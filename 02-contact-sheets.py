#!/usr/bin/env python3
"""02-contact-sheets.py: item 2 (AT2). No clip or video goes to Jose without review sheets.
usage:
  02-contact-sheets.py make  <in.mp4> <outPrefix> [cut1,cut2,...]   run qa-sheets.sh (unchanged) and verify what it wrote
  02-contact-sheets.py check <in.mp4> <report.md> [--cuts c1,c2]    the report must name the contact, strip and phone sheets;
                                                                     each must exist and be newer than the mp4
Uses: /home/box/shared/skills-library/code-motion-film-tools/qa-sheets.sh (read-only use; it deletes only its own temp dir).
make REFUSES to run if any target sheet already exists (never overwrites, never deletes; mistakes.md line 31 was an ffmpeg overwrite).
rule: rules.md line 16 (contact sheet ~8 frames + first and last before showing), rules.md line 56, rules.md line 71, studio.md item 2.
exit 0 PASS, 1 BLOCK, 2 usage."""
import sys
sys.dont_write_bytecode = True
import os, re, math, argparse, subprocess
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from _common import *
QA = TOOLS + "/qa-sheets.sh"
KINDS = ("contact", "strip", "phone")

def targets(prefix, cuts):
    t = [f"{prefix}-{k}.png" for k in KINDS]
    t += [f"{prefix}-seam-{c}.png" for c in cuts]
    return t

def png_dims(p):
    j = ffprobe_json(["-select_streams", "v:0", "-show_entries", "stream=width,height", p])
    s = j["streams"][0]
    return s["width"], s["height"]

def do_make(a):
    name = "02-contact-sheets make"
    cuts = [c for c in (a.cuts or "").split(",") if c]
    if not os.path.isfile(a.mp4):
        return finish(name, [f"video not found: {a.mp4}"], "")
    if not os.path.isfile(QA):
        return finish(name, [f"qa-sheets.sh not found at {QA}"], "")
    problems = []
    tg = targets(a.prefix, cuts)
    existing = [t for t in tg if os.path.exists(t)]
    d = os.path.dirname(os.path.abspath(a.prefix))
    if os.path.isdir(d):
        base = os.path.basename(a.prefix) + "-"
        existing += [os.path.join(d, f) for f in os.listdir(d) if f.startswith(base) and f.endswith(".png") and os.path.join(d, f) not in existing]
    if existing:
        return finish(name, [f"refusing to overwrite existing sheet: {e} (pick a new --prefix; this check never overwrites or deletes)" for e in existing], "")
    os.makedirs(d, exist_ok=True)
    r = subprocess.run(["bash", QA, a.mp4, a.prefix] + ([",".join(cuts)] if cuts else []), capture_output=True, text=True)
    print(r.stdout.strip()); 
    if r.returncode != 0:
        problems.append(f"qa-sheets.sh failed (exit {r.returncode}): {r.stderr.strip()[:300]}")
        return finish(name, problems, "")
    return verify_sheets(name, a.mp4, tg, check_shape=True)

def verify_sheets(name, mp4, sheets, check_shape=False):
    problems, notes = [], []
    mt = os.path.getmtime(mp4)
    for s in sheets:
        if not os.path.isfile(s):
            problems.append(f"sheet missing: {s}")
        elif os.path.getsize(s) == 0:
            problems.append(f"sheet is empty: {s}")
        elif os.path.getmtime(s) + 1e-6 < mt:
            problems.append(f"STALE sheet (older than the mp4, from a previous take?): {s}")
    if check_shape and not problems:
        info = ffprobe_json(["-show_entries", "format=duration:stream=width,height", "-select_streams", "v:0", mp4])
        dur = float(info["format"]["duration"]); W = info["streams"][0]["width"]; H = info["streams"][0]["height"]
        n = max(1, math.ceil(dur * 2)); rows = (n + 1 + 5) // 6
        cell_h = round(240 * H / W / 2) * 2
        sw, sh = png_dims([s for s in sheets if s.endswith("-contact.png")][0])
        rows_actual = round((sh - 4) / (cell_h + 4))
        notes.append(f"clip {dur:.1f}s -> {n + 1} contact frames expected, sheet is {sw}x{sh} = {rows_actual} row(s) of 6 (expected {rows})")
        if rows_actual != rows:
            problems.append(f"contact sheet shape does not match this clip (rows {rows_actual} vs {rows} expected)")
        if n + 1 < 10:
            notes.append("clip is under ~5s: the sheet holds every sampled frame, which is fewer than 10")
    return finish(name, problems, f"{len(sheets)} sheet(s) present and newer than the mp4", notes)

def do_check(a):
    name = "02-contact-sheets check"
    if not os.path.isfile(a.mp4) or not os.path.isfile(a.report):
        return finish(name, [f"missing input: {a.mp4} or {a.report}"], "")
    text = read_text(a.report)
    paths = re.findall(r"(/[^\s`'\"|)<>]+?\.png|[A-Za-z0-9_./-]+?\.png)", text)
    found = {k: [p for p in paths if p.endswith(f"-{k}.png")] for k in KINDS}
    problems = []
    for k in KINDS:
        if not found[k]:
            problems.append(f"report names no -{k}.png sheet (stills alone are not a contact sheet; use qa-sheets.sh output)")
    cuts = [c for c in (a.cuts or "").split(",") if c]
    sheets = [found[k][0] for k in KINDS if found[k]]
    for c in cuts:
        sm = [p for p in paths if p.endswith(f"-seam-{c}.png")]
        if not sm:
            problems.append(f"report names no -seam-{c}.png (cut at {c}s)")
        else:
            sheets.append(sm[0])
    sheets = [s if os.path.isabs(s) else os.path.join(os.path.dirname(os.path.abspath(a.report)), s) if not os.path.exists(s) else s for s in sheets]
    if problems:
        return finish(name, problems, "")
    return verify_sheets(name, a.mp4, sheets)

def main():
    ap = argparse.ArgumentParser(); sub = ap.add_subparsers(dest="cmd", required=True)
    m = sub.add_parser("make"); m.add_argument("mp4"); m.add_argument("prefix"); m.add_argument("cuts", nargs="?", default="")
    c = sub.add_parser("check"); c.add_argument("mp4"); c.add_argument("report"); c.add_argument("--cuts", default="")
    a = ap.parse_args()
    return do_make(a) if a.cmd == "make" else do_check(a)

sys.exit(main())
