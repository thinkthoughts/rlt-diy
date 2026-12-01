# DIY-VER-019 — Independent audit preparation
Frozen implementation candidate: `41caeb93c627b9fda8eb1660f1fe528e193961ec`, tree `c59c7f94bb602766d7453916e737b9d2f9bc31b9`. This package is a subsequent documentation commit, not the candidate itself. Audit the candidate in a detached fresh checkout. Original audit: `48356e59e2a8128ed048608265ecf4cf612d096f`, report at `research/diy-ver-014-audit/REPORT.md`.
 
## Finding correspondence (developer assessment, not independent closure)

| ID | Original severity | Remediation / evidence | Remaining audit obligation |
|---|---|---|---|
| F1 | High | 015b/015h/015i isolation, supported scripts/verify.py, pinned boundary bytes, ignored/index/env checks and negative CLI controls | Re-run CE1–4 and new bypasses on supported interface; historical direct scripts are not hardened; inspect parent and dependency trust boundary |
| F2 | Medium | 018a–f1 original 98 guard correspondence and mutation replay; reported 98/98 component detection, 135 tests per mutant | Independently inspect mutation bytes, test meaning, exact IDs and raw logs; add new mutants and real CLI controls; mocks do not prove end-to-end behavior |
| F3 | Medium | 016 distinct blocked/pending/resolved exit codes | Real CLI and downstream consumers |
| F4 | Medium | 016a retained dissent and signed supersession | Withdrawal/revoke/key rotation and archive tampering; compromised-key recovery not established |
| F5 | Medium | 016b operator credential separation | ID/key aliases and role-policy binding; human independence unproved |
| F6 | Medium | 016c claim-category binding | S1 category downgrade and required physical axes |
| F7 | Medium | 016d external current-reference binding | Reproduce stale reference replay; trusted reference distribution and persistent rollback protection remain external |
| F8 | Low | 017 historical commit type and pinned checker provenance | Tree-ID and older-commit substitutions; execution authenticity remains false |
| F9 | Low | 017a complete policy evidence byte inventory | Unreviewed/deferred evidence, missing and symlink objects |
| F10 | Low | 017b S1 baseline/candidate schema guards; 018f1 direct fixture controls | Malformed historical and fresh gate input, reject without traceback |
| F11 | Low | 015c exact test IDs and repository module snapshots; 015h/i supported execution | Partial: unsigned operator records, transient/native/subprocess code and runtime authenticity not established |
| F12 | Info | 017c externally expected package anchor | Independent recomputation and anchor origin; issuer authentication not established |
| F13 | Info | 017d separate review, applicability and evidence vocabulary | Mapping fidelity; reported PASS is not semantic proof |
| F14 | Info | 017e credential-only quorum assessment | Two keys held by one party remain possible; no human independence or acceptance claim |

## Reproduction
See AUDIT-PROMPT.md. Historical VPS digests in manifest.json are operator-reported, not independently authenticated. Raw logs reside outside Git on the VPS. Request a read-only copy or reproduce independently. New run-specific digests can differ due to paths, timing and keys. Do not rewrite the original audit or its evidence.
 
## Status
HOLD / PENDING / release_authority false. No merge recommendation from development team. F1 and F11 retain partial scope; F7 depends on external current reference. No physical validity, semantic validity, authenticated human independence or historical execution authenticity established.

## 019a — Portable raw evidence
Run `python3 -I -S -B research/diy-ver-019/evidence_archive.py pack /tmp /tmp/diy-ver019a-evidence.tar.gz` on the VPS, then `python3 -I -S -B research/diy-ver-019/evidence_archive.py verify /tmp/diy-ver019a-evidence.tar.gz <reported archive SHA-256>`. Both expect exit 2. Archive includes the five manifest-pinned record directories and their raw logs, checks referenced log digests and all packaged file bytes, rejects symlinks and unexpected key files, and uses safe member-by-member extraction. Intermediate targeted experiments other than S1 and earlier VER-015–017 raw records are outside this bounded package; their Git summaries remain available. Review contents before sharing; logs may contain local paths. Archive integrity is not execution authenticity. No candidate changes.

## 019a1 — Record-bound archive scope
Initial VPS pack rejected a CLI fixture PEM file. Instead of guessing whether every fixture PEM is a public key (negative controls may deliberately contain invalid keys), package only the exact files referenced by the five pinned records: records, component stdout/stderr, CLI adapter source/stdout/stderr, nested controls records and their case logs. All are byte-exact and digest-checked. Unreferenced fixture inputs (including public or private key files), unrelated files and redundant baseline summaries remain on the VPS and are not packaged. Archive schema 2 declares RECORD_BOUND_FILES_ONLY. Verification rejects extra members and checks the entire selected inventory. Recognizable private-key PEM markers in selected bytes cause rejection; this is not a general secret scanner. No modification to original evidence or frozen implementation. Use a fresh archive path for retry. Review the package before external sharing.

## 019b — Handoff prepared
See HANDOFF.md and archive-receipt.json for the operator-reported verified archive (31,497 record-bound files, 8.7M reported disk usage), pinned verification commands and transfer instructions. The archive is not stored in Git. Transfer and independent audit remain pending; no candidate implementation changes.
