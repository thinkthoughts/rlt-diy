# RLT-MUT-001 — Bounded mutation-guided verification test development

Research consolidation DIY-VER-015g. Status: operator-reported reproduction; comparative record checking and independent review pending.

## Question
For a frozen verification implementation, can targeted negative tests increase detection of a fixed population of individually neutralized verification predicates?

## Method
Pin implementation f8b63c67fc369f7aa36b8d9d9dafbcdd916ac14e and tree 790279f802ff30a95ccf98d9f49e08d50bea9c51. Register 56 single-line need(...) calls at the start of source lines in three files. Replace the first predicate with True or original, short-circuiting the original predicate. Run unmutated baseline before mutation; mutate one site in disposable copies; restore it afterwards. Use owning suite and dependent provenance suite for 015b. Compare selected test results with unchanged classification rules. The three initially inconclusive tests were strengthened to assert expected rejection rather than silently treating unexpected exceptions as success; preserve original classification.

| Stage | Component tests | Detected | Survived | Inconclusive |
|---|---:|---:|---:|---:|
| 015d | 24 | 6 | 47 | 3 |
| 015e | 66 | 46 | 10 | 0 |
| 015f | 77 | 56 | 0 | 0 |

Reported detection rates 10.7%, 82.1%, 100% of this population. +50 detections, +53 tests. These are operator-reported results with reported local SHA-256 and clean checkout confirmation. The register binds the original record digests and commit/tree pins. This report is not an independent reproduction.

## Scope and limitations
Only registered single-line guard neutralization is measured. Inline guards, explicit if/raise, other implementation files, alternative mutations, multiple simultaneous faults, native code, and transient/subprocess module provenance are excluded. Mocked boundary tests exercise predicates, not actual external execution integrity. The original audit's separate 98-mutant population remains unresolved; no direct score comparison. No claim that all faults are detected or that production verification is sound. No release approval, physical validation or independent human review. The checker validates records and log digests, structured stdout summaries, mutation byte digests, pinned runner/overlay identities and classification arithmetic; it does not replay execution, prove logs authentic, or verify semantic correctness of test assertions. It expects the exact original records and all their logs, not newly generated records (runtime metadata may differ).

## Original-record comparison
From clean checkout, run python3 -B -m unittest discover -s research/diy-ver-015g -v (10 tests expected). Then invoke compare.py with -I -S -B, repository, expected checkout commit, original 015d/015e/015f output directories in that order, and new output JSON file. Expected COMPARATIVE_RECORDS_MATCH, exit 2. Retain all files. For independent reproduction, clone each pinned stage separately and run its mutate.py with that stage commit and a new output directory. Compare guard identities, baseline counts and per-mutation statuses, not necessarily raw record hashes. Record discrepancies; do not substitute a fresh record for the historical digest.

Release HOLD.
