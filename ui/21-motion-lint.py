#!/usr/bin/env python3
"""21-motion-lint.py <file or folder> [...] [--json out.json]

Rule (app motion house rules, idea 9): UI motion uses ease-out, stays under 300ms, names the
properties it moves, and never grows from nothing.
  FAIL transition-all  : 'transition: all' / 'transition-property: all' / Tailwind 'transition-all'
  FAIL over-300ms      : a transition or one-shot animation longer than 300ms (CSS, Tailwind duration-*,
                         JS duration:). Lines naming modal, drawer, sheet, toast or dialog are the documented
                         exception and print as NOTE. Looping (infinite) animations are skipped here;
                         motion-tells-scan.py judges loops.
  FAIL ease-in         : ease-in (not ease-in-out) on app UI, CSS or JS ('easeIn').
  FAIL scale-0         : scale(0), scale: 0, Tailwind scale-0. Start from 0.9-0.95 with opacity instead.
  NOTE layout-prop     : a transition on width/height/top/left/margin/padding (prefer transform/opacity).
Folder scans skip *.test.* / *.spec.* files unless --include-tests. A JS 'duration:' counts only on a line
that also says transition, animate, motion, spring, ease or tween. Static text scan, line by line: it can't see runtime values or computed classes. Product motion that is
the look itself (Piano Coach's cascade and strike line) is locked; triage those hits, don't "fix" them.

Sources: emilkowalski/review-animations, emilkowalski/choreograph, kemiljk/dxe-ui-motion-polish,
jakubkrehel/better-motion, rossark0/rossark-motion-skill, ibelick/baseline-ui (via the ui-skills.com review,
Jose yes "All 13 (skip decks)" 2026-12-16).
Exit: 0 PASS, 1 BLOCK, 2 usage/input error. Read only; never edits or deletes.
"""
import json, os, re, sys

EXTS = {'.css', '.scss', '.html', '.htm', '.js', '.jsx', '.ts', '.tsx', '.mjs', '.vue', '.svelte'}
SKIP_DIRS = {'node_modules', '.next', '.git', 'dist', 'build', 'out', 'coverage'}
EXCEPT = re.compile(r'modal|drawer|sheet|toast|dialog', re.I)
TIME = re.compile(r'(?<![\w.-])(\d*\.?\d+)(ms|s)\b')
CSS_MOTION = re.compile(r'(?:transition|animation)(?:-duration)?\s*:\s*([^;{}]*)', re.I)
TW_DUR = re.compile(r'(?<![\w-])duration-(\d+)(?![\w-])')
TW_DUR_ARB = re.compile(r'(?<![\w-])duration-\[(\d*\.?\d+)(ms|s)\]')
JS_CTX = re.compile(r'transition|animat|motion|spring|ease|tween', re.I)  # a bare 'duration:' is often data (note lengths)
JS_DUR = re.compile(r'\b(?:duration|transitionDuration)\s*:\s*(\d*\.?\d+)\b')
RULES = [
    ('transition-all', re.compile(r'transition(?:-property)?\s*:\s*all\b|(?<![\w-])transition-all(?![\w-])', re.I)),
    ('ease-in', re.compile(r'(?<![\w-])ease-in(?!-out)(?![\w-])|[\'"]easeIn[\'"]|\bease:\s*[\'"]easeIn\b')),
    ('scale-0', re.compile(r'scale\(\s*0(?:\.0+)?\s*(?:,\s*0(?:\.0+)?\s*)?\)|\bscale\s*:\s*0(?![.\d])|(?<![\w-])scale-0(?![\w-])')),
]
TEST_FILE = re.compile(r'\.(test|spec)\.[jt]sx?$')
INCLUDE_TESTS = '--include-tests' in sys.argv
LAYOUT = re.compile(r'transition(?:-property)?\s*:[^;{}]*\b(width|height|top|left|right|bottom|margin|padding)\b', re.I)


def to_ms(v, unit):
    v = float(v)
    return v * 1000 if unit == 's' else v


def scan_line(path, n, line, out):
    hits = []
    for name, rx in RULES:
        if rx.search(line):
            hits.append(('FAIL', name, None))
    if LAYOUT.search(line):
        hits.append(('NOTE', 'layout-prop', None))
    durs = []
    for m in CSS_MOTION.finditer(line):
        decl = m.group(1)
        if 'infinite' in decl:
            continue
        durs += [to_ms(v, u) for v, u in TIME.findall(decl)[:1]]
    if 'animate-' not in line or 'infinite' not in line:
        durs += [float(v) for v in TW_DUR.findall(line)]
        durs += [to_ms(v, u) for v, u in TW_DUR_ARB.findall(line)]
    if (os.path.splitext(path)[1] in {'.js', '.jsx', '.ts', '.tsx', '.mjs'} and 'repeat' not in line.lower()
            and JS_CTX.search(line)):
        for v in JS_DUR.findall(line):
            v = float(v)
            durs.append(v * 1000 if v <= 10 else v)
    for d in durs:
        if d > 300:
            hits.append(('NOTE' if EXCEPT.search(line) else 'FAIL', 'over-300ms', d))
    for level, name, val in hits:
        out.append({'level': level, 'rule': name, 'file': path, 'line': n,
                    'ms': val, 'text': line.strip()[:140]})


def files(targets):
    for t in targets:
        if os.path.isfile(t):
            yield t
        elif os.path.isdir(t):
            for root, dirs, fs in os.walk(t):
                dirs[:] = [d for d in dirs if d not in SKIP_DIRS]
                for f in sorted(fs):
                    if TEST_FILE.search(f) and not INCLUDE_TESTS:
                        continue
                    if os.path.splitext(f)[1] in EXTS:
                        yield os.path.join(root, f)
        else:
            print('no such file or folder: ' + t, file=sys.stderr)
            sys.exit(2)


def main(argv):
    argv = [x for x in argv if x != '--include-tests']
    js = None
    if '--json' in argv:
        i = argv.index('--json'); js = argv[i + 1]; argv = argv[:i] + argv[i + 2:]
    if not argv or argv[0] in ('-h', '--help'):
        print(__doc__.splitlines()[0], file=sys.stderr); return 2
    out, count = [], 0
    for f in files(argv):
        count += 1
        with open(f, encoding='utf-8', errors='replace') as fh:
            for n, line in enumerate(fh, 1):
                scan_line(f, n, line, out)
    fails = [h for h in out if h['level'] == 'FAIL']
    for h in out:
        extra = (' (%dms)' % h['ms']) if h['ms'] else ''
        print('%s %s%s %s:%d  %s' % (h['level'], h['rule'], extra, h['file'], h['line'], h['text']))
    if js:
        with open(js, 'w') as fh:
            json.dump({'files': count, 'hits': out}, fh, indent=2)
    by = {}
    for h in fails:
        by[h['rule']] = by.get(h['rule'], 0) + 1
    print('RESULT: %s motion-lint %d files, %d fails %s, %d notes' % (
        'BLOCK' if fails else 'PASS', count, len(fails), json.dumps(by), len(out) - len(fails)))
    return 1 if fails else 0


if __name__ == '__main__':
    sys.exit(main(sys.argv[1:]))
