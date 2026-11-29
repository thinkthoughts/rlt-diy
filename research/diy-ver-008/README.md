# DIY-VER-008 — Integrated pending-only acceptance policy

Candidate, unmerged. Python 3.8+ and OpenSSL 3.x. Uses trusted sibling VER-004
through VER-007 modules. Fixed VER-003 v1 package, five mandatory scopes.

An external integrated-policy digest binds the subject, lifecycle stream,
checkpoint digest and resolution-policy digest. The subject binds the offline
package commitment. Current lifecycle references must match exact envelope bytes,
review IDs, subject, scope, authorized reviewer, policy digest and public key digest.
The resolution checker authenticates signatures and resolves required evidence.
Noncurrent supplied reviews are rejected; absent current reviews are rejected.
Control and review bytes are copied into a temporary private directory before
cross-layer checks. Stable trusted source filesystem assumed; concurrent mutation
and compromised runtime outside scope. Package integrity is checked separately.

All scoped reported passes yield READY_FOR_SEPARATE_REVIEW, never approval.
A resolved reported failure blocks; missing obligations remain pending.
No scientific validity, source provenance, human independence or checkpoint
freshness established. External policy authenticity and currentness remain
recipient responsibilities. Package source identities are not independently
replayed by this offline integration; evidence bytes are resolved but their
semantic relationship to claims is not proved. No actual DSC acceptance implied.

Run: python3 -m unittest -v
Fourteen synthetic test methods authored; execution pending.
CLI: python3 integrate.py PACKAGE COMMITMENT REVIEWS HISTORY CHECKPOINT POLICY TRUSTED_POLICY_SHA256
Exit 2 for well-formed pending outcomes, 1 for rejection, 2 for usage.
No exit 0 release. VER-007 operator test summary preserved separately.
Next: end-to-end adversarial audit, reproducible source-backed package fixture,
scope applicability and external acceptance authority review.
