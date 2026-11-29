#!/usr/bin/env bash
# Baseline reproduction of DIY-VER-014 procedures (regression, VER-010a, independent anchor,
# VER-011b D1/S1, VER-012a D1/S1). Usage: reproduce.sh REPO WORK
#   REPO: clone at fb8910a with diy-d1-002 and diy-s1-002 fetched (read only, never modified)
#   WORK: new or empty scratch directory OUTSIDE REPO
set -u
REPO=$(cd "$1" && pwd); mkdir -p "$2"; WORK=$(cd "$2" && pwd); HERE=$(cd "$(dirname "$0")" && pwd)
IMPL=fb8910a334b1d4ef7da0202683def9a5f93e8ad3; TREE=29d6a6cd1dffd23ba92b1258924b7a1a92c2a261
A=c5dfd2a937b520ae1d0e692568eb3e8539ecbc2434612c72f8d2b319d2b9d74b
fail=0; chk() { if [ "$2" = "$3" ]; then echo "OK    $1 = $2"; else echo "FAIL  $1: got [$2] expected [$3]"; fail=1; fi; }
chk commit "$(git -C "$REPO" rev-parse HEAD)" $IMPL; chk tree "$(git -C "$REPO" rev-parse HEAD^{tree})" $TREE
chk clean_before "$(git -C "$REPO" status --porcelain --untracked-files=all --ignored | wc -l)" 0
chk flagged_index_entries "$(git -C "$REPO" ls-files -v | grep -c '^[a-zS]')" 0
python3 --version; git --version; openssl version
cd "$REPO"
python3 -B research/diy-ver-013/regression.py . "$WORK/regression" > "$WORK/regression.out" 2> "$WORK/regression.err"; chk regression_exit $? 2
chk regression_status "$(python3 -I -c "import json,sys;r=json.load(open(sys.argv[1]));print(r['status'],r['passing_tests'],len(r['suites']))" "$WORK/regression/regression.json")" "REGRESSION_MATCH 262 18"
chk regression_log_digests "$(python3 -I -c "
import json,hashlib,sys;d=sys.argv[1];r=json.load(open(d+'/regression.json'))
print(sum(hashlib.sha256(open(d+'/'+s['suite']+'.'+k,'rb').read()).hexdigest()!=s[k+'_sha256'] for s in r['suites'] for k in ('stdout','stderr')))" "$WORK/regression")" 0
python3 -B research/diy-ver-010a/reproduce.py reproduce . "$WORK/audit-010a" > "$WORK/audit-010a.out" 2>&1; chk ver010a_exit $? 2
chk package_anchor "$(sha256sum "$WORK/audit-010a/commitment.json" | cut -c1-64)" $A
chk independent_anchor "$(python3 -I "$HERE/tools/indep_anchor.py" "$REPO" | head -1)" $A
for c in D1 S1; do l=$(echo $c | tr A-Z a-z)
  python3 -B research/diy-ver-011b/claim.py register . DIY-$c-002 "$A" "$WORK/audit-$l-registration.json" > /dev/null; chk ${l}_register_exit $? 2
  R=$(sha256sum "$WORK/audit-$l-registration.json" | cut -c1-64)
  python3 -B research/diy-ver-011b/claim.py run . "$WORK/audit-010a/package" "$WORK/audit-010a/commitment.json" "$A" DIY-$c-002 "$WORK/audit-$l-registration.json" "$R" "$WORK/audit-$l-claim-run" > "$WORK/audit-$l-claim.out"; chk ${l}_claim_exit $? 2
  python3 -B research/diy-ver-012a/fixture.py . "$WORK/audit-010a/package" "$WORK/audit-010a/commitment.json" DIY-$c-002 "$WORK/audit-$l-registration.json" "$WORK/audit-$l-claim-run" "$WORK/audit-$l-ver012a" > "$WORK/audit-$l-012a.out" 2>&1; chk ${l}_fixture_exit $? 2
  chk ${l}_fixture_status "$(python3 -I -c "import json,sys;r=json.load(open(sys.argv[1]));print(r['status'],r['review_status'],r['acceptance'],r['release_authority'])" "$WORK/audit-$l-012a.out")" "INTEGRATED_RESEARCH_REPRODUCTION_MATCH PENDING_REQUIRED_QUORUMS PENDING False"
done
# Deterministic digests, compared with VPS-reported values (research/diy-ver-012/evidence/ver011b-vps-001.json).
chk d1_registration "$(sha256sum "$WORK/audit-d1-registration.json"|cut -c1-64)" a7870ab48d7e5864c101e0e765a23dd2e15cd16b184e9aa2f40ab685ce30a348
chk s1_registration "$(sha256sum "$WORK/audit-s1-registration.json"|cut -c1-64)" 90890d99475f57880582b1b7a89a01edbf16ed89fef8a5a52dce5d531f8f4973
chk d1_tests_stdout "$(sha256sum "$WORK/audit-d1-claim-run/tests.stdout"|cut -c1-64)" d23c842d6c56933adbe464c2268ca5b4ab9a93b6cd7505fcf6694f7c14fd3386
chk d1_gate_stdout "$(sha256sum "$WORK/audit-d1-claim-run/gate.stdout"|cut -c1-64)" f45daabea34665e3c10f9f05f4eea6c4880005fefb14058eb9dce6aba6685dc1
chk s1_tests_stdout "$(sha256sum "$WORK/audit-s1-claim-run/tests.stdout"|cut -c1-64)" a70148c28d136adfdc7ff67dd1598c19a0e188fbbf5eb8302b809392c3ef8362
chk s1_gate_stdout "$(sha256sum "$WORK/audit-s1-claim-run/gate.stdout"|cut -c1-64)" 7da415b6c1bee9f8909e232f84b996a2c8a1f0aa728995105b86986f26a586d6
chk private_keys_left "$(grep -rl 'PRIVATE KEY' "$WORK" 2>/dev/null | wc -l)" 0
chk clean_after "$(git -C "$REPO" status --porcelain --untracked-files=all --ignored | wc -l)" 0
[ $fail = 0 ] && echo "BASELINE_REPRODUCTION_OK" || { echo "BASELINE_REPRODUCTION_FAILED"; exit 1; }
