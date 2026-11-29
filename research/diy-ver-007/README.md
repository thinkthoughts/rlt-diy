# DIY-VER-007 — Review lifecycle, supersession and revocation

Candidate, unmerged. Python 3.8+ standard library. Fixed history stream and externally
anchored checkpoint. The checkpoint binds exact history bytes, stream identity,
event count and head hash. Each event links the canonical predecessor. Replay
reconstructs active authorization and review-reference state from genesis.

Events: SET_SUBJECT, AUTHORIZE, REGISTER_REVIEW, WITHDRAW_REVIEW,
REVOKE_AUTHORIZATION, REVOKE_KEY. One current reference per scope; replacements
explicitly identify the current review. Old IDs and envelope digests cannot be
reused, old subjects cannot be restored, and key revocation is permanent within
this stream. Authorization revocation invalidates associated current references;
new authorizations may be issued with fresh IDs for nonrevoked keys. Subject changes
invalidate current reviews, not authorizations. Historical review states remain
visible. The complete history is required; no history compaction.

Trust boundary: this is a lifecycle reference checker, NOT an integrated VER-005/006
signature/evidence verifier. The external checkpoint authority attests the event
history; individual events are not signed here. Registered envelope hashes are
references only. Before using a current reference, independently resolve and
authenticate its envelope against the registered authorization, subject and
required evidence via the earlier layers. This integration remains to be implemented.
The checker cannot establish that an externally supplied checkpoint is latest,
or that its authority is trustworthy. Rollback rejection is relative to a trusted
CURRENT checkpoint; an old trusted anchor can still validate an old history.
An authenticated monotonic publication channel or persisted checkpoint and
verified append-only extension is future work. No cross-stream replay protection,
time authority, identity verification, scientific validity, or release authority.
Stable trusted filesystem and runtime assumed.

## Reproduction

    python3 -m unittest -v

Nineteen tests authored; execution pending. Synthetic histories only.
CLI:
    python3 lifecycle.py HISTORY CHECKPOINT TRUSTED_CURRENT_CHECKPOINT_SHA256

Exit 2 means well-formed pending lifecycle result, exit 1 rejects invalid input.
No exit 0 release path. The VER-006 reported test summary is preserved separately
at evidence/ver006-vps-001.json; earlier records unchanged.

Next: independently reproduce and audit; integrate lifecycle authorization,
authenticated review envelopes and exact evidence resolution; define a reviewed
scope-specific acceptance policy with explicit authority, checkpoint freshness
and no silent promotion of scientific conclusions.
