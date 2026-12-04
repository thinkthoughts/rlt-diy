# DIY-VER-020d — Subject transitions and retained dissent: specification

Status: specification for the N3 remediation. It was written and committed before any evaluator change. Release HOLD, acceptance PENDING, release authority false.

## Problem (N3, DIY-VER-019 audit; reproduced at `7d152f7`)

In the 017e axis evaluator, a single unsigned `SET_SUBJECT` event has four effects:

- It retires every active review as `STALE_SUBJECT` and clears every authorization.
- `retained_dissent()` keeps only FAIL reviews whose subject equals the current subject.
- `evaluate()` loads the history files only for retired reviews of the current subject.
- Its exact file inventory rejects any extra history file, so the honest caller cannot present a prior-subject FAIL either.

As a result, a cosmetic repository change (`…/rlt-diy` → `…/rlt-diy.git`), followed by re-authorization and new PASS reviews, turns a `BLOCKED_REPORTED_FAILURE` (exit 3) into `REQUIRED_KEY_QUORUMS_RESOLVED` (exit 0). At `7d152f7` this is reachable in three ways:

- by calling the axis evaluator directly;
- through the VER-020c supported `axis` route;
- through the supported `integrated` route. Here the dissent is recorded on a cosmetic variant and the stream is then moved to the registered subject. The audit's forward direction is still rejected by the integrated evaluator's registration binding.

## Definitions

- **Subject**: the triple `(repository, commit, artifact_anchor_sha256)` as validated by `lifecycle.subject`. Two subjects are *identical* only if they are byte-equal in canonical JSON. Identity is never computed from a normalized form.
- **Stream**: one chained review history (`stream_id`) bound by an axis policy, a role policy and a trusted current reference.
- **Repository key** `N(r)`: used for classification only. It is computed in three steps:
  1. Lowercase the scheme and host.
  2. Remove every trailing `/` and then one trailing `.git`.
  3. Remove trailing `/` again.

  The path is otherwise unchanged; case is preserved.
- **Relation** of a subject `X` to the current subject `C`:

| Relation | Condition |
|---|---|
| `CURRENT_SUBJECT` | X identical to C |
| `COSMETIC_VARIANT` | `N(X.repository) = N(C.repository)`, same commit and same anchor, repository strings differ |
| `SUCCESSOR_OR_PREDECESSOR` | `N(X.repository) = N(C.repository)`, commit or anchor differs |
| `CORRESPONDENCE_NOT_ESTABLISHED` | `N` differs |

- **Dissent**: a registered, signature-verified review with decision FAIL.
- **Prior-subject dissent**: dissent whose recorded subject is not identical to the current subject.

## Rules

- **R1. A transition never resolves dissent.** A `SET_SUBJECT` event never resolves, clears or disposes of a FAIL. Every FAIL registered under any subject of the stream remains retained dissent unless R5 or R6 resolves it. This holds for every relation, including `CORRESPONDENCE_NOT_ESTABLISHED`, and across any number of transitions.
- **R2. Retirement of votes is unchanged.** `SET_SUBJECT` still retires active slots (`STALE_SUBJECT`) and clears authorizations, so a prior-subject PASS never counts toward a quorum for the new subject. The rule against replaying a subject is unchanged.
- **R3. Classification describes; it never decides.** Each transition and each retained prior-subject dissent is reported with its relation. The relation never changes whether dissent is retained. Within a stream, the evaluator cannot establish that a new subject is unrelated to the claim under review, so the conservative status (retained, unresolved) applies.
- **R4. Legitimately new subjects use a new stream.** A genuinely new research subject is evaluated in a stream with its own `stream_id`, role policy, axis policy and trusted reference. No dissent is imported from other streams. Which stream is authoritative for a claim is decided by the anchored policy and trusted reference (the F7 boundary), not by this evaluator. A cosmetic or successor change of an existing subject inside its stream is a transition under R1.
- **R5. Same-subject resolution (F4, unchanged).** A FAIL is cleared only by a signed PASS that meets all of the following:
  - it comes from the same authorization;
  - it has the same subject and axis;
  - it is registered as the FAIL's direct supersessor;
  - it cites `supersedes-sha256:<FAIL envelope>` in its limitations.

  `WITHDRAW_REVIEW`, `REVOKE_AUTHORIZATION` and `REVOKE_KEY` never clear a FAIL. A PENDING successor never clears one.
- **R6. Cross-subject resolution.** A prior-subject FAIL `F` is resolved only if every condition below holds:
  - (a) The axis policy has `schema_version: 2`, and its `dissent_resolutions` contains exactly one entry `{"dissent_envelope_sha256": F, "resolution_envelope_sha256": E, "disposition": "RESOLVED_BY_DISSENTING_CREDENTIAL", "rationale": <non-empty text>}`.
  - (b) `E` is the envelope of a CURRENT review of the current subject; the evaluator has verified its signature against the authorization policy.
  - (c) That review is a PASS on the same axis as `F`.
  - (d) It is signed by the dissenting credential: its `reviewer_id` and `key_sha256` equal those of `F`'s authorization as captured when `F` was registered.
  - (e) Its limitations contain `resolves-dissent-sha256:<F>`.
  - (f) The dissenting key has not been revoked in the stream (`REVOKE_KEY`).

  Policy authorization without the dissenter's signature resolves nothing, and neither does the dissenter's signature without policy authorization. A key rotation, meaning a new key for the same reviewer ID, does not carry the authority to resolve: dissent signed by a revoked key stays retained. This is the conservative choice; compromised-key recovery remains open (audit F4 note).
- **R7. Ineffective resolution entries.** A well-formed entry that fails any of R6 (b)–(f) is ineffective. The dissent stays retained, and the entry is reported in `dissent_resolutions_ineffective` with the first failed condition. An entry that names an envelope which is not a prior-subject FAIL of this stream is also ineffective (`unknown or stale dissent reference`). Malformed entries reject the evaluation (exit 1): wrong keys or types, a disposition outside the vocabulary, more than 100 entries, or a dissent envelope listed twice.
- **R8. Evidence of prior dissent is mandatory.** Every retired review of every subject in the stream must be present as `history--<review_id>.json` with its key. The evaluator verifies:
  - the signature;
  - the signed identity, against the subject recorded at registration;
  - the evidence bytes.

  A missing file rejects with `prior review evidence missing: <review_id>`. The evaluator never infers that an unpresented review was not a FAIL.
- **R9. Policy schema 1 compatibility.** Axis policies with `schema_version: 1` keep their exact field set. They contain no resolution entries, so prior-subject dissent can never be resolved under schema 1.
- **R10. Scope of a resolution.** A resolution is a signed statement by a credential plus a policy authorization. It is not evidence of semantic correctness, human identity, human independence or physical validity. Every such flag stays false, acceptance stays PENDING and release authority false. Exit 0 remains a scoped key-quorum resolution.
- **R11. The integrated evaluator uses the successor axis evaluator.** Its registration subject binding, operator separation and fresh execution are unchanged.

## Output additions (existing fields and the `retained_dissent` entry schema are unchanged)

- `subject_transitions`: `[{sequence, from_subject_sha256, to_subject_sha256, relation}]`
- `retained_dissent_detail`: for each retained FAIL, `{review_id, axis, envelope_sha256, subject_sha256, relation, origin}`, where `origin` is `CURRENT_SUBJECT` or `PRIOR_SUBJECT`.
- `dissent_resolutions_applied`: `[{dissent_envelope_sha256, resolution_envelope_sha256, review_id}]`
- `dissent_resolutions_ineffective`: `[{dissent_envelope_sha256, resolution_envelope_sha256, reason}]`
- `dissent_policy_version`: 1 for this specification.

## Versioning and boundary

The successor modules are `research/diy-ver-020d/axis020d.py` and `integrate020d.py`. The 017e modules and the frozen candidate `41caeb9` stay byte-identical. The supported `axis` and `integrated` routes run the successor through a versioned 020d launcher and inventory, pinned at a new evaluator commit and a new launcher commit. These pins are registered in `scripts/verify.py`, and the VER-020b preflight is unchanged.

## Required tests

The tests must cover:

- the original cosmetic counterexample;
- the successor, uncorrelated and repeated transitions;
- several unresolved dissent records;
- missing prior history;
- stale references;
- key rotation;
- unauthorized dispositions, meaning a wrong signer, a missing citation, a wrong axis, a non-current or PENDING resolution, and policy without signature or signature without policy;
- malformed entries;
- valid signed resolutions;
- a legitimate new stream;
- F4 retirement, revocation and linked-resolution behaviour;
- mutation controls on every new guard.
