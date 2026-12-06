import os
def build(c):
    S = c.sh("14-writeup-check.py")
    cap = c.write("cap-card.png", "not really a png, only has to exist")
    good = f"""# Critique: song card
Ready to ship: no. The tap target is too small on the card (blocking 1, should-fix 1, 1 questions for a person).

## Findings
1. severity: blocking
   criterion: touch target at least 44 px
   capture: cap-card.png
   location: button "Play" on the song card
   label: seen in capture
2. severity: should-fix
   criterion: contrast on secondary text
   capture: cap-card.png
   location: grey subtitle under the song name
   label: seen in capture
3. severity: question
   criterion: swipe to dismiss feels 1:1
   capture: n/a
   location: bottom sheet
   label: needs a real device

coverage: routes /home and /song/1, widths 390 and 1440, empty and long-name states; not reviewed: offline, landscape.
"""
    g = c.write("crit-good.md", good)
    c.run("pass", "critique: ship line, coverage, 3 findings with all fields and a real capture", f"python3 -B {S} critique {g}", "zero")
    c.run("fail", "critique with no ship line", f"python3 -B {S} critique {c.write('crit-noship.md', good.replace('Ready to ship: no. The tap target is too small on the card (blocking 1, should-fix 1, 1 questions for a person).', 'Looks mostly fine, a few things to fix.'))}", "nonzero")
    c.run("fail", "critique finding whose capture file does not exist", f"python3 -B {S} critique {c.write('crit-nocap.md', good.replace('capture: cap-card.png', 'capture: missing-shot.png', 1))}", "nonzero")
    c.run("fail", "critique finding with neither label", f"python3 -B {S} critique {c.write('crit-nolabel.md', good.replace('   label: seen in capture' + chr(10), '', 1))}", "nonzero")
    c.run("fail", "critique ship-line counts do not match the findings", f"python3 -B {S} critique {c.write('crit-count.md', good.replace('blocking 1, should-fix 1', 'blocking 3, should-fix 0'))}", "nonzero")
    c.run("fail", "critique coverage line that never says what was not reviewed", f"python3 -B {S} critique {c.write('crit-cov.md', good.replace('; not reviewed: offline, landscape.', '.'))}", "nonzero")
    hand = """# Handoff: song card (gray-only spec sheet)
approval: "athena builds all 16 as-is"
| code | what | value |
|---|---|---|
| S1 | padding card | 16px |
| S2 | gap title/sub | [TBD] |
| H1 | row height | 56px |
| R1 | card radius | 12px |
motion: what moves | tier | curve | duration | interrupt | start | stagger | source | why
"""
    c.run("pass", "handoff: S#/H#/R# with values or [TBD], motion columns, verified approval quote", f"python3 -B {S} handoff {c.write('hand-good.md', hand)}", "zero")
    c.run("fail", "handoff: a measurement with no value and no [TBD]", f"python3 -B {S} handoff {c.write('hand-novalue.md', hand.replace('[TBD]', 'about right'))}", "nonzero")
    c.run("fail", "handoff: no approval quote", f"python3 -B {S} handoff {c.write('hand-noappr.md', hand.replace('approval: \"athena builds all 16 as-is\"', ''))}", "nonzero")
    c.run("fail", "handoff: approval quote Jose never said", f"python3 -B {S} handoff {c.write('hand-fakeappr.md', hand.replace('athena builds all 16 as-is', 'ship every pixel of this to maurice tonight'))}", "nonzero")
    mp = """| row | approved | measured | pass/fail |
|---|---|---|---|
| start | 0 ms | 0 ms | PASS |
| duration | 200 ms | 240 ms | FAIL |
| easing | ease-out | ease-out | PASS |
"""
    c.run("pass", "motion-proof table with approved, measured, PASS/FAIL", f"python3 -B {S} motion-proof {c.write('mp-good.md', mp)}", "zero")
    c.run("fail", "motion-proof row with measured [TBD] and no result", f"python3 -B {S} motion-proof {c.write('mp-bad.md', mp.replace('| 240 ms | FAIL', '| [TBD] | maybe'))}", "nonzero")
