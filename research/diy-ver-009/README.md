# DIY-VER-009 — End-to-end adversarial audit

Status: author-side static review and authored regression suite; independent audit
and execution pending. Baseline 953f8cd549684e39d4ecbce465b212bc15ab01ea.
No prior implementation files modified. No acceptance or release authority.

## Findings

A1 HIGH — freshness external. Old trusted policy/checkpoint can still restore
a historically ready result after revocation. This is a documented trust boundary,
not a break of SHA-256. Require an authenticated current checkpoint channel and
persisted monotonic state with verified append-only extension before operational use.

A2 HIGH — source and semantic correspondence external. VER-004 checks manifest
syntax and bytes, not Git provenance. VER-006 resolves digest references but does
not establish that evidence supports the subject or claim. The synthetic VER-008
fixture itself demonstrates that arbitrary text and a single key can yield READY.
This is within the pending-only contract, but READY must not be interpreted as
scientific readiness. Add source-backed package reproduction and typed evidence
obligations before any acceptance decision.

A3 HIGH — independence and authorization authority external. Distinct IDs are
not distinct humans; one key can sign all scopes. The external policy authorizes
roles but does not independently establish them. Require a trusted role registry,
author/reviewer separation and a reviewed quorum policy appropriate to the claim.

A4 MEDIUM — cross-stream replay. Signed review body binds subject but not lifecycle
stream or authorization identity. Same signed review can be registered in another
stream under newly trusted policy. This is a documented scope limit; domain-bind
future signed review versions to stream and authorization identities, or explicitly
define portable review semantics and replay policy.

A5 MEDIUM — CLI exit ambiguity. Usage error and valid pending result both exit 2.
Automation must not treat exit 2 alone as valid verification. Separate usage and
pending codes or enforce a machine-readable status schema and invocation contract.

A6 MEDIUM — fixed applicability. All five scopes required, including physical
validation for pure mathematical work. No typed distinction among not applicable,
deferred and required. Define applicability with explicit authorized rationale;
do not silently remove obligations.

A7 MEDIUM — runtime and filesystem assumptions. OpenSSL selected from PATH,
Python sibling imports and regular-file checks presume trusted runtime and stable
filesystem. No isolation from malicious concurrent writers or tool replacement.
Define reproducible runtime and immutable input snapshot profile. No concurrent
mutation exploit executed.

A8 LOW — test provenance. Operator summary does not bind checkout or runtime
identity. Capture exact commit/tree, Python/OpenSSL versions, commands and raw
test logs separately from invariant artifact evidence.

## Controls

Sixteen additional authored tests: positive baseline, cross-layer key/reviewer/
policy/identity mismatch, missing obligation, valid substituted package, invalid
signature with reanchored history, revoked/withdrawn reviews, rollback against
new checkpoint, and explicit characterization of one-key readiness, arbitrary
evidence, cross-stream reuse and CLI ambiguity.

Characterization tests intentionally assert current limitations. Their PASS
does not mean the limitations are repaired. The new suite imports the existing
VER-008 synthetic fixture, not its test class into unittest discovery.
Run from research/diy-ver-009: python3 -m unittest -v
Expected 16 tests; not executed by author.

## Disposition

DO NOT MERGE AS PRODUCTION ACCEPTANCE INFRASTRUCTURE. Maintain pending-only
research prototype. VER-010 should prioritize source-backed fixture, policy and
checkpoint trust, precise status semantics and integration repairs. Independent
review remains necessary. Preserve all previous test evidence, including VER-008
operator-reported result in evidence/ver008-vps-001.json.
