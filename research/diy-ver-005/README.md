# DIY-VER-005 — Scoped authenticated review envelope

Candidate, unmerged. Python 3.8+ and OpenSSL 3.x CLI with Ed25519 support.
Uses real public-key signatures over a domain-separated deterministic JSON encoding.
No private keys committed. Unit tests generate ephemeral synthetic keys and delete them.

A review binds a reviewer ID, review ID, repository, exact commit, artifact anchor,
one scope, reported decision, evidence digest references and limitations. The recipient
independently obtains a trusted SHA-256 digest of a policy binding a public-key DER
digest, subject, reviewer ID, authorized scopes and excluded author IDs. The policy
digest is an external trust root, not a signature or independent proof of identity.
A trusted policy issuer must establish identity and roles outside this checker.

The signature authenticates the signed bytes relative to the pinned key, not the
truth of the review. Distinct IDs are not proof of independent people; the excluded
author check is policy-based only. Evidence digest references are not resolved here.
No revocation, timestamp authority, freshness or replay prevention implemented.
Do not use this prototype for production approval. No release authority, even for a
signed PASS. Assumes trusted OpenSSL, Python, checker, filesystem and policy channel.

Run:

    python3 -m unittest -v

Fifteen test methods authored; execution pending. No dependency installation required
if OpenSSL 3 is already available. The actual CLI is:

    python3 review.py sign REVIEW PRIVATE_KEY OUTPUT
    python3 review.py verify ENVELOPE PUBLIC_KEY POLICY TRUSTED_POLICY_SHA256

Signing uses an existing private key; never send it to a reviewer or commit it.
Success exits 2 (pending); rejection 1; usage 2. No exit 0 release.

## Prospective DSC application

DSC-002b independent VPS run at 08c26b7d3ac2af6a4c498eb4a5b4772bea5d4833
reported Lean declaration checks and identity PASS but full pipeline FAIL. A future
review may separately sign scoped statements about those results, after evidence
bytes are independently pinned. No review signature, reviewer authorization, or
DSC acceptance is asserted here. Do not substitute a signed report for execution.

VER-004 tests are still awaiting reported reproduction. This branch preserves all
prior files. Next: independent execution, audit canonicalization and trust policy,
and add a separate evidence-resolution and replay/revocation protocol.
