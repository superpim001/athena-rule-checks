#!/usr/bin/env python3
"""22-caption-safe-zone.py <boxes.json> [--json out.json]

Rule (short-form captions and safe zones, idea 12) for a 9:16 frame:
  FAIL out-of-band : readable text (kind caption, text or embed) must sit between 13% and 80% of the frame height.
  FAIL right-lane  : in the lower half, readable text stays clear of the right 140px (at 1080 wide; scaled to
                     the frame width), where the TikTok / Reels / Shorts buttons sit.
  FAIL two-embeds  : at most one big embedded word on screen at a time (boxes of kind embed with t0/t1 overlap).
  NOTE off-centre  : a caption whose centre is more than 4% of the width off the middle.
  NOTE band        : the main content group (kind subject) is centred above 45% of the height, which leaves a
                     dead band under it; centre on the true middle and let captions ride on top.
Input JSON: {"width":1080,"height":1920,"boxes":[{"label":"..","kind":"caption","x":..,"y":..,"w":..,"h":..,
"t0":0,"t1":1.2}]}. Boxes in frame pixels. Get them from a renderAt page or by reading a frame.

Sources: heygen-com/captions-overlay, latent-spaces/brag-slim, mengto/html-reel (via the ui-skills.com review,
Jose yes "All 13 (skip decks)" 2026-12-16). Note the older toolchain check-safe-areas.mjs uses 11% / 18% / 12%;
this one uses the review's numbers and does not replace it.
Exit: 0 PASS, 1 BLOCK, 2 usage/input error. Read only.
"""
import json, sys

TOP, BOTTOM, RIGHT_AT_1080 = 0.13, 0.80, 140
READABLE = {'caption', 'text', 'embed'}


def check(spec):
    W, H = float(spec['width']), float(spec['height'])
    right = RIGHT_AT_1080 * W / 1080.0
    out = []
    boxes = spec.get('boxes', [])
    for b in boxes:
        kind = b.get('kind', 'text')
        x, y, w, h = (float(b[k]) for k in ('x', 'y', 'w', 'h'))
        name = b.get('label', kind)
        if kind in READABLE:
            if y < TOP * H - 0.5 or y + h > BOTTOM * H + 0.5:
                out.append(('FAIL', 'out-of-band', name, 'y %d-%d, allowed %d-%d' % (y, y + h, TOP * H, BOTTOM * H)))
            if y + h > H / 2 and x + w > W - right + 0.5:
                out.append(('FAIL', 'right-lane', name, 'right edge %d, lane starts at %d' % (x + w, W - right)))
            if kind == 'caption' and abs((x + w / 2) - W / 2) > 0.04 * W:
                out.append(('NOTE', 'off-centre', name, 'centre x %d vs %d' % (x + w / 2, W / 2)))
        if kind == 'subject' and (y + h / 2) < 0.45 * H:
            out.append(('NOTE', 'band', name, 'content centre at %.0f%% of height' % (100 * (y + h / 2) / H)))
    emb = [b for b in boxes if b.get('kind') == 'embed' and 't0' in b and 't1' in b]
    for i in range(len(emb)):
        for j in range(i + 1, len(emb)):
            a, c = emb[i], emb[j]
            if a['t0'] < c['t1'] and c['t0'] < a['t1']:
                out.append(('FAIL', 'two-embeds', a.get('label', 'embed') + ' + ' + c.get('label', 'embed'), 'overlap in time'))
    return out


def main(argv):
    js = None
    if '--json' in argv:
        i = argv.index('--json'); js = argv[i + 1]; argv = argv[:i] + argv[i + 2:]
    if len(argv) != 1:
        print(__doc__.splitlines()[0], file=sys.stderr); return 2
    try:
        with open(argv[0]) as fh:
            spec = json.load(fh)
        out = check(spec)
    except (OSError, ValueError, KeyError, TypeError) as e:
        print('bad input: %s' % e, file=sys.stderr); return 2
    for lvl, rule, name, why in out:
        print('%s %s "%s": %s' % (lvl, rule, name, why))
    fails = [o for o in out if o[0] == 'FAIL']
    if js:
        with open(js, 'w') as fh:
            json.dump([dict(zip(('level', 'rule', 'box', 'why'), o)) for o in out], fh, indent=2)
    print('RESULT: %s caption-safe-zone %d boxes, %d fails, %d notes' % (
        'BLOCK' if fails else 'PASS', len(spec.get('boxes', [])), len(fails), len(out) - len(fails)))
    return 1 if fails else 0


if __name__ == '__main__':
    sys.exit(main(sys.argv[1:]))
