#!/usr/bin/env python3
"""make_fixtures.py: builds test fixtures under /workspace/rules-checks/athena/fixtures/ with ffmpeg and python.
Never overwrites (ffmpeg -n, exclusive file create), never deletes, never touches real project files.
usage: make_fixtures.py [group ...]   groups: media text   (default: all)"""
import sys
sys.dont_write_bytecode = True
import os, subprocess
HERE = os.path.dirname(os.path.abspath(__file__)); FX = HERE + "/fixtures"

def ff(args, out):
    if os.path.exists(out):
        print("exists, kept:", out); return
    os.makedirs(os.path.dirname(out), exist_ok=True)
    r = subprocess.run(["ffmpeg", "-v", "error", "-n"] + args + [out], capture_output=True, text=True)
    print(("made " if r.returncode == 0 else "FAILED ") + out, r.stderr.strip()[:300])

def txt(rel, body):
    p = FX + "/" + rel
    if os.path.exists(p):
        print("exists, kept:", p); return
    os.makedirs(os.path.dirname(p), exist_ok=True)
    with open(p, "x", encoding="utf-8") as f: f.write(body)
    print("wrote", p)

H264 = ["-c:v", "libx264", "-preset", "veryfast", "-bf", "0", "-pix_fmt", "yuv420p", "-colorspace", "bt709", "-color_primaries", "bt709", "-color_trc", "bt709", "-movflags", "+faststart"]
def calm(w, h, fps, dur, base=80):
    return ["-f", "lavfi", "-i", f"nullsrc=s={w}x{h}:r={fps}:d={dur},format=gray,geq=lum='{base}+25*sin(T*1.5+X/60)+10*sin(Y/40)',format=yuv420p"]

def media():
    ff(["-f", "lavfi", "-i", "testsrc2=s=1080x1920:d=1", "-frames:v", "1", "-q:v", "5"], FX + "/img/phone-small.jpg")
    ff(["-f", "lavfi", "-i", "nullsrc=s=4096x4096,format=gray,geq=lum='random(1)*255'", "-frames:v", "1", "-q:v", "1"], FX + "/img/big-over-5mb.jpg")
    ff(["-f", "lavfi", "-i", "testsrc2=s=640x360:d=1", "-frames:v", "1"], FX + "/img/not-a-jpg.png")
    # 6 s calm clip, and the same clip with one hard jump at 3 s (two different brightness levels glued together)
    ff(calm(320, 568, 30, 6) + H264, FX + "/video/clean.mp4")
    ff(calm(320, 568, 30, 3, 80) + calm(320, 568, 30, 3, 190) + ["-filter_complex", "[0:v][1:v]concat=n=2:v=1[v]", "-map", "[v]"] + H264, FX + "/video/jump.mp4")
    # same two clips with full bt709 tags (x264 needs explicit colour params for primaries/transfer) for check-video.py
    BT = H264 + ["-x264-params", "colorprim=bt709:transfer=bt709:colormatrix=bt709"]
    ff(calm(320, 568, 30, 6) + BT, FX + "/video/clean-bt709.mp4")
    ff(calm(320, 568, 30, 3, 80) + calm(320, 568, 30, 3, 190) + ["-filter_complex", "[0:v][1:v]concat=n=2:v=1[v]", "-map", "[v]"] + BT, FX + "/video/jump-bt709.mp4")
    # making-of fixtures (720x1280 9:16; low fps keeps files small)
    for nm, dur in (("good", 12), ("short6", 6), ("long25", 25)):
        ff(calm(720, 1280, 10, dur) + H264, FX + f"/making-of/{nm}/making-of.mp4")
    os.makedirs(FX + "/making-of/missing", exist_ok=True)
    # audio for the mix gate: bed (two tones) and a speech-like voice (2 s on, 1 s off)
    ff(["-f", "lavfi", "-i", "aevalsrc='0.5*sin(2*PI*110*t)+0.3*sin(2*PI*165*t)':s=48000:d=9"], FX + "/audio/bed.wav")
    ff(["-f", "lavfi", "-i", "aevalsrc='0.3*sin(2*PI*220*t)*lt(mod(t,3),2)':s=48000:d=9"], FX + "/audio/voice.wav")

def text():
    pass

if __name__ == "__main__":
    groups = sys.argv[1:] or ["media", "text"]
    if "media" in groups: media()
    if "text" in groups: text()
