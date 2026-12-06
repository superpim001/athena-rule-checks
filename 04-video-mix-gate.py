#!/usr/bin/env python3
"""04-video-mix-gate.py: item 4 (AT11). Wraps the existing delivery tools; it does not replace or edit them.
usage:
  04-video-mix-gate.py video <file.mp4> [--cuts 1.5,3.0] [--flash] [--loop]   runs check-video.py, saves a log, exit = PASS/BLOCK
  04-video-mix-gate.py mix --bed B.wav --voice V.wav --out OUT.wav [--sfx S.wav] [-- extra duck-mix.py args]
        runs duck-mix.py (house defaults) then re-measures OUT.wav ITSELF against the house targets
        (-14 LUFS +-1, true peak <= -1 dBTP), so a mix pushed to other targets is blocked even if duck-mix passes its own targets.
  04-video-mix-gate.py verify <mix.wav>                                        re-measure an existing mix against the house targets
  04-video-mix-gate.py report <report.md> [--video] [--mix] [--file X.mp4]     the report must carry the tool results:
        video: a "RESULT: ALL PASS" line from check-video.py; mix: "pass_lufs": true and "pass_tp": true from duck-mix.py.
        Evidence may be inline or a log path written by this wrapper (logs/). With --file the evidence must be a wrapper log
        whose header sha256 matches that exact file (stops pasting a log from a different file).
Tools used (unchanged): /home/box/shared/skills-library/code-motion-film-tools/check-video.py and duck-mix.py.
Note: duck-mix.py leaves a /tmp/duck-* folder; that is the tool's behavior and is left alone. This wrapper deletes nothing.
rule: rules.md line 62 (frame-jump check, "say in the report that it ran"), rules.md lines 73 and 114 (-14 LUFS, TP -1), rules.md line 60.
exit 0 PASS, 1 BLOCK, 2 usage."""
import sys
sys.dont_write_bytecode = True
import os, re, argparse, subprocess, time
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from _common import *
CV = TOOLS + "/check-video.py"; DM = TOOLS + "/duck-mix.py"
HOUSE_LUFS, HOUSE_TP = -14.0, -1.0

def new_log(kind, target, cmd, body):
    stamp = time.strftime("%Y%m%d-%H%M%S") + f"-{os.getpid()}"
    p = f"{LOGS}/{kind}-{os.path.basename(target)}-{stamp}.log"
    head = f"# file: {os.path.abspath(target)}\n# sha256: {sha256_file(target) if os.path.isfile(target) else 'n/a'}\n# time: {stamp}\n# cmd: {cmd}\n"
    write_new(p, head + body)
    return p

def measure(wav):
    r = subprocess.run(["ffmpeg", "-v", "info", "-i", wav, "-af", "ebur128=peak=true", "-f", "null", "-"], capture_output=True, text=True)
    I = re.findall(r"I:\s+(-?[\d.]+) LUFS", r.stderr); TP = re.findall(r"Peak:\s+(-?[\d.]+) dBFS", r.stderr)
    if r.returncode != 0 or not I or not TP:
        raise RuntimeError("could not measure loudness: " + r.stderr.strip()[-200:])
    return float(I[-1]), float(TP[-1])

def house_check(name, wav):
    problems = []
    try:
        I, TP = measure(wav)
    except Exception as e:
        return finish(name, [str(e)], "")
    print(f"measured by this gate: integrated {I} LUFS, true peak {TP} dBFS (house: {HOUSE_LUFS} +-1 LUFS, TP <= {HOUSE_TP})")
    if abs(I - HOUSE_LUFS) > 1.0: problems.append(f"loudness {I} LUFS is not within 1 of the house {HOUSE_LUFS}")
    if TP > HOUSE_TP: problems.append(f"true peak {TP} dBFS is above the house ceiling {HOUSE_TP}")
    return finish(name, problems, f"{I} LUFS, TP {TP}")

def do_video(a):
    name = "04 video gate"
    if not os.path.isfile(a.mp4): return finish(name, [f"video not found: {a.mp4}"], "")
    cmd = ["python3", "-B", CV, a.mp4] + (["--cuts", a.cuts] if a.cuts else []) + (["--flash"] if a.flash else []) + (["--loop"] if a.loop else [])
    r = subprocess.run(cmd, capture_output=True, text=True); out = r.stdout + r.stderr
    print(out.strip()); log = new_log("video", a.mp4, " ".join(cmd), out)
    print(f"log: {log}")
    if r.returncode != 0:
        return finish(name, [f"check-video.py exit {r.returncode}"], "")
    return finish(name, [], "check-video.py ALL PASS", [f"cite this log in the report: {log}"])

def do_mix(a, extra):
    name = "04 mix gate"
    if os.path.exists(a.out): return finish(name, [f"refusing to overwrite existing {a.out}"], "")
    cmd = ["python3", "-B", DM, "--bed", a.bed, "--voice", a.voice, "--out", a.out] + (["--sfx", a.sfx] if a.sfx else []) + extra
    r = subprocess.run(cmd, capture_output=True, text=True); out = r.stdout + r.stderr
    print(out.strip())
    problems = []
    if r.returncode != 0: problems.append(f"duck-mix.py exit {r.returncode} (it missed its own targets)")
    if os.path.isfile(a.out):
        log = new_log("mix", a.out, " ".join(cmd), out); print(f"log: {log}")
        try:
            I, TP = measure(a.out)
            print(f"measured by this gate: integrated {I} LUFS, true peak {TP} dBFS (house: {HOUSE_LUFS} +-1, TP <= {HOUSE_TP})")
            if abs(I - HOUSE_LUFS) > 1.0: problems.append(f"loudness {I} LUFS is not within 1 of the house {HOUSE_LUFS}")
            if TP > HOUSE_TP: problems.append(f"true peak {TP} dBFS is above the house ceiling {HOUSE_TP}")
        except Exception as e:
            problems.append(str(e))
    else:
        problems.append("duck-mix.py wrote no output file")
    return finish(name, problems, "mix meets the house loudness and peak targets")

def do_report(a):
    name = "04 report gate"
    if not os.path.isfile(a.report): return finish(name, [f"report not found: {a.report}"], "")
    text = read_text(a.report); low = text.lower()
    want_v = a.video or (not a.video and not a.mix and ".mp4" in low)
    want_m = a.mix or (not a.video and not a.mix and re.search(r"duck-mix|lufs|loudness|\bmix\b", low) is not None)
    logs = [p for p in re.findall(r"(/[^\s`'\"|)<>]+?\.log)", text) if os.path.isfile(p) and p.startswith(LOGS)]
    ev = "" if a.file else text
    log_ok = False
    for p in logs:
        t = read_text(p)
        if a.file:
            m = re.search(r"^# sha256: (\w+)", t, re.M)
            if not m or not os.path.isfile(a.file) or m.group(1) != sha256_file(a.file): continue
            log_ok = True
        ev += "\n" + t
    problems = []
    if a.file and not log_ok:
        problems.append(f"no wrapper log in the report matches the exact file {a.file} (sha256); cite the log path printed by '04-video-mix-gate.py video|mix'")
    if want_v and "RESULT: ALL PASS" not in ev:
        problems.append("no check-video.py 'RESULT: ALL PASS' evidence in the report (run: 04-video-mix-gate.py video <mp4>)")
    if want_m and not ('"pass_lufs": true' in ev and '"pass_tp": true' in ev):
        problems.append("no duck-mix.py pass_lufs/pass_tp true evidence in the report (run: 04-video-mix-gate.py mix ...)")
    if not (want_v or want_m):
        return finish(name, [], "report claims no video or mix, nothing to prove", ["nothing required"])
    return finish(name, problems, "report carries the tool evidence")

def main():
    argv = sys.argv[1:]; extra = []
    if "--" in argv:
        i = argv.index("--"); extra = argv[i + 1:]; argv = argv[:i]
    ap = argparse.ArgumentParser(); sub = ap.add_subparsers(dest="cmd", required=True)
    v = sub.add_parser("video"); v.add_argument("mp4"); v.add_argument("--cuts", default=""); v.add_argument("--flash", action="store_true"); v.add_argument("--loop", action="store_true")
    m = sub.add_parser("mix"); m.add_argument("--bed", required=True); m.add_argument("--voice", required=True); m.add_argument("--out", required=True); m.add_argument("--sfx")
    ve = sub.add_parser("verify"); ve.add_argument("wav")
    r = sub.add_parser("report"); r.add_argument("report"); r.add_argument("--video", action="store_true"); r.add_argument("--mix", action="store_true"); r.add_argument("--file")
    a = ap.parse_args(argv)
    if a.cmd == "video": return do_video(a)
    if a.cmd == "mix": return do_mix(a, extra)
    if a.cmd == "verify": return house_check("04 verify", a.wav)
    return do_report(a)
sys.exit(main())
