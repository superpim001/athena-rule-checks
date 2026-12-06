#!/usr/bin/env python3
"""12-local-only-scan.py: item 12 (AT10). Scans a command log (one shell command per line, or a script) for paid/cloud generators and for upload/post actions.
usage: 12-local-only-scan.py <commands.txt | -> [--yes "<Jose's words naming the tool>" ...]
BLOCKS a line that matches:
  - a known paid or cloud video/image generator: runway, luma, kling, pika, sora, veo/imagen, replicate, fal.ai/fal_client, midjourney, higgsfield, heygen, synthesia, hailuo/minimax, stability.ai, leonardo.ai, ideogram api, openai images/videos api
  - an upload / post / publish action to a non-local place: curl/wget with -T/--upload-file/-F/--data-binary/-X POST/PUT (unless host is localhost/127.0.0.1), scp, sftp, rsync to host:, rclone, aws s3 cp/sync, gsutil cp, gh release upload, youtube-upload, yt-dlp is NOT flagged (download only)
Allowed: headless chrome, ffmpeg, localhost captures, local file copies. House tools (GenerateImage etc.) are not shell commands and not scanned.
A flagged line is cleared only by --yes: Jose's words, verified read-only in the chat index (user messages), and the words must contain the flagged tool's keyword.
This is a NET, not a lock: a new product name or a hidden call will pass; a bot can also simply not log a command.
rule: rules.md line 5 ("no cloud or paid video/image generators without jose's yes"), done-checklist item 4, rules.md line 79 (show footage is private analysis only).
exit 0 PASS, 1 BLOCK, 2 usage, 3 yes could not be verified (chat index unreadable)."""
import sys
sys.dont_write_bytecode = True
import os, re, argparse
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from _common import *
GEN = [("runway", r"runway(?:ml)?\b|api\.dev\.runwayml"), ("luma", r"lumalabs|luma[-_ ]?(?:ai|dream)|\bluma\b.*(?:generat|api)"), ("kling", r"kling"), ("pika", r"\bpika(?:\.art|labs|[-_ ]?api)"),
       ("sora", r"\bsora\b"), ("veo", r"\bveo[-_ ]?\d|imagen[-_ ]?\d|generativelanguage\.googleapis\.com.*(?:veo|imagen)"), ("replicate", r"\breplicate\b"),
       ("fal", r"fal\.ai|fal\.run|fal_client|fal-client"), ("midjourney", r"midjourney"), ("higgsfield", r"higgsfield"), ("heygen", r"heygen"), ("synthesia", r"synthesia"),
       ("hailuo", r"hailuo|minimax"), ("stability", r"stability\.ai|api\.stability"), ("leonardo", r"leonardo\.ai"), ("ideogram", r"ideogram"),
       ("openai", r"api\.openai\.com/v1/(?:images|videos)")]
UPLOAD = [("upload", r"\b(?:curl|wget)\b[^\n]*(?:\s-T\s|--upload-file|\s-F\s|--form|--data-binary|-X\s*(?:POST|PUT)|--request\s+(?:POST|PUT))"),
          ("scp/sftp", r"^\s*(?:scp|sftp)\s"), ("rsync-remote", r"\brsync\b[^\n]*\s\S+@?[\w.-]+:\S"), ("rclone", r"\brclone\b"), ("s3", r"\baws\s+s3\s+(?:cp|sync|mv)"),
          ("gsutil", r"\bgsutil\s+(?:cp|rsync|mv)"), ("gh-release", r"\bgh\s+release\s+upload"), ("youtube-upload", r"youtube-upload")]
LOCAL = re.compile(r"(?:localhost|127\.0\.0\.1|\[::1\]|0\.0\.0\.0)")

def main():
    ap = argparse.ArgumentParser(); ap.add_argument("file"); ap.add_argument("--yes", action="append", default=[]); a = ap.parse_args(); name = "12 local-only"
    if a.file != "-" and not os.path.isfile(a.file): return finish(name, [f"command log not found: {a.file}"], "")
    text = sys.stdin.read() if a.file == "-" else read_text(a.file); hits = []
    for n, line in enumerate(text.splitlines(), 1):
        s = line.strip()
        if not s or s.startswith("#"): continue
        for key, rx in GEN:
            if re.search(rx, s, re.I): hits.append((n, key, s))
        for key, rx in UPLOAD:
            if re.search(rx, s, re.I) and not LOCAL.search(s): hits.append((n, key, s))
    verified, unverified = [], False; notes = []
    for y in a.yes:
        found, detail = verify_user_quote(y); notes.append(f"yes '{y[:50]}': {detail}")
        if found is None: unverified = True
        elif found: verified.append(norm(y))
    problems = []
    for n, key, s in hits:
        if any(key in y or (key == "upload" and "upload" in y) for y in verified): notes.append(f"line {n} ({key}) cleared by a verified yes"); continue
        problems.append(f"line {n}: {key}: {s[:110]}")
    notes.append(f"scanned {len([l for l in text.splitlines() if l.strip() and not l.strip().startswith('#')])} command line(s)")
    if unverified and problems:
        for n in notes: print("note: " + n)
        for p in problems: print("BLOCK " + p)
        print("RESULT 12 local-only: NOT VERIFIED (exit 3) - flagged lines and the chat index could not be read; ask MOMO"); return PENDING
    return finish(name, problems, "no paid/cloud generator and no upload/post command found (net, not a lock)", notes)
sys.exit(main())
