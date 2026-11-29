# DIY-VER-010b — Authorization and lifecycle repair primitives

Unmerged candidate; A1/A3/A4 partial repairs. Existing VER-005–009 preserved.
Python 3.8+ and OpenSSL 3.x. Three operations: verify a monotonic lifecycle
extension against independently trusted old and new checkpoints; sign a new
domain-separated bound review; evaluate a fixed-scope distinct-key quorum.

A1: verify both anchored histories, same stream and exact canonical event prefix.
Equal checkpoint is allowed (idempotence), rollback and fork rejected. Caller
must independently persist the latest accepted anchor and authenticate the new
anchor. No state persistence, atomic update, authenticated publication or
freshness oracle implemented here.

A3: fixed policy binds subject, stream, authorization IDs, unique reviewer IDs,
unique reviewer key digests, excluded author key digests, scopes and minimum
distinct-key counts. No proof of distinct humans, complete author inventory,
or independent policy authority. One key cannot count twice for a given scope;
a reported FAIL blocks even if a quorum of PASS votes exists. Missing votes
remain pending. Evidence is referenced, not resolved by this primitive.

A4: new signed body binds stream and authorization ID alongside the original
review. Domain separation prevents old VER-005 signatures from being treated as
new signatures. Does not yet enforce active lifecycle authorization or replay
across separate evaluations of the same stream. Integration with VER-006/007/008
and source-backed reproduction is a remaining obligation. Do not treat quorum
as acceptance or as current authorization.

CLI:
    python3 trust.py extension OLD_HISTORY OLD_CHECKPOINT OLD_ANCHOR NEW_HISTORY NEW_CHECKPOINT NEW_ANCHOR
    python3 trust.py sign BODY PRIVATE_KEY OUTPUT
    python3 trust.py quorum POLICY ANCHOR [ENVELOPE PUBLIC_KEY]...
Exit 2 = valid pending result; 1 = rejected; 64 = usage. No release path.
Trusted runtime and stable filesystem assumed. No real keys committed.
Run: python3 -m unittest -v
19 authored tests, not yet executed. Synthetic keys only.

VER-010a operator-reported reproduction is preserved in evidence/ver010a-vps-001.json;
checkout and tree separately matched GitHub metadata in the prior review.
Raw log bytes were not independently obtained or hashed.
