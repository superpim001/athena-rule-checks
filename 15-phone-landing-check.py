#!/usr/bin/env python3
"""15-phone-landing-check.py: item 15 (AT15). Web-on-phone page tells, phone grades, and landing-round skeletons. Format and lint only; taste and "does it feel right" are not checked.
usage:
  15-phone-landing-check.py page <page.html|style.css>
      BLOCKS on definite tells: user-scalable=no / maximum-scale=1 in the viewport; any :hover rule that is NOT inside an @media block with (hover: hover);
      an input/select/textarea rule with font-size under 16px (or under 1rem/1em); user-select:none on html/body/*/:root.
      Prints notes (not blocks) for the tells a scan cannot judge: theme-color, touch-action, overscroll-behavior, viewport-fit, dvh/svh.
  15-phone-landing-check.py grades <report.md>
      the report must grade all 5 items of /home/box/shared/design-library/checklists/web-on-phone.md (lines like "2. gesture: NEEDS A REAL DEVICE").
      Grades: PASS, FAIL, or NEEDS A REAL DEVICE. A desktop window sized like a phone is not a phone:
        item 2 (gesture) and item 4 (smoothness with a long list): PASS only if the line says "real device" (someone tested on one)
        item 3 (phone tells): PASS only if the line cites "page scan" or "real device"
        any PASS whose line mentions desktop / resize / window / devtools / emulat and no "real device" = BLOCK
  15-phone-landing-check.py landing <report.md>
      2+ directions ("Direction 1 ... skeleton: stacked full width"); each skeleton must be a name in landing-skeletons.md, all different;
      "left and right columns" at most once and with a "why:" on its line; a direction that DESCRIBES a headline beside a caption / text on one side
      and a picture on the other counts as left and right columns even if it names another skeleton.
rule: web-on-phone.md line 3, landing-skeletons.md lines 20-24, rules.md line 96. Limits: a CSS scan cannot see JS-built styles; a bot can still write PASS with the word "real device" without one (the word is checked, not the device).
exit 0 PASS, 1 BLOCK, 2 usage."""
import sys
sys.dont_write_bytecode = True
import os, re, argparse
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from _common import *
SKEL = SHARED + "/design-library/landing-skeletons.md"

def css_of(path):
    t = read_text(path)
    return t if path.endswith(".css") else "\n".join(re.findall(r"<style[^>]*>([\s\S]*?)</style>", t, re.I))

def rules(css):
    """flat list of (selector, body, enclosing at-rule preludes) for every style rule, nested @media included."""
    css = re.sub(r"/\*[\s\S]*?\*/", "", css); out, stack, buf = [], [], ""
    for ch in css:
        if ch == "{":
            stack.append(buf.strip()); buf = ""
        elif ch == "}":
            pre = stack.pop() if stack else ""
            if pre and not pre.startswith("@") and buf.strip(): out.append((pre, buf, list(stack)))
            buf = ""
        else:
            buf += ch
    return out

def page(path):
    t = read_text(path); p = []; n = []; css = css_of(path)
    if re.search(r"user-scalable\s*=\s*(?:no|0)", t, re.I): p.append("viewport has user-scalable=no (never disable zoom)")
    if re.search(r"maximum-scale\s*=\s*1(?:\.0)?\b", t, re.I): p.append("viewport has maximum-scale=1 (never disable zoom; fix the input size)")
    for sel, body, anc in rules(css):
        in_hover_media = any(a.startswith("@media") and re.search(r"hover\s*:\s*hover", a) for a in anc)
        if ":hover" in sel and not in_hover_media: p.append(f"':hover' rule outside '@media (hover: hover) and (pointer: fine)': {sel[:60]}")
        if re.search(r"\b(?:input|select|textarea)\b", sel):
            for v, u in re.findall(r"font-size\s*:\s*([\d.]+)\s*(px|rem|em)", body):
                if (u == "px" and float(v) < 16) or (u != "px" and float(v) < 1): p.append(f"input font-size {v}{u} is under 16px (page zooms on focus): {sel[:50]}")
        if re.search(r"user-select\s*:\s*none", body) and re.fullmatch(r"(?:html|body|\*|:root)(?:\s*,\s*(?:html|body|\*|:root))*", sel.strip()): p.append(f"user-select:none on {sel.strip()} (controls only, never the body)")
    for label, rx in (("theme-color", r'name\s*=\s*["\']theme-color'), ("touch-action: manipulation", r"touch-action\s*:\s*manipulation"), ("overscroll-behavior", r"overscroll-behavior"), ("viewport-fit=cover", r"viewport-fit\s*=\s*cover"), ("dvh/svh heights", r"\b\d+\s*[sd]vh\b")):
        if not re.search(rx, t, re.I): n.append(f"not found (judge by hand): {label}")
    return p, n

def grades(path):
    t = read_text(path); p = []; n = []; got = {}
    for l in t.splitlines():
        m = re.match(r"^\s*(?:[-*]\s*)?([1-5])[.)]\s*(.*?)\s*[:\-\u2013\u2014]\s*\**(pass|fail|needs a real device)\**\b(.*)$", l, re.I)
        if m and int(m.group(1)) not in got: got[int(m.group(1))] = (m.group(3).lower(), m.group(4) + " " + m.group(2), l.strip())
    for k in range(1, 6):
        if k not in got: p.append(f"item {k} has no grade (PASS, FAIL, or NEEDS A REAL DEVICE)"); continue
        g, rest, line = got[k]; rl = rest.lower()
        if g == "pass":
            real = "real device" in rl
            if re.search(r"desktop|resiz|window|devtools|emulat", rl) and not real: p.append(f"item {k}: PASS from a desktop window/resize is not a phone result: {line[:90]}")
            elif k in (2, 4) and not real: p.append(f"item {k}: phone-only item marked PASS with no real-device evidence (use NEEDS A REAL DEVICE): {line[:90]}")
            elif k == 3 and not (real or "page scan" in rl or "scan" in rl): p.append(f"item 3: PASS must cite the page scan or a real device: {line[:90]}")
    n.append(f"grades found: { {k: v[0] for k, v in got.items()} }")
    return p, n

def skeleton_names():
    names = []
    for l in read_text(SKEL).splitlines():
        m = re.match(r"^\|\s*([^|]+?)\s*\|", l)
        if m and not set(m.group(1)) <= set("-: ") and m.group(1).lower() != "skeleton": names.append(m.group(1).lower())
    return names

def landing(path):
    t = read_text(path); p = []; n = []; names = skeleton_names(); LR = "left and right columns"
    dirs = []
    for l in t.splitlines():
        m = re.match(r"^\s*(?:[-*]\s*|\d+[.)]\s*)?(?:direction|option)\s*#?\s*([1-9a-d])\b(.*)$", l, re.I)
        if m: dirs.append((m.group(1).lower(), m.group(2)))
    if len(dirs) < 2: p.append(f"need 2+ directions ('Direction 1 ... skeleton: <name>'); found {len(dirs)}")
    used = []
    for k, rest in dirs:
        m = re.search(r"skeleton\s*:\s*([^;(\n]+?)(?:\s+(?:why|because)\b|[;(,.]|$)", rest, re.I)
        if not m: p.append(f"direction {k}: names no 'skeleton: <name>'"); continue
        s = m.group(1).strip().lower(); hit = next((nm for nm in names if nm == s or nm in s or s in nm and len(s) > 6), None)
        if not hit: p.append(f"direction {k}: skeleton '{s}' is not in landing-skeletons.md"); continue
        used.append((k, hit))
        if hit == LR and not re.search(r"\bwhy\b\s*:", rest, re.I): p.append(f"direction {k}: 'left and right columns' needs 'why: <why it fits this content>'")
        if hit != LR and re.search(r"headline beside|beside a narrow caption|text on one side|type on one side|picture on the other", rest, re.I): p.append(f"direction {k}: describes a left/right layout but names '{hit}' (that still counts as left and right columns)")
    seen = {}
    for k, s in used: seen.setdefault(s, []).append(k)
    for s, ks in seen.items():
        if len(ks) > 1: p.append(f"directions {ks} all use '{s}' (each direction in a round needs a different skeleton)")
    n.append(f"skeletons used: {used}")
    return p, n

def main():
    ap = argparse.ArgumentParser(); ap.add_argument("kind", choices=["page", "grades", "landing"]); ap.add_argument("file"); a = ap.parse_args(); name = "15 " + a.kind
    if not os.path.isfile(a.file): return finish(name, [f"file not found: {a.file}"], "")
    p, n = {"page": page, "grades": grades, "landing": landing}[a.kind](a.file)
    return finish(name, p, {"page": "no definite phone tell failed", "grades": "all 5 items graded without a desktop-only PASS", "landing": "directions use different skeletons"}[a.kind], n)
sys.exit(main())
