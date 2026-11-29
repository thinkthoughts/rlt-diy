#!/usr/bin/env bash
# Full audit reproduction. Usage: run-all.sh REPO WORK   (≈ 10–15 min; WORK outside REPO)
set -u
REPO=$(cd "$1" && pwd); mkdir -p "$2"; WORK=$(cd "$2" && pwd); HERE=$(cd "$(dirname "$0")" && pwd)
"$HERE/reproduce.sh" "$REPO" "$WORK" | tee "$WORK/reproduce.log" || exit 1
for ce in ce1-skip-worktree ce2-ignored-shadow ce3-pythonpath ce4-untracked-claim; do
  "$HERE/ce/$ce.sh" "$REPO" "$WORK" | tee "$WORK/$ce.log"; done
python3 -I -B "$HERE/ce/f10-validate-gate.py" "$REPO" | tee "$WORK/f10.log"
export AUDIT_REPO="$REPO" AUDIT_WORK="$WORK" AUDIT_SCEN="$WORK/scen"
python3 -I -B "$HERE/tools/scenarios.py" P A | tee "$WORK/scenarios-P-A.jsonl"
python3 -I -B "$HERE/tools/scenarios.py" A7R N | tee "$WORK/scenarios-A7R-N.jsonl"
# Mutation sweep runs on a disposable copy (it rewrites files in place, then restores them).
rm -rf "$WORK/mut"; cp -a "$REPO" "$WORK/mut"
python3 -I -B "$HERE/tools/mutate.py" "$WORK/mut" diy-ver-012/integrate.py diy-ver-011a/axis_review.py diy-ver-011b/claim.py > "$WORK/mutants.jsonl"
python3 -I -B "$HERE/tools/mutate2.py" "$WORK/mut" "$WORK/mutants.jsonl" | tee "$WORK/mutants2.txt"
# The frozen checkout must end exactly as it started (no bytecode, no untracked or ignored files).
n=$(git -C "$REPO" status --porcelain --untracked-files=all --ignored | wc -l); f=$(git -C "$REPO" ls-files -v | grep -c '^[a-zS]')
echo "frozen_checkout_entries_after=$n flagged_index_entries_after=$f" | tee "$WORK/frozen-checkout-after.log"
python3 -I -B "$HERE/tools/check_results.py" "$WORK"
