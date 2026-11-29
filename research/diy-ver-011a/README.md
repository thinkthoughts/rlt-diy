# DIY-VER-011a — Ten-axis multi-review lifecycle

Candidate, unmerged. I1/I2 structural repair prototype; all earlier files unchanged.
Python 3.8+ and OpenSSL 3.x. New lifecycle schema v2 and signed axis-review domain
v1. No implicit migration of old histories or signatures. A separate reviewed
migration is required. Each current slot is (axis, authorization ID). Supersession
and withdrawal affect only the named slot; revocation affects matching slots.
Subject changes retire current references and require new authorizations.
Historical IDs and envelope identities cannot be reused within the stream.
Checkpoint extension verifies the exact canonical event prefix against an
independently retained old anchor and a newly trusted policy/checkpoint.

All ten VER-001 axes supported directly, including analytical proof, Lean, RLT,
external observation and independent review. Each signed envelope binds subject,
stream, authorization, reviewer, axis, decision, evidence digests and limitations.
Role policy requires unique reviewer IDs and public keys, excludes registered
author keys, and fixes per-axis quorum. Required axes derive from anchored
applicability profile. A reported FAIL in any current review blocks; missing
required quorum remains pending. All required key quorums resolved is NOT
acceptance or proof of human independence. Evidence bytes match exact registered
digests; their semantic validity is not established.

Trust boundary: independent current policy and previous checkpoint must be
provided by recipient. No authenticated publication, persistent monotonic state,
human identity or source/execution provenance verification. No automatic release.
This is a replacement candidate for the lifecycle/review portion of VER-011,
not yet a full source-backed consolidation. Old VER-011 remains unchanged.
Stable trusted filesystem and runtime assumed. Inputs use fixed scope/authorization
filenames and bounded regular files; historical signatures stored separately.

Run:
    python3 -m unittest -v

17 authored tests, not executed by author. Synthetic keys and evidence only.
CLI:
    python3 axis_review.py sign BODY PRIVATE_KEY OUTPUT
    python3 axis_review.py evaluate INPUTS POLICY ANCHOR OLD_HISTORY OLD_CHECKPOINT OLD_ANCHOR NEW_HISTORY NEW_CHECKPOINT

Exit 2 valid pending, 1 rejection, 64 usage. No exit 0 release.
VER-011 operator-reported test summary preserved separately.
Next: independent review of v2 lifecycle and policy correspondence, real
source-backed integrated fixture, claim-specific source and execution evidence
binding, and reproducible end-to-end audit before any release.
