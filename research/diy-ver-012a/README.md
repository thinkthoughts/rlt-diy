# DIY-VER-012a — Synthetic trust fixture over actual source-backed execution

Unmerged candidate. Generates separate operator and two reviewer test keys
in a disposable directory; copies existing historical record/log bytes and
registration; creates signed operator attestation, two PENDING software
execution reviews, anchored applicability and role policies, and old/new
version-2 lifecycle checkpoints. Invokes the actual VER-012 evaluator, which
rechecks pinned Git package and historical logs and freshly executes the claim.
All private fixture keys deleted on normal temporary-directory cleanup.
Original source package, records and logs are read only. No real operator
identity or independent reviewer endorsement inferred. All other axes remain
unreviewed. Fixture policy anchors are generated locally, not independently
published. This is a test of integration, not independent trust establishment.

Six small wrapper tests authored, not executed by author. Full actual integration
must be reproduced separately on VPS using prior D1/S1 evidence. No release path.
Output must be new and outside repo. A failure may leave partial output;
use a new output path for retry. Python 3.8+ and OpenSSL 3.x.

From repo root after fetching the pinned branches:
    python3 research/diy-ver-012a/fixture.py . /tmp/diy-ver010a-run1/package /tmp/diy-ver010a-run1/commitment.json DIY-D1-002 /tmp/d1-registration.json /tmp/d1-claim-run /tmp/d1-ver012a
    echo "D1 integrated exit: $?"
Repeat for S1 using corresponding s1 paths. Expected
INTEGRATED_RESEARCH_REPRODUCTION_MATCH, PENDING_REQUIRED_QUORUMS, exit 2.
Exit 1 rejection, 64 usage. Result summary in output/result.json.
VER-012 operator-reported component execution preserved separately.
