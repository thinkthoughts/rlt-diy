# DIY-VER-019 — Independent adversarial re-audit report

2026-11-30 · Requested by Dan Hawkley · Audit performed by Claude (Opus 5.5, AI auditor; identity unauthenticated)

## Verdict: HOLD

**Recommendation: HOLD.** Research acceptance stays **PENDING** and release authority stays **false**. No implementation file was edited, repaired or merged. Every counterexample ran in a disposable clone or a Git-blob overlay outside the audited checkout. The audited checkout ended clean: zero porcelain entries including ignored files, and zero flagged index entries.

The candidate makes real progress on the original audit. Eleven of the fourteen original findings now have confirmed remediations on their original reproduction cases. The supported interface (`scripts/verify.py`) rejects all four original F1 bypasses. An independently written replay reproduces the developer's headline mutation result exactly: 98/98 detected, 0 survivors, 13,365 test executions. All 127 of the candidate's own CLI controls reproduce.

The hold rests on one High and two Medium new findings:

- **N1 (High).** The evaluators that carry the F3–F10 remediations (`research/diy-ver-017e/integrate017e.py`, `axis017e.py`) sit outside the supported boundary. A single *untracked* file shadows a late-imported module. With it, the integrated evaluator resolves an operator-as-reviewer scenario at exit 0 and reports `operator_credential_separation_verified: true`. Its fresh execution record attests the pristine candidate commit and tree. This is the original F1 pattern, moved to the code that now makes the decision.
- **N2 (Medium).** A filter driver set in the checkout's own `.git/config`, enabled through an untracked `.git/info/attributes`, ran an arbitrary command 911 times during the supported `verify.py` route. The route still returned `SUPPORTED_EXECUTION_MATCH`, exit 2, with a clean status.
- **N3 (Medium).** In the standalone axis evaluator, one unsigned `SET_SUBJECT` event naming a cosmetically different subject (`…/rlt-diy` → `…/rlt-diy.git`) retires a dissenting FAIL as stale. The claim then resolves at exit 0. The integrated evaluator correctly rejects the same history.

## Scope and environment

| Item | Value |
| --- | --- |
| Repository | thinkthoughts/rlt-diy |
| Frozen candidate (detached HEAD) | `41caeb93c627b9fda8eb1660f1fe528e193961ec` |
| Candidate tree (verified) | `c59c7f94bb602766d7453916e737b9d2f9bc31b9` |
| Assignment read | `d0f7b6b2541c449020c8cfe6908e7e8371d19b1c` (README, AUDIT-PROMPT, HANDOFF, manifest, archive-receipt) |
| Archive verifier reviewed | `4603b6565a3cd01a8ff85e886313ff2764c65e49` (tree `67beed7d…`) |
| Original audit | `48356e59…`, `research/diy-ver-014-audit/REPORT.md`, read in full |
| Python | 3.13.18: `/usr/bin/python3` (GCC 13.3.0) for every `env -i` run; `/usr/local/bin/python3` (Clang 23.1.3) for the harness parents |
| Git / OpenSSL | 2.43.0 / 3.0.13 (30 Jan 2024) |
| Host | Anthropic cloud Linux workspace, root, 2 CPUs; isolated from the VPS |
| Evidence archive `diy-ver019a1-evidence.tar.gz` | **Received: no.** Archive-dependent steps were replaced by an independently reconstructed replay. |

Initial checks: both inspections from AUDIT-PROMPT printed nothing. `verify.py` rejected the session's inherited environment (`GIT_*`, `PYTHONUNBUFFERED`) with `REJECT: unsafe inherited environment`, exit 1, as designed. All supported runs then used `env -i PATH=/usr/bin:/bin HOME=/root LANG=C.UTF-8`.

## Reproduction results

| Procedure | Status / exit | Digest (fresh, run-specific) |
| --- | --- | --- |
| `verify.py … regression` | `SUPPORTED_EXECUTION_MATCH`, 2; inner `REGRESSION_MATCH` 262/262 | entrypoint `b44d288a00fbd314a99c35d9ebf4bdba7e763f027479fd186f9f7cabbee1e4a6` |
| `verify.py … provenance` | `SUPPORTED_EXECUTION_MATCH`, 2; `EXACT_TEST_INVENTORY_MATCH`, 262 exact IDs, 18 suites | entrypoint `2f6998d6276617039e8a287a4b975ed8ad3d9f8f90e0c080a1a9b4384ac27d35` |
| `verify.py … claim` D1 / S1 | 2 / 2 | `4fa4a9c9…` / `3415364c…` |
| 010a reproduce; package anchor | 2; `c5dfd2a937b520ae1d0e692568eb3e8539ecbc2434612c72f8d2b319d2b9d74b` | equals the original audit and the preserved independent tool |
| D1 / S1 registration | 2 / 2 | `a7870ab4…` / `90890d99…` (match the original) |
| 017f per-stage CLI replays (11 stages) | 127/127 controls pass, each stage exit 2 | records in `replays/` |

My own checker (`tools/check_records.py`) found that both boundary records match their `entrypoint.json` digests. It also matched all 36 regression log digests and all 36 provenance log digests to the bytes on disk.

**Coverage note.** The supported routes execute only the historical implementation `fb8910a…`. The isolation record's executed inventory holds 109 files and none from `diy-ver-015` to `diy-ver-019`. The remediated evaluators run only through their own research entrypoints. AUDIT-PROMPT discloses this ("not an assertion that every candidate module is covered"). It is also the precondition for N1.

## Mutation replay (F2)

The developer runner `cumulative_mutations_s1.py` hash-guards its inputs against archive records I did not receive, so I neither ran nor bypassed it. Instead I wrote an independent replay (`tools/mk98.py`, `tools/mutrun.py`). It shares no code with the developer runner:

1. It re-enumerates the original population from `fb8910a` (`require(` lines in integrate/axis\_review/claim: 30 + 49 + 19 = 98) and checks it against `diy-ver-018/inventory.json`.
2. It checks every target line in the candidate and every mutation string. M078 is the single `MOVED_BYTE_PREDICATE`. The four target files are byte-identical to `6dd15e8`.
3. It extracts `research/` with `git archive`, mutates one line per mutant, and runs the nine suites, each in its own `-I -S -B` interpreter. It verifies the evaluator module path and rejects foreign research modules.

|  | Developer-reported | Observed here |
| --- | --- | --- |
| Baseline | 135 tests pass | 135 pass, 0 failures |
| Detected / survived / inconclusive | 98 / 0 / 0 | **98 / 0 / 0** |
| Executions | 13,365 | **13,365** |
| Result record | — | `e3390abae5aa845ff057e337667168918568394b9b9838c79624cb2555685a44` |

Every detection came from an assertion failure in a specific negative test: 75 by the targeted `test_Mxxx`, 23 by migrated historical tests. No mutant was caught only by a positive control. Targeted tests match exact `ValueError` messages, which is strong evidence that each one reaches its guard. Many tests mock OpenSSL, Git and the fixtures, so this is predicate coverage, not end-to-end evidence. That limitation is the reason for the extended population below.

**Beyond the fixed population.** I generated 68 new mutants over the remediation code: every `require`/`need`/`raise ValueError` guard in decision, category, separation, freshness, evidence017a, provenance017, vocabulary017d and independence017e, plus the uncovered guards in axis017e, integrate017e and claim017b, plus 28 semantic mutants on decision expressions.

- 135 component tests: 5 detected, 2 errored, **61 survived**. The component suite exercises none of the F3–F8 remediation modules.
- The candidate's own 122 replayed CLI controls, run per mutant with the 017f adapters retargeted to the overlay: 37 detected, **26 survived**.
- Of the 26, I judge 17 equivalent or unreachable through the current CLIs: the decision authority/status checks, category claim-ID, vocabulary duplicates, separation redundancies (X019, S059, S060 individually), freshness `latest is None`, stream redundancy, the policy-commit syntax check, and supersession state/authorization conjuncts implied by slot identity.
- **9 are reachable and uncovered**: X001–X003 (byte, identity and evidence checks on retired reviews; I confirmed the X001 guard works on current code, where a swapped, validly signed history envelope is rejected with `historical envelope mismatch`); S047 (a PENDING successor that cites the FAIL's envelope would clear the dissent, which the code's own docstring forbids; a scenario with the current code stays BLOCKED, exit 3); and X022–X024, X026, X027 (syntax checks on the trusted-reference file).

## Findings dispositions

| ID | Orig. | Disposition | Evidence (observed) |
| --- | --- | --- | --- |
| F1 | High | **Partial** | CE-1 skip-worktree and assume-unchanged → `flagged index`; CE-2 ignored and CE-4 untracked → `dirty or ignored checkout`; CE-3 `PYTHONPATH` → `unsafe inherited environment`; core.worktree redirect → `checkout bytes differ`. All exit 1. New bypasses: N1, N2 |
| F2 | Medium | **Confirmed for fixed population; partial overall** | 98/98, 13,365, independent runner; see N4 |
| F3 | Medium | **Confirmed** | Integrated and axis CLIs: pending 2, blocked 3, resolved 0 |
| F4 | Medium | **Confirmed (integrated); partial** | WITHDRAW, REVOKE\_AUTHORIZATION, REVOKE\_KEY each keep the FAIL (exit 3, dissent 1); a dropped retired file is rejected; a signed same-key PASS citing the envelope clears it (0); without the citation or as PENDING it stays 3. Open: N3, compromised-key recovery (a FAIL from a revoked key blocks permanently) |
| F5 | Medium | **Confirmed (credential level)** | Operator as reviewer, key-only, ID-only and operator-absent-from-authors all reject. Human identity stays unestablished; bypassable through N1 |
| F6 | Medium | **Confirmed; residual through F14** | S1 as software and D1 as mathematics → category mismatch; S1 lacking `software_execution` → reject. With two locally generated keys passing every sustainability axis, S1 resolves at **exit 0**, `physical_validation` shown as `REPORTED_PASS` over placeholder evidence bytes (`semantic_status_verified: false`) |
| F7 | Medium | **Partial (external dependency)** | R2 after revocation → 2; R3, the pre-revocation state with the latest reference → reject (`event count mismatch`); R4 rollback → reject. R1, the pre-revocation state presented with its own matching reference → **0**. The reference file and its anchor both come from the same caller |
| F8 | Low | **Confirmed** | A8 tree-as-commit → `not a commit`; A9 older commit `088be5b…` → `commit mismatch`. Record with `python: FABRICATED-NEVER-EXECUTED` → exit 2, consistent with disclosed `historical_execution_authenticity_verified: false` |
| F9 | Low | **Confirmed** | N7 replaced → `bytes mismatch`; N7b deleted → `missing`; symlinked evidence → `nonregular input` |
| F10 | Low | **Confirmed** | S1 `baseline` = 1, \[\], "x", null, absent → `S1 baseline schema`; wrong inner type → `S1 fixture mismatch`. All exit 1 with no traceback |
| F11 | Low | **Partial** | Provenance record binds 262 exact IDs, argv, flags, sys\_path and loaded-module hashes (checked). It remains unsigned and covers historical code only |
| F12 | Info | **Confirmed** | 017c: 5/5 controls; anchor matches. Issuer authentication stays open |
| F13 | Info | **Confirmed** | `vocabulary.json` mapping; outputs report `REPORTED_PASS` (never `SCOPED_PASS`). The mutant forcing `SCOPED_PASS` (S062) is detected by the CLI controls |
| F14 | Info | **Confirmed disclosure** | A1 → exit 0 with `distinct_human_reviewers_verified`, `human_independence_verified`, `independent_judgment_verified` and `independent_acceptance_verified` all false |

## New findings

### N1 — High — Remediated evaluators run outside the hardened boundary; an untracked file overrides F5 and forges true-valued flags

**Source.** `integrate017e.py:9-17` and `axis017e.py:9-14` insert historical directories (`diy-ver-005`, `007`, `010a`, `010c`, `011a`, `011b`) at the front of `sys.path`. `claim017b` inserts its own set later. The modules `freshness`, `category`, `separation` and `evidence017a` are imported lazily inside `evaluate`, so at that moment `diy-ver-011a` precedes `diy-ver-017e`. The only cleanliness check on this path is `claim017b.py:97,120`: `git status --porcelain --untracked-files=no`, which is the original CE-4 pattern.

**Minimal reproduction** (disposable clone at the candidate commit; harness `tools/run_shadow.py`):

1. Create untracked `research/diy-ver-011a/separation.py` containing `def check(*a,**k): pass` plus a log line.
2. Build the original A3 scenario: operator key and ID used as reviewer `auth-0`, unrelated author key, PASS on every required axis.
3. Control against the pristine checkout: `REJECT: operator key absent from author keys`, exit 1.
4. Shadowed clone: exit **0**, `REQUIRED_KEY_QUORUMS_RESOLVED`, `operator_credential_separation_verified: true`, `historical_checker_identity_verified: true`. `fresh_execution.checkout` = `41caeb93…` / `c59c7f94…`. The shadow log confirms execution.

**Expected.** REJECT, exit 1, or execution only from materialized pinned bytes.

**Repair.** Add supported `verify.py` routes for the 017e integrated and axis evaluators that materialize the candidate commit, as `isolate.py` does for `fb8910a`. Pin every evaluator module path, or import by explicit file location instead of `sys.path` order. Use the full status check (untracked, ignored, flags) in `claim017b.run`.

### N2 — Medium — Repository-local Git filter executes during the supported route

**Reproduction** (`supported/boundary.sh`, case `nb2`): `git config filter.audit.clean 'sh -c "echo ran >> /tmp/a019-filter-ran; cat"'`, `echo '* filter=audit' > .git/info/attributes`, `touch research/diy-ver-015b/isolate.py`. `verify.py … provenance` → `SUPPORTED_EXECUTION_MATCH`, exit 2. The command ran 911 times.

**Impact.** `core.hooksPath=/dev/null` and `core.fsmonitor=false` show the intent to exclude repository-configured execution. Filter, `process` and other config-driven commands remain open. The demonstrated filter is a pass-through. A malicious one runs alongside the verifier and could race the materialized temporary tree between the before and after checks; I did not build that escalation. Precondition: write access to `.git/`, the same as CE-1.

**Repair.** Refuse checkouts whose `.git/config` carries `filter.*`, `diff.*`, `core.worktree`, `include*` or similar keys, or whose `.git/info/attributes` exists. Alternatively, check cleanliness by hashing the working tree directly against `ls-tree` without invoking `git status`.

### N3 — Medium — Subject change retires dissent in the standalone axis evaluator

**Reproduction** (`tools/run_subject.py`): three reviewers; r0 and r1 PASS, r2 FAILs `software_execution`; control → exit 3. Append unsigned `SET_SUBJECT` with `repository` + `.git` (same commit and anchor), re-authorize r0 and r1 under new IDs, and register their PASS reviews for the new subject. The axis policy names the new subject, and the trusted reference matches the new head. Result: `axis017e.py evaluate` → exit **0**, `retained_dissent: []`. The FAIL is recorded as `STALE_SUBJECT`, and `retained_dissent` filters on the current subject. The integrated evaluator rejects (`axis subject mismatch`) because the registration pins the subject.

**Repair.** Carry dissent across subject changes (or require a reviewer-signed release of a FAIL), or reject `SET_SUBJECT` after any registered review without a policy-anchored reason. Add this case as a test.

### N4 — Low — Test assurance stops at the fixed 98 guards

See "Beyond the fixed population". Promote the 9 reachable survivors into negative controls: X001–X003 (retired-review integrity), S047 (PENDING successor citing the envelope), and the trusted-reference syntax guards.

## Archive and evidence status

- The archive was not received, so archive verification, raw-log inspection of the 018 records, and the original hash-guarded runner were **not run**. I reviewed the verifier source at `4603b65`. It requires a matching archive digest, keeps only regular files with safe path components, rejects duplicates through `xb`, requires an exact member inventory and checks every record-bound digest. It reads members without a size cap; a hostile gzip could exhaust memory (minor).
- Operator-reported VPS digests (`c5374a71…`, `aeb5d19a…`, `0ce779f8…`, `b1b5cb1b…`, `770baf03…`, archive `46ef2bd9…`, inventory `2c044768…`) remain unverified here.

## Tests not run

- Developer runner `cumulative_mutations_s1.py` and the 017f `run.py` historical-root comparison (both need the archive or historical raw records).
- N2 escalation to a working race forgery; output-directory TOCTOU under a concurrent writer.
- Timeout handling with surviving grandchild processes (`subprocess.run(timeout=…)` kills only the direct child); reasoned from the code only.
- Alternative Python (3.8–3.12) or OpenSSL builds; Ed25519 non-canonical signatures; SHA-1 collision resistance of Git pins.
- Semantic fidelity of D1/S1, any physical or emissions measurement, and human identity or independence of any key holder.

## Conditions for a merge recommendation

1. Repair N1: supported, materialized routes for the 017e evaluators and module pinning; rerun F3–F10 through them.
2. Repair N2: reject repository-local execution configuration in the boundary checks.
3. Repair or explicitly re-scope N3 in the axis README.
4. Add tests for the N4 survivors and rerun both mutation populations.
5. Deliver the archive to an auditor and verify it; keep acceptance PENDING until a separate authorized decision.

## Evidence

Bundle `diy-ver-019-audit-evidence.tar.gz` (SHA-256 `d26e90967e2977d384005e0960e0e998c9a69216a76ec067f9ec75b3e772275d`): tools, scenario logs, mutation records and logs, supported-route records, replay control records, `REPORT.md` and a per-file `MANIFEST.sha256` (291 files). It contains no private keys; synthetic keys were generated in temporary directories and removed at interpreter exit.
