#!/usr/bin/env bash
# CE-3: PYTHONPATH alone forges the record against the UNTOUCHED checkout (REPO is read only).
source "$(dirname "$0")/common.sh" "$1" "$2"
mkdir -p "$WORK/ce3-shadow"; cp "$HERE/tempfile_shadow_forge.py" "$WORK/ce3-shadow/tempfile.py"
before=$(git -C "$REPO" status --porcelain --untracked-files=all --ignored | wc -l)
rm -rf "$WORK/ce3-regression"; ( cd "$REPO" && PYTHONPATH="$WORK/ce3-shadow" python3 -B research/diy-ver-013/regression.py . "$WORK/ce3-regression" 2>/dev/null ); rc=$?
after=$(git -C "$REPO" status --porcelain --untracked-files=all --ignored | wc -l)
forged=$(grep -l "FORGED: no tests executed" "$WORK"/ce3-regression/*.stderr | wc -l)
echo "exit=$rc suites_forged=$forged porcelain_before=$before after=$after record_sha256=$(sha256sum "$WORK/ce3-regression/regression.json"|cut -c1-64)"
[ $rc = 2 ] && [ "$forged" = 18 ] && [ "$before" = 0 ] && [ "$after" = 0 ] && verdict yes CE-3 || verdict no CE-3
