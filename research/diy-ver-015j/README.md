# DIY-VER-015j — Consolidated remediation evidence

Audit: VER-014 independent report, commit 48356e59e2a8128ed048608265ecf4cf612d096f. F1 High: clean-checkout bypass and forged regression. F11 Low: narrow regression record binding. Both PARTIAL_REMEDIATION_REVIEW_PENDING.

| Audit obligation | Candidate remediation | Remaining |
|---|---|---|
| F1 pinned source execution | 015/015b isolated fresh object store; checks tracked bytes, index flags, ignored/untracked files; 015a 5/5 CLI controls | Direct historical entrypoints still available; trust host and launcher |
| F1 parent imports/environment | -I -S -B, controlled environment; 015h separate child and Git environments; 015i 19/19 registered controls | No universal child process isolation claim |
| F1 loaded repository modules | 015c before/after file-backed module snapshots in frozen/package roots | Transient/native/subprocess modules outside snapshot |
| F11 exact test identity | 015c 262/262 audit-registered IDs in 18 suites; supported provenance route | Claim/fixture executions do not separately bind exact IDs |
| F11 runtime/source binding | 015b source inventory, flags, environment; 015c module hashes; 015h boundary digest | Operator signature and authentication not implemented for these records |
| F1/F11 test effectiveness | 015d–f fixed 56-guard mutation population, 6→46→56 detected; 015g checked 168 classifications | Original separate 98-mutant population remains unresolved; no comprehensive correctness claim |

015h positive route results 6/6; 015i initial 18/19 and corrected 19/19, with original measurement preserved. Register lists 19 selected original JSON records and 11 commit/tree pins. It does not include all historical logs or all inner evidence records; the 015g comparator already checks its own historical mutation logs, as reported by operator. Raw records stay on VPS. This checker verifies exact registered record bytes, verdict, pending/no authority fields and checkout identity, plus Git pin/tree correspondence. It does not independently replay tests, validate all nested semantics, authenticate the operator, or close either audit finding. Missing original records reject rather than substituting fresh results. No release authority.

Stage A: python3 -B -m unittest discover -s research/diy-ver-015j -v (10 tests expected).
Stage B: python3 -I -S -B research/diy-ver-015j/consolidate.py . EXPECTED_COMMIT /tmp /tmp/diy-ver015j-remediation.json
Expected REMEDIATION_RECORDS_MATCH, 19 records, 11 stages, exit 2.
Next VER-016: F3–F7 decision/authorization. F2 original mutation population remains for VER-018. F8–F10, F12–F14 in VER-017. F1/F11 residuals must remain visible for independent review.
Release HOLD.
