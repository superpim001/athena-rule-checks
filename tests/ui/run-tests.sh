#!/usr/bin/env bash
# Tests for ui/17-23. Each check must PASS its good fixture, BLOCK its bad fixture with the expected
# number of FAIL lines, and exit 2 on bad usage. Logs go to tests/ui/logs/ (kept, never deleted).
set -u
cd "$(dirname "$0")/../.."
F=tests/ui/fixtures; L=tests/ui/logs; mkdir -p "$L"
export UI_CHECK_WORK=$PWD/tests/ui/work
pass=0; fail=0
t() { # name expected_exit expected_fail_lines cmd...
  local name=$1 want=$2 wantf=$3; shift 3
  "$@" > "$L/$name.log" 2>&1; local got=$?
  local nf; nf=$(grep -c '^FAIL' "$L/$name.log")
  if [ "$got" = "$want" ] && { [ "$wantf" = "-" ] || [ "$nf" = "$wantf" ]; }; then
    pass=$((pass+1)); echo "ok   $name (exit $got, $nf FAIL lines)"
  else
    fail=$((fail+1)); echo "FAIL $name (exit $got want $want, $nf FAIL lines want $wantf)"; tail -5 "$L/$name.log"
  fi
}
t contrast-good 0 0 node ui/17-contrast-check.mjs $F/good.html
t contrast-bad  1 1 node ui/17-contrast-check.mjs $F/bad.html
t contrast-usage 2 0 node ui/17-contrast-check.mjs
t tap-good 0 0 node ui/18-tap-target-check.mjs $F/good.html
t tap-bad  1 1 node ui/18-tap-target-check.mjs $F/bad.html
t focus-good 0 0 node ui/19-focus-style-check.mjs $F/good.html
t focus-bad  1 1 node ui/19-focus-style-check.mjs $F/bad.html
t overflow-good 0 0 node ui/20-overflow-check.mjs $F/good.html
t overflow-bad  1 - node ui/20-overflow-check.mjs $F/bad.html
t type-good 0 0 node ui/23-type-scale-check.mjs $F/good.html
t type-bad  1 1 node ui/23-type-scale-check.mjs $F/bad.html
t motion-good 0 0 python3 -B ui/21-motion-lint.py $F/motion-good.css
t motion-bad-css 1 4 python3 -B ui/21-motion-lint.py $F/motion-bad.css
t motion-bad-tsx 1 6 python3 -B ui/21-motion-lint.py $F/motion-bad.tsx
t motion-good-tsx 0 0 python3 -B ui/21-motion-lint.py $F/motion-good.tsx
t motion-usage 2 0 python3 -B ui/21-motion-lint.py
t safe-good 0 0 python3 -B ui/22-caption-safe-zone.py $F/safe-good.json
t safe-bad  1 4 python3 -B ui/22-caption-safe-zone.py $F/safe-bad.json
t safe-usage 2 0 python3 -B ui/22-caption-safe-zone.py
echo "tests: $pass passed, $fail failed"
[ "$fail" = 0 ]
