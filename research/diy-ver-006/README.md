# DIY-VER-006 — Evidence resolution and acceptance obligations

Candidate, unmerged. Python 3.8+ and OpenSSL 3.x, with the trusted sibling VER-005 checker.
Five fixed review scopes, independently required rather than derived from the received
reviews. An external policy SHA-256 anchors the subject, exact required evidence
digests per scope and each authorized reviewer policy digest. Review triplets use
fixed scope-based filenames; evidence files use their SHA-256 digest plus .evidence.
Each present review must pass VER-005 signature and policy checks, match the subject
and scope, have a distinct review ID, and reference exactly the required evidence.
All referenced bytes must exist and match. Missing entire review triplets remain
pending; incomplete triplets or invalid evidence reject.

Reported FAIL blocks the scoped aggregate. All reported PASS yields
ALL_SCOPED_REPORTS_RESOLVED, NOT acceptance. The fixed profile intentionally
requires all five scopes, even physical validation, and is a synthetic demonstration;
scope-specific applicability or explicit deferral needs a future policy. No semantic
validation of evidence, independent identity/role verification, freshness, revocation,
cross-package replay prevention, or production release authority. Trusted stable
filesystem and pinned checker assumed; concurrent mutation outside scope. No claim
that arbitrary extra files in review directory are validated (only addressed files).
No real signatures or keys committed. Test scenario inspired by DSC-002b is synthetic,
not a signed assessment of the real project. The reported VER-005 execution is
preserved separately in evidence/ver005-vps-001.json.

Run from research/diy-ver-006:

    python3 -m unittest -v

Fifteen test methods authored; execution pending. CLI:
    python3 resolve.py REVIEW_DIRECTORY POLICY TRUSTED_POLICY_SHA256

Exit 2 for well-formed pending results, including resolved reported FAIL; inspect status.
Exit 1 on invalid input; usage 2. No exit 0 release. This distinction is deliberate:
a valid negative review is not malformed evidence. No automatic acceptance mechanism.

Next: independent audit and reproduction, scope-specific policy, reviewer lifecycle
and revocation, explicit authority and decision records.
