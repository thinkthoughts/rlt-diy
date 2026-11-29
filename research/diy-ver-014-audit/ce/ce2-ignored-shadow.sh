#!/usr/bin/env bash
# CE-2: one git-ignored stdlib shadow in the runner directory forges REGRESSION_MATCH with zero tests executed.
source "$(dirname "$0")/common.sh" "$1" "$2"
C=$(copy ce2); cd "$C"
echo "research/diy-ver-013/tempfile.py" >> .git/info/exclude
cp "$HERE/tempfile_shadow_forge.py" research/diy-ver-013/tempfile.py
echo "porcelain(all untracked): [$(git status --porcelain --untracked-files=all)]  ignored: [$(git status --porcelain --ignored)]"
rm -rf "$WORK/ce2-regression"; python3 -B research/diy-ver-013/regression.py . "$WORK/ce2-regression" 2>/dev/null; rc=$?
st=$(python3 -I -c "import json,sys;r=json.load(open(sys.argv[1]));print(r['status'],r['passing_tests'],r['runner_sha256'])" "$WORK/ce2-regression/regression.json")
forged=$(grep -l "FORGED: no tests executed" "$WORK"/ce2-regression/*.stderr | wc -l)
echo "exit=$rc record=[$st] suites_forged=$forged record_sha256=$(sha256sum "$WORK/ce2-regression/regression.json"|cut -c1-64)"
[ $rc = 2 ] && [ "$forged" = 18 ] && [ "${st%% *}" = REGRESSION_MATCH ] && verdict yes CE-2 || verdict no CE-2
