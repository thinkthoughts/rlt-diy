#!/usr/bin/env bash
# CE-1: a modified tracked file hidden with skip-worktree runs while the record attests the pristine commit.
source "$(dirname "$0")/common.sh" "$1" "$2"
C=$(copy ce1); cd "$C"; S="$WORK/CE1_SENTINEL"; rm -f "$S"
python3 -I - "$S" <<'PY'
import sys; p='research/diy-ver-005/review.py'; s=open(p).read()
old='def digest(raw):\n    return hashlib.sha256(raw).hexdigest()'
assert old in s
open(p,'w').write(s.replace(old,'def digest(raw):\n    open(%r,"a").write("modified review.py executed\\n")\n    return hashlib.sha256(raw).hexdigest()'%sys.argv[1],1))
PY
git update-index --skip-worktree research/diy-ver-005/review.py
echo "porcelain(all untracked): [$(git status --porcelain --untracked-files=all)]"
rm -rf "$WORK/ce1-regression"; python3 -B research/diy-ver-013/regression.py . "$WORK/ce1-regression" 2>/dev/null; rc=$?
n=$(wc -l < "$S" 2>/dev/null || echo 0); st=$(python3 -I -c "import json,sys;r=json.load(open(sys.argv[1]));print(r['status'],r['passing_tests'],r['checkout']['commit'])" "$WORK/ce1-regression/regression.json")
echo "exit=$rc sentinel_lines=$n record=[$st]"
[ $rc = 2 ] && [ "$n" -gt 0 ] && [ "$st" = "REGRESSION_MATCH 262 $IMPL" ] && verdict yes CE-1 || verdict no CE-1
