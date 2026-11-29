# DIY-VER-014 — Independent adversarial audit

Act as an independent read-only reviewer of RLT-FRO DIY research infrastructure.
Repository: https://github.com/thinkthoughts/rlt-diy
Implementation commit: fb8910a334b1d4ef7da0202683def9a5f93e8ad3
Implementation tree: 29d6a6cd1dffd23ba92b1258924b7a1a92c2a261
Do not audit a moving branch in place of these pins. The separate diy-ver-014
branch contains audit-preparation documents and reported evidence, not a newer
implementation candidate. Do not merge, repair, or alter evidence during this
audit. Return findings first.

## Reproduction

Clone repository; fetch diy-d1-002 and diy-s1-002; detach at the exact
implementation commit and verify tree and clean checkout. Use fresh output
directories outside the repository. Run:
    python3 -B research/diy-ver-013/regression.py . /tmp/diy-audit-regression
Expected REGRESSION_MATCH, 262/262, 18 suites, exit 2. Independently verify
record and log digests and exact counts. Exit 2 alone is not success.
Reconstruct the fixed source package with VER-010a, independently obtain its
commitment digest, register and run D1 and S1 using VER-011b, and invoke both
VER-012a fixtures over these fresh records. Follow the pinned READMEs for
arguments. Verify source pins and explicit pending verdicts. Fresh runtime
records need not hash identically to earlier VPS records. Report exact
commands, interpreter/Git/OpenSSL versions, identities, outputs and digests.
If historical VPS raw files are unavailable, say so; do not claim their
integrity was independently checked.

## Adversarial scope

Read the pinned research/diy-ver-013/AUDIT-ASSIGNMENT.md in full.
In particular test regression runner trust boundaries, baseline comparisons,
dirty/untracked/ignored imports and test discovery, exact count versus exact
test identity, environment/timeout handling, output directory and file
substitution, and checkout invariants. Exercise actual integrated evaluator
paths with real signatures, malformed and substituted inputs, policy anchors,
role/key reuse, pending versus failed review decisions, quorum and ten-axis
applicability, review lifecycle and rollback, cross-claim/record/log binding.
Consider whether any apparent verification relies on self-issued anchors,
locally generated trust fixtures or an untrusted historical checker. Separate
cryptographic identity from human identity, fresh reproduction from historical
execution authenticity, and synthetic accounting from physical validation.
No claims of production safety, energy savings or actual payouts.

## Required report

1. Exact audited commit/tree, environment, and scope.
2. Reproduction results and artifact hashes, with reported versus directly
   observed evidence explicitly distinguished.
3. Findings by severity, each with source path/line, minimal reproducible
   counterexample, observed versus expected outcome, impact and repair/test
   recommendation.
4. Positive and negative controls, including checks not executed.
5. Explicit HOLD or recommend merge for research infrastructure only.
   Research acceptance and release authority remain PENDING/false.
Do not make source changes until findings have been reviewed.
