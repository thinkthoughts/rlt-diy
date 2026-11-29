#!/usr/bin/env bash
# CE-4: an untracked shadow runs inside claim.py run, which still reports PINNED_CLAIM_EXECUTION_MATCH.
# Requires WORK/audit-010a and WORK/audit-d1-registration.json from reproduce.sh.
source "$(dirname "$0")/common.sh" "$1" "$2"
C=$(copy ce4); cd "$C"; export CE4_SENTINEL="$WORK/CE4_SENTINEL"; rm -f "$CE4_SENTINEL"
cp "$HERE/tempfile_shadow_sentinel.py" research/diy-ver-011b/tempfile.py
echo "porcelain: [$(git status --porcelain --untracked-files=all)]"
A=c5dfd2a937b520ae1d0e692568eb3e8539ecbc2434612c72f8d2b319d2b9d74b; R=$(sha256sum "$WORK/audit-d1-registration.json"|cut -c1-64)
rm -rf "$WORK/ce4-claim"
python3 research/diy-ver-011b/claim.py run . "$WORK/audit-010a/package" "$WORK/audit-010a/commitment.json" $A DIY-D1-002 "$WORK/audit-d1-registration.json" $R "$WORK/ce4-claim" > "$WORK/ce4-claim.out"; rc=$?
st=$(python3 -I -c "import json,sys;print(json.load(open(sys.argv[1]))['status'])" "$WORK/ce4-claim.out")
echo "exit=$rc status=$st sentinel=[$(cat "$CE4_SENTINEL" 2>/dev/null)]"
[ $rc = 2 ] && [ "$st" = PINNED_CLAIM_EXECUTION_MATCH ] && [ -s "$CE4_SENTINEL" ] && verdict yes CE-4 || verdict no CE-4
