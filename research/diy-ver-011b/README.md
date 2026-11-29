# DIY-VER-011b — Claim-specific source and execution correspondence

Unmerged pending-only candidate. Fixed D1/S1 synthetic fixture claims only.
Registers exact specification, candidate README, implementation/test and fixture
blob identities from the independent VER-003 profile. Candidate subject commit
must match the registered claim; package anchor binds the shared 19-file package.
Fresh execution uses independently pinned Git blobs in disposable directories,
not arbitrary package code. Requires exactly 11 D1 or 12 S1 successful tests,
no skips or expected failures, and expected scoped gate verdict with exit 2.
Raw stdout/stderr and digests, commands and checkout identity recorded separately
from invariant registration. No live transactions or physical observations.

The optional bind_review function verifies an 011a signature referencing exact
registration and execution record bytes. It does not authenticate the execution
operator or prove that a supplied record was actually produced by run(), nor
does it check current lifecycle authorization. Those checks remain open.
This is source/identity and fixture-execution correspondence, not semantic proof
of specification fidelity. Trusted code, runtime, local Git objects and stable
filesystem assumed. Partial output on failure is not a valid execution record.
No production acceptance or release authority. Old branches unchanged.

Run unit tests: python3 -m unittest -v
15 authored tests, not executed by author; actual Git-backed run separate.

From repo root after fetching diy-d1-002 and diy-s1-002, reuse the verified
010a package at /tmp/diy-ver010a-run1 (or build a fresh one with 010a).
Use the independently recorded package anchor:
    A=c5dfd2a937b520ae1d0e692568eb3e8539ecbc2434612c72f8d2b319d2b9d74b
    python3 research/diy-ver-011b/claim.py register . DIY-D1-002 "$A" /tmp/d1-registration.json
    R=$(sha256sum /tmp/d1-registration.json | cut -d' ' -f1)
    python3 research/diy-ver-011b/claim.py run . /tmp/diy-ver010a-run1/package /tmp/diy-ver010a-run1/commitment.json "$A" DIY-D1-002 /tmp/d1-registration.json "$R" /tmp/d1-claim-run
    echo "Claim exit: $?"
Repeat with DIY-S1-002 and fresh s1 paths. Expected PINNED_CLAIM_EXECUTION_MATCH,
exit 2; 1 rejection, 64 usage. Locally computed registration digest is not
independent authorization; registration is checked against fixed source profile.
No exit 0 release. VER-011a reported execution preserved separately.
