#!/usr/bin/env python3
"""01-attach-image-check.py: item 1 (AT1). Run before attaching any image.
usage: 01-attach-image-check.py <file> [--max-bytes 5000000] [--max-edge N]
Blocks unless the file is a real jpg and under ~5 MB (default 5,000,000 bytes, the strict reading of "about 5 MB").
--max-edge N (optional) also blocks if the long edge is over N px.
rule: Athena profile, "Image attachments (jose, 2026-11-23)": make a phone-size jpg under about 5 MB; if it still fails,
send the file path once and say so, no retries. exit 0 PASS, 1 BLOCK, 2 usage."""
import sys
sys.dont_write_bytecode = True
import os, argparse, subprocess
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from _common import *

def main():
    ap = argparse.ArgumentParser(); ap.add_argument("file")
    ap.add_argument("--max-bytes", type=int, default=5_000_000); ap.add_argument("--max-edge", type=int, default=0)
    a = ap.parse_args()
    name = "01-attach-image"
    if not os.path.isfile(a.file):
        return finish(name, [f"file not found: {a.file}"], "")
    problems = []
    size = os.path.getsize(a.file)
    with open(a.file, "rb") as f:
        magic = f.read(3)
    ext = os.path.splitext(a.file)[1].lower()
    if magic != b"\xff\xd8\xff":
        problems.append(f"not a jpg (file header is not JPEG): {a.file}. Make a phone-size jpg with ffmpeg first.")
    if ext not in (".jpg", ".jpeg"):
        problems.append(f"extension {ext or '(none)'} is not .jpg/.jpeg")
    if size > a.max_bytes:
        problems.append(f"too big: {size} bytes (limit {a.max_bytes}). Resize to phone size and retry ONCE.")
    dims = "unknown"
    r = subprocess.run(["ffprobe", "-v", "error", "-select_streams", "v:0", "-show_entries", "stream=width,height", "-of", "csv=p=0:s=x", a.file], capture_output=True, text=True)
    if r.returncode == 0 and "x" in r.stdout:
        dims = r.stdout.strip()
        if a.max_edge:
            w, h = (int(x) for x in dims.split("x")[:2])
            if max(w, h) > a.max_edge:
                problems.append(f"long edge {max(w, h)} px is over --max-edge {a.max_edge}")
    elif magic == b"\xff\xd8\xff":
        problems.append("ffprobe could not read the jpg (corrupt?)")
    notes = [f"path={os.path.abspath(a.file)} bytes={size} pixels={dims}"]
    if problems:
        notes.append("if it still fails after one resize: send the file path once, say so, and do not retry (profile rule).")
    return finish(name, problems, f"jpg, {size} bytes, {dims}", notes)

sys.exit(main())
