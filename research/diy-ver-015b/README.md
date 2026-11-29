# DIY-VER-015b — Isolated claim and fixture execution

Stage A launcher copied into this directory with a correction: claim.py run
takes six input arguments after repository, not seven. Fixture takes five.
Require absolute input paths because the child runs in a temporary checkout.
Historical launcher and audit files unchanged. Three mocked dispatch tests
authored, not run by author. No full positive claim or fixture execution
claimed. Use this version, not VER-015, for claim and fixture actions.

From a clean repository, fetch D1/S1 pins:
    git fetch origin diy-d1-002 diy-s1-002
    python3 -B -m unittest discover -s research/diy-ver-015b -v

Use the previously reproduced package /tmp/diy-ver010a-run1/package and
commitment /tmp/diy-ver010a-run1/commitment.json, with independently recomputed
anchor c5dfd2a937b520ae1d0e692568eb3e8539ecbc2434612c72f8d2b319d2b9d74b.
Use /tmp/d1-registration.json and /tmp/s1-registration.json from VER-011b.
The pinned inner implementation rechecks all source and registration bytes.
No reliance on a historical execution record for the new claim run.

    P=$(git rev-parse HEAD)
    A=c5dfd2a937b520ae1d0e692568eb3e8539ecbc2434612c72f8d2b319d2b9d74b
    PK=/tmp/diy-ver010a-run1/package
    CM=/tmp/diy-ver010a-run1/commitment.json
    R=a7870ab48d7e5864c101e0e765a23dd2e15cd16b184e9aa2f40ab685ce30a348
    python3 -I -S -B research/diy-ver-015b/isolate.py . "$P" claim /tmp/diy-ver015b-d1 "$PK" "$CM" "$A" DIY-D1-002 /tmp/d1-registration.json "$R"
    python3 -I -S -B research/diy-ver-015b/isolate.py . "$P" fixture /tmp/diy-ver015b-d1-fixture "$PK" "$CM" DIY-D1-002 /tmp/d1-registration.json /tmp/diy-ver015b-d1

Repeat with S1, /tmp/s1-registration.json, distinct s1 output directories,
and registration anchor 90890d99475f57880582b1b7a89a01edbf16ed89fef8a5a52dce5d531f8f4973.
Use new output directories. Expected outer ISOLATED_EXECUTION_MATCH and
exit 2, inner claim PINNED_CLAIM_EXECUTION_MATCH, fixture
INTEGRATED_RESEARCH_REPRODUCTION_MATCH / PENDING_REQUIRED_QUORUMS.
Confirm raw record hashes and clean checkout after each step. Synthetic
keys only. No operator authentication, physical validation, acceptance
or release authority. F1/F11 and legacy migration remain open.
