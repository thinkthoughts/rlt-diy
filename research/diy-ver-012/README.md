# DIY-VER-012 — End-to-end pending-only integration candidate

Connects fixed D1/S1 source registration, historical execution record and exact
log bytes, operator key attestation, fresh execution, preflight and ten-axis
current review evaluation. Earlier implementations unchanged. Unmerged.
An external policy digest binds claim, package, registration, execution,
operator identity/key/run/envelope and axis policy. Separate trusted old
checkpoint required. Operator attestation uses a new signature domain.
It authenticates possession of the pinned key and exact record references,
not the human operator or historical execution truth. Fresh local execution
provides a distinct check. No requirement that operator and reviewer be different
people; role separation and publication trust need external governance.
Software execution review evidence must bind registration, execution and
operator envelope. Missing required reviews remain pending; a reported failure
blocks. No release or scientific acceptance. The status INTEGRATED_RESEARCH_REPRODUCTION_MATCH
means the procedure ran with matching source/record identities, not that every
review quorum was met. Stable trusted filesystem, Git and runtime assumed.
Historical checker commit/tree verified; no trusted allowlist of historical
checker commits beyond external policy's record anchor.

Inputs root: registration.json, execution.json, tests.stdout, tests.stderr,
gate.stdout, gate.stderr, operator.json, operator.pem, axis-policy.json;
reviews/ contains 011a applicability, roles, current signatures and evidence
files. History/checkpoints separately provided. All digests exact byte SHA256.
Operator body schema: schema_version=1, operator_id, run_id, subject, claim_id,
registration_sha256, execution_sha256. See 011a for review policy format.

Run unit tests:
    python3 -m unittest -v

15 authored tests cover operator signatures and historical record/log
correspondence. No author-side execution; integrated evaluator not exercised
by these tests. A real fixture builder and end-to-end reproduction are the next
milestone, followed by independent adversarial audit. No private keys committed.

CLI:
    python3 integrate.py sign BODY KEY OUTPUT
    python3 integrate.py evaluate REPO PACKAGE COMMITMENT INPUTS POLICY ANCHOR OLD_HISTORY OLD_CHECKPOINT OLD_ANCHOR NEW_HISTORY NEW_CHECKPOINT FRESH_OUTPUT
Exit 2 valid pending, 1 rejection, 64 usage. No release path.

VER-011b operator-reported D1/S1 execution summaries preserved separately.
Raw records and logs not obtained or independently hashed.
