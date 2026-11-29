# DIY-VER-013 — Regression and release preparation

Unmerged candidate. Baseline ae6a31bf64355db031927910f22c2ee4885b3da7, tree 7739e381373e93daacff83c49ea52c2ad8819ec3.
Fixed inventory: 16 baseline verification suites (239 methods) plus 11 D1
and 12 S1 tests from the independently pinned package profile (262 total).
The runner uses separate Python processes, checks exact test counts and
zero skips/failures/errors/expected failures/unexpected successes, saves
stdout and stderr and hashes them. Baseline tracked files must match outside
this directory. Clean checkout before and after. No untrusted package code
is executed; D1/S1 built from pinned Git objects. Stable local filesystem,
Git, interpreter, dependencies and baseline code trusted. Not hermetic.
No runner unit tests added; the actual full regression is the next check.
Timeout or preflight failure can leave partial logs and no final record.

From clean repository root, fetch all objects needed by the fixed profile:
    git fetch origin diy-d1-002 diy-s1-002
    python3 research/diy-ver-013/regression.py . /tmp/diy-ver013-regression
    echo "Regression exit: $?"

Expected REGRESSION_MATCH, 18 suites, 262 passing tests, exit 2.
Exit 1 failure/rejection; 64 usage. Output must be new and outside repo.
Use a fresh output path on retry. Raw logs and regression.json retained.
No release authority. No scientific or human independence claim.
Prior two integrated fixture results preserved as operator-reported evidence.
The candidate commit/tree and regression record digest must be independently
recorded after execution; do not mistake the pinned baseline for the new commit.

Release gates: actual regression, raw evidence inventory and independent audit,
repair/retest if needed, explicit release decision. No merge in this milestone.
