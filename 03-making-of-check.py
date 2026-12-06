#!/usr/bin/env python3
"""03-making-of-check.py: item 3 (AT3). Every finished piece ships a making-of replay next to it.
usage: 03-making-of-check.py <piece_dir> [--square] [--no-sheet]
Looks for <piece_dir>/making-of.mp4 and blocks unless:
  duration is 8-20 s | h.264 | file under 10 MB (10,000,000 bytes, strict reading) | 720p (short side 720 px)
  | 9:16 (or square with --square)  | a contact sheet <piece_dir>/making-of-contact.png exists and is newer than the mp4
  (make it with 02-contact-sheets.py make; --no-sheet skips only that part).
Not checkable by a script: that it is stroke-by-stroke like a drawing tutorial and not a code walkthrough.
rule: rules.md line 55 ("8-20s, 9:16 (or square if the piece is square), 720p h.264 mp4 under 10 MB ... save it next to the piece as making-of.mp4"),
rules.md lines 56 and 60, Athena profile "Making-of replays". exit 0 PASS, 1 BLOCK, 2 usage."""
import sys
sys.dont_write_bytecode = True
import os, argparse
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from _common import *

def main():
    ap = argparse.ArgumentParser(); ap.add_argument("piece_dir"); ap.add_argument("--square", action="store_true"); ap.add_argument("--no-sheet", action="store_true")
    a = ap.parse_args(); name = "03-making-of"
    mp4 = os.path.join(a.piece_dir, "making-of.mp4")
    if not os.path.isfile(mp4):
        return finish(name, [f"missing: {mp4} (every finished piece needs a making-of replay next to it)"], "")
    try:
        j = ffprobe_json(["-show_entries", "format=duration,size:stream=codec_type,codec_name,width,height", mp4])
    except Exception as e:
        return finish(name, [f"cannot read {mp4}: {e}"], "")
    v = next((s for s in j["streams"] if s.get("codec_type") == "video"), None)
    if v is None:
        return finish(name, ["no video stream in making-of.mp4"], "")
    dur = float(j["format"]["duration"]); size = int(j["format"]["size"]); w, h = v["width"], v["height"]
    problems = []
    if not (8.0 <= dur <= 20.0):
        problems.append(f"duration {dur:.2f}s is outside 8-20 s")
    if v["codec_name"] != "h264":
        problems.append(f"codec {v['codec_name']} is not h264")
    if size >= 10_000_000:
        problems.append(f"size {size} bytes is not under 10 MB")
    if min(w, h) != 720:
        problems.append(f"{w}x{h} is not 720p (short side must be 720)")
    if a.square:
        if w != h:
            problems.append(f"{w}x{h} is not square")
    elif abs(w / h - 9 / 16) > 0.01:
        problems.append(f"{w}x{h} is not 9:16")
    notes = [f"{mp4}: {dur:.2f}s {v['codec_name']} {w}x{h} {size} bytes"]
    if not a.no_sheet:
        sheet = os.path.join(a.piece_dir, "making-of-contact.png")
        if not os.path.isfile(sheet):
            problems.append(f"missing contact sheet of the replay: {sheet} (make with 02-contact-sheets.py make)")
        elif os.path.getmtime(sheet) + 1e-6 < os.path.getmtime(mp4):
            problems.append("contact sheet is older than the replay (stale)")
    return finish(name, problems, "making-of replay meets the rule", notes)

sys.exit(main())
