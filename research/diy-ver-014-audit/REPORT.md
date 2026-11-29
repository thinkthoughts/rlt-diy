# DIY-VER-014 — Independent adversarial audit report

2026-11-28 · Requested by Dan Hawkley · Audit performed by Claude (AI auditor; unauthenticated identity)

Canonical living copy: https://claude.ai/artifact/YBGjYQw7vQaFVHdKnDrhkQ (doc revision 9). This file preserves that text in the repository.

## Verdict: HOLD

**Recommendation: HOLD the research infrastructure.** Every reported procedure reproduced exactly: 262/262 tests in 18 suites, the package anchor `c5dfd2a9…` (recomputed with my own code), and both D1 and S1 integrated fixtures at `PENDING_REQUIRED_QUORUMS`. The integrated evaluator also rejected all 15 re-anchored negative controls I sent through its real CLI.

The hold rests on one High finding. The regression runner's guarantee of a clean checkout before and after can be defeated three ways: a git-ignored file, a `skip-worktree` flag, or a `PYTHONPATH` variable. Each produced a `REGRESSION_MATCH` 262/262 record that attests the pristine commit and runner digest. In two of the three, zero tests ran. That record is the release gate's main evidence, so the gate needs repair first.

The mutation sweep sharpens this. 75 of 98 `require` guards in the integrated layers can be switched off with all 262 tests still passing. The guards themselves work, but the passing count says nothing about them.

The Medium findings cover how results are decided rather than whether bytes match. A reported FAIL exits 2, the same code as pending. The policy issuer can retire a dissenting FAIL with an unsigned lifecycle event. The operator key can also serve as a reviewer key. A claim's category, which sets which axes are required, is chosen by the policy author. An earlier trusted anchor stays valid after a key revocation.

Research acceptance stays **PENDING** and release authority stays **false**. I modified no implementation files, repaired nothing and merged nothing; all counterexamples ran in separate copies outside the audited checkout.

## Scope and environment

The audit covers the frozen implementation and treats the `diy-ver-014` branch only as a source of audit instructions and reported evidence.

| Item | Value |
| --- | --- |
| Repository | [thinkthoughts/rlt-diy](https://github.com/thinkthoughts/rlt-diy) |
| Audited commit (detached HEAD) | `fb8910a334b1d4ef7da0202683def9a5f93e8ad3` |
| Audited tree (verified `HEAD^{tree}`) | `29d6a6cd1dffd23ba92b1258924b7a1a92c2a261` |
| Audit-prep commit read | `89ed606d45d110e9c12ade43104fe406c93f6a19` (AUDIT-PROMPT.md, manifest.json, ver013-vps-002.json) |
| Regression baseline | `ae6a31bf…` → tree `7739e381…` (verified by runner) |
| Source pins | VER `14541fdc…` (tree `122b9241…`), D1 `8c1eff6d…` (tree `63efd374…`, on `origin/diy-d1-002`), S1 `5099cf7c…` (tree `2cb51edb…`, on `origin/diy-s1-002`) |
| Python | 3.13.18 (main, Oct 26 2026) [Clang 23.1.3], `/usr/local/bin/python3` |
| Git | 2.43.0 |
| OpenSSL | 3.0.13 (30 Jan 2024) |
| Host | Anthropic cloud Linux workspace, run as root; isolated from the VPS |
| Operator identity | Claude (AI auditor) for Dan Hawkley; this identity is unauthenticated, like the VPS operator |

Method: a full read of every module on the execution path (VER-003, 004, 005, 007, 010a, 010c, 011a, 011b, 012, 012a, 013), the prescribed reproductions, then counterexamples. All counterexamples ran in copies under a separate scratch directory, with my scripts kept outside the repository and run under `python3 -I`. The audited checkout stayed clean throughout: zero porcelain entries including ignored files, and zero `skip-worktree` or `assume-unchanged` flags at the end.

## Reproduction results

Every prescribed procedure reproduced with the expected status and exit code. Results that are deterministic matched the VPS-reported digests exactly.

```bash
git clone https://github.com/thinkthoughts/rlt-diy.git && cd rlt-diy
git fetch origin diy-d1-002 diy-s1-002 diy-ver-014
git checkout --detach fb8910a334b1d4ef7da0202683def9a5f93e8ad3
python3 -B research/diy-ver-013/regression.py . /tmp/diy-audit-regression          # exit 2
python3 -B research/diy-ver-010a/reproduce.py reproduce . /tmp/audit-010a          # exit 2
python3 -I audit/tools/indep_anchor.py <repo>                                       # independent anchor
A=c5dfd2a937b520ae1d0e692568eb3e8539ecbc2434612c72f8d2b319d2b9d74b
python3 -B research/diy-ver-011b/claim.py register . DIY-D1-002 "$A" /tmp/audit-d1-registration.json   # exit 2
python3 -B research/diy-ver-011b/claim.py run . /tmp/audit-010a/package /tmp/audit-010a/commitment.json "$A" DIY-D1-002 /tmp/audit-d1-registration.json "$R" /tmp/audit-d1-claim-run   # exit 2
python3 -B research/diy-ver-012a/fixture.py . /tmp/audit-010a/package /tmp/audit-010a/commitment.json DIY-D1-002 /tmp/audit-d1-registration.json /tmp/audit-d1-claim-run /tmp/audit-d1-ver012a   # exit 2
# S1: same commands with DIY-S1-002 and s1 paths
```

(In this branch the tools live at `research/diy-ver-014-audit/tools/`; `reproduce.sh` runs this whole sequence.)

| Artifact | Fresh audit digest (SHA-256) | VPS-reported | Relation |
| --- | --- | --- | --- |
| Regression status | `REGRESSION_MATCH`, 262/262, 18 suites, exit 2, 10.2 s | same | Matches |
| regression.json | `6a8dbfd7cc34036d41976ef9830435f80859fe4488046a35d4ed942f629a5148` | `855cb95b…` | Differs as expected (interpreter string, argv path) |
| Runner regression.py | `e4d3b065a9abf97919bd8aa985c48312bd9bc95b4a86fe5a78d56a6fc3885623` | not reported | Direct |
| Package anchor (commitment.json) | `c5dfd2a937b520ae1d0e692568eb3e8539ecbc2434612c72f8d2b319d2b9d74b` | `c5dfd2a9…` | **Exact match; also recomputed with independent code** |
| D1 registration | `a7870ab48d7e5864c101e0e765a23dd2e15cd16b184e9aa2f40ab685ce30a348` | `a7870ab4…` | Exact match |
| S1 registration | `90890d99475f57880582b1b7a89a01edbf16ed89fef8a5a52dce5d531f8f4973` | `90890d99…` | Exact match |
| D1 tests.stdout / gate.stdout | `d23c842d…` / `f45daabe…` | same | Exact match |
| S1 tests.stdout / gate.stdout | `a70148c2…` / `7da415b6…` | same | Exact match |
| D1 claim execution.json | `d650be00c153a01e61dd64ef6763566efce00c2345970e33f85d3198cd96fc4d` | `6388ee5e…` | Differs as expected (interpreter, timing in stderr) |
| S1 claim execution.json | `f9b5a7ba592a2d8267a38847441416f2799cceb93f0a4ce458bf6a1a9a1d92a5` | `81a25545…` | Differs as expected |
| D1 VER-012a result.json | `6c11aba2f1907b6881e2583d89fbd881d4dc2f75d3e2d7f429e5fdb662564790` | `f765c6d3…` | Differs as expected (fresh random keys) |
| S1 VER-012a result.json | `d0a8ca06dab49aa6bc7dde8e49543ca59d6d5bfef1c12bc40c23b6a7c5975c65` | `e8f1a5d2…` | Differs as expected |

Directly observed in this audit:

- Per-suite pass counts in the raw stderr logs (`Ran N tests … OK`) equal the expected inventory for all 18 suites. All 36 stdout/stderr digests inside regression.json match the files on disk.
- My recomputation of the anchor reads the 18 profile blobs with `git cat-file`, rebuilds the manifest and envelope, and imports no repository module. It yields `c5dfd2a9…`. This anchor is therefore a deterministic function of the pinned Git objects.
- D1 and S1 integrated fixtures: `INTEGRATED_RESEARCH_REPRODUCTION_MATCH`, reviews `PENDING_REQUIRED_QUORUMS`, `acceptance` PENDING, `release_authority` false, all `*_verified` honesty flags false except `operator_key_signature_verified`. No private key remained in any output directory.
- D1's fresh execution digest equalled its historical one in this run. S1's differed because of timing in test stderr, so fresh records are run-specific, as the prompt anticipates.

Reported only, not independently checked: the VPS raw regression.json, raw logs and result files appear nowhere in the repository. The evidence JSONs are operator summaries. I therefore make no claim about the integrity or authenticity of the VPS records, `855cb95b…`, `f765c6d3…` and `e8f1a5d2…` included.

## Findings summary

There are 14 findings: 1 High, 6 Medium, 4 Low and 3 Informational. All are confirmed by direct execution except F12 and F13, which come from reading the code and spec.

| ID | Severity | Finding | Location |
| --- | --- | --- | --- |
| F1 | **High** | Clean-checkout guarantee bypassed: ignored file, skip-worktree or PYTHONPATH yields a forged `REGRESSION_MATCH` attesting the pristine commit | `diy-ver-013/regression.py:7-12,27-28,36`; `diy-ver-011b/claim.py:7-9,95,118`; `diy-ver-010a/reproduce.py:55` |
| F2 | Medium | 75 of 98 integrated-layer guards survive mutation against all 262 tests; the runner has zero tests | `diy-ver-012/integrate.py`, `diy-ver-011a/axis_review.py`, `diy-ver-011b/claim.py` |
| F3 | Medium | A reported FAIL (`BLOCKED_REPORTED_FAILURE`) exits 2, the documented code for valid pending | `integrate.py:121,137`; `axis_review.py:200,215` |
| F4 | Medium | Unsigned WITHDRAW/REVOKE events let the issuer retire a dissenting FAIL; the result keeps no trace of it | `axis_review.py:62-80,194-199` |
| F5 | Medium | Operator key and operator ID are accepted as a reviewer identity (self-review) | `integrate.py:103-119`; `axis_review.py:157-166` |
| F6 | Medium | Applicability category is chosen by the policy author and is unbound to the claim; S1 energy/emissions claim resolves as "software" with physical validation deferred | `claim.py:16-23`; `profile_check.py:45-54`; `fixture.py:61-66` |
| F7 | Medium | Replay: an earlier trusted anchor still resolves quorums after a REVOKE_KEY | `axis_review.py:96-101,139-149` |
| F8 | Low | Historical record `checkout.commit` accepts a tree ID or any commit holding an identical `claim.py`; a fabricated record passes | `integrate.py:67-69,100-102` |
| F9 | Low | Evidence for axes with no current review is never byte-checked; missing files pass | `axis_review.py:167-172,189` |
| F10 | Low | Non-dict `baseline` in S1 gate output raises an uncaught AttributeError (traceback, exit 1) | `claim.py:86`, catch lists at `claim.py:158`, `integrate.py:138` |
| F11 | Low | Regression record binds counts and log digests, while test identities, invocation, environment and the files beside the runner stay outside it | `regression.py:31-33,67-72` |
| F12 | Info | VER-010a self-issues and self-verifies the commitment anchor (circular check) | `reproduce.py:61-62` |
| F13 | Info | Spec status vocabulary (REPORTED_PASS, SCOPED_PASS, UNSUPPORTED, NOT_APPLICABLE) differs from the implemented one | `methodology/DIY-VER-001.md:22` vs `axis_review.py:110`, `profile_check.py:48` |
| F14 | Info | One party with two locally generated keys reaches `REQUIRED_KEY_QUORUMS_RESOLVED` | design, documented in 011a README |

## Finding details

### F1 — High — Clean-checkout guarantee bypassed; forged regression record

**Claim under test.** VER-013 README promises a "clean checkout before and after." AUDIT-ASSIGNMENT asks that "dirty/untracked/ignored files and import shadowing cannot silently alter execution."

**Source.** `regression.py:27-28` checks `git status --porcelain --untracked-files=all`, which omits ignored files and skips paths flagged `skip-worktree` or `assume-unchanged`. The parent runner runs as `python3 -B` without `-I`, so its script directory (`research/diy-ver-013/`, excluded from the baseline diff at `:31-33`) and `PYTHONPATH` lead `sys.path` before `import tempfile` at `:8`. Only the child processes get `-I` and a scrubbed environment (`:36-38`). `claim.py:95,118` and `reproduce.py:55` use `--untracked-files=no` with the same parent-interpreter exposure.

**Minimal reproductions** (each on a copy of the audited checkout unless stated; scripts in `ce/`):

1. **CE-1, skip-worktree.** Add a sentinel write to `diy-ver-005/review.py:digest()`, then `git update-index --skip-worktree research/diy-ver-005/review.py`. Status is empty. Result: `REGRESSION_MATCH` 262/262, exit 2. The modified file executed 3,431 times. The record attests commit `fb8910a3…` and tree `29d6a6cd…`.
2. **CE-2, ignored file.** Add `research/diy-ver-013/tempfile.py` to `.git/info/exclude`. The file loads the real stdlib `tempfile`, then replaces `subprocess.run` with a stub that prints the expected `REGRESSION_RESULT` line. Result: `REGRESSION_MATCH` 262/262, exit 2, **zero tests executed**. `runner_sha256` is the genuine `e4d3b065…`. Record digest: `c164e431…`.
3. **CE-3, environment only, against the untouched audited checkout.** `PYTHONPATH=/tmp/ce3-shadow python3 -B research/diy-ver-013/regression.py . /tmp/ce3-regression`. Result: the byte-identical forged record `c164e431…`, exit 2. The checkout stayed clean, including ignored files.
4. **CE-4, untracked file in the fresh-execution path.** An untracked `research/diy-ver-011b/tempfile.py` runs inside `claim.py run`, which still returns `PINNED_CLAIM_EXECUTION_MATCH`, exit 2. Status shows `?? research/diy-ver-011b/tempfile.py`; the check at `--untracked-files=no` passes it.

**Observed vs expected.** Observed: a passing record attests the pristine commit while foreign code ran or no tests ran. Expected: REJECT, exit 1.

**Impact.** The regression record and the fresh claim execution, which are the release gate's evidence of software execution, can be produced by an unauthenticated operator without running the pinned tests. Raw stderr logs reveal a crude forgery like the one here, but a careful forgery can replay genuine logs.

**Repair.**

- Execute only from bytes extracted from the pinned commit, e.g. `git archive fb8910a… | tar -x -C $TMP` or `git worktree add --detach`, with an empty `.git/info/exclude` and core.fsmonitor off. Verify the extracted tree hash before running.
- Run every parent with `python3 -I -P` (or `-I` plus a `sys.path` guard), and record `sys.flags`, `sys.path` and the scrubbed environment in the record.
- Reject any `git ls-files -v` entry in lowercase or `S`, and require `git status --porcelain --ignored` to be empty.
- Hash every module loaded from the repository (`sys.modules[*].__file__`) into the record, rather than `regression.py` alone.

**Regression test.** Add runner tests that seed each of CE-1 through CE-4 into a throwaway clone and assert REJECT with exit 1.

### F2 — Medium — Test inventory leaves the integrated negative paths unguarded

**Method.** For each `require(` line, I replaced it with `require(True or …` and reran the owning suite, then every dependent suite (011a, 011b, 012, 012a as applicable). Tooling: `tools/mutate.py` and `tools/mutate2.py`.

**Observed.** 75 of 98 guards survive every dependent suite:

- `integrate.py`: 22/30 survive. These are lines 28, 31, 40, 48, 68, 70, 72, 75, 77, 81, 87, 91, 92, 94, 96, 101, 104, 109, 111, 112, 117 and 120, covering among others the integration policy anchor, the execution anchor, log digests, the runner identity, the operator envelope anchor, the axis-policy anchor and the evidence binding.
- `axis_review.py`: 43/49 survive. These include the chain at 34, subject replay at 38, revoked-key reauthorization at 47, envelope replay at 57, key mismatch at 135 and envelope mismatch at 183.
- `claim.py`: 10/19 survive, including the output-path and dirty-checkout guards and the review/evidence binding at 133 and 136.

The VER-012 README already states that its tests leave the integrated evaluator unexercised. The VER-013 README states that the runner has no unit tests.

**Expected.** Each security-relevant guard has at least one negative test that fails when the guard is removed.

**Impact.** The headline "262/262" gives evidence for 23 of the 98 guards. The guards themselves work: my 15 re-anchored negative controls (next section) each hit the intended guard, so the gap lies in assurance against future regressions, not in current behaviour.

**Repair and test.** Promote negative controls N1–N15 from this audit into suite 012 or a new suite, then repeat the mutation sweep with zero survivors as the target. Add the F1 runner tests. Grow the fixed inventory, and record test identities alongside the count.

### F3 — Medium — A reported FAIL exits with the "valid pending" code

**Source.** `integrate.py:121` maps a FAIL review to status `BLOCKED_REPORTED_FAILURE`, yet `:137` returns 2 for every successful evaluation. `axis_review.py:215` does the same. The READMEs define exit 2 as "valid pending" and exit 1 as rejection.

**Reproduction.** Scenario A2: one current software_execution review with decision FAIL, signed by an authorized synthetic key. Observed: exit 2, status `BLOCKED_REPORTED_FAILURE`. Expected: a distinct exit code, e.g. 3, or exit 1.

**Impact.** Any caller or CI job gating on exit codes treats a blocked claim exactly like a pending one. Fail-closed behaviour then depends on every consumer parsing JSON.

**Repair and test.** Assign a dedicated exit code for BLOCKED, document it, and add CLI tests asserting the three distinct codes for pending, blocked and resolved.

### F4 — Medium — Issuer can retire a dissenting FAIL without the reviewer's signature

**Source.** The lifecycle events `WITHDRAW_REVIEW`, `REVOKE_AUTHORIZATION` and `REVOKE_KEY` (`axis_review.py:62-80`) are plain JSON, authenticated only by whoever anchors the checkpoint. The result rows (`:194-199`) count current votes only, so a retired FAIL leaves no trace.

**Reproduction.** Three reviewers; reviewers 0 and 1 PASS every required software axis; reviewer 2 FAILs software_execution.

- A4c (control): `BLOCKED_REPORTED_FAILURE`.
- A4: append `WITHDRAW_REVIEW` for reviewer 2's review and drop its files. Result: `REQUIRED_KEY_QUORUMS_RESOLVED`, fail count 0.
- A5: `REVOKE_AUTHORIZATION` for auth-2 gives the same outcome.

**Expected.** DIY-VER-001 requires that approval "bind… explicit decision." The expected behaviour is that a withdrawal carries the reviewer's own signature, or that the evaluator reports retired FAILs and treats them as blocking until a signed supersession arrives.

**Impact.** Whoever controls the history can turn a blocked claim into a resolved one with a single unsigned event.

**Repair and test.** Give WITHDRAW a reviewer-signed envelope under its own domain. Report counts of withdrawn and revoked FAILs in `axes`, with a policy option that keeps them blocking. Add A4 and A5 as tests.

### F5 — Medium — Operator key and ID accepted as reviewer (self-review)

**Source.** `integrate.py:103-119` verifies the operator envelope against `operator_key_sha256`, then hands the reviews to `axis_review.evaluate`. That function excludes only the self-declared `author_keys` (`axis_review.py:157-166`). Nothing compares the operator key or `operator_id` with the reviewer set.

**Reproduction.** Scenario A3: reviewer `auth-0` uses the operator's own Ed25519 key with `reviewer_id` `adv-operator`, the same string as `operator_id`. `author_keys` lists an unrelated key. With PASS on every required axis the result is `REQUIRED_KEY_QUORUMS_RESOLVED`, exit 2.

**Expected.** DIY-VER-001:22 says "Evidence records distinguish author, operator, reviewer." DIY-VER-001:26 says "No self-approval." The expected result is REJECT when the operator key or ID appears among reviewers or is absent from `author_keys`. The VER-012a fixture follows this convention by putting the operator key in `author_keys`, but the evaluator leaves it unenforced.

**Repair and test.** In `integrate.evaluate`, require `operator_key_sha256 ∈ author_keys`, and require it to differ from every reviewer `key_sha256`, with `operator_id` likewise outside the reviewer IDs. Add A3 as a negative test.

### F6 — Medium — Claim category, and so the required axes, is chosen by the policy author

**Source.** `claim.CLAIMS` (`claim.py:16-23`) fixes the claim's sources and tests and leaves its category open. `profile_check.applicability` (`:45-54`) enforces only the minimum for whichever `category` the policy states. The fixture sets `"software"` for both D1 and S1 (`fixture.py:61-66`).

**Reproduction.** S1's gate asserts `energy_per_work` and `emissions_per_work` are `STRICTLY_LOWER`.

- A6, category `software`, all required software axes PASS: `REQUIRED_KEY_QUORUMS_RESOLVED`, with `external_observation` and `physical_validation` DEFERRED.
- A6c, same reviews, category `sustainability`: `PENDING_REQUIRED_QUORUMS`.

**Expected.** DIY-VER-001 states "Synthetic fixtures cannot establish external observation or physical validation" and asks a release verifier to reject "unapproved deferrals." The expected design fixes each claim's minimum category in the independently pinned claim profile.

**Impact.** An energy or emissions accounting claim reaches "required quorums resolved" with physical validation deferred by the same party that writes the policy. The S1 gate itself reports `physical_validation: false`, which keeps the synthetic boundary visible in its own output.

**Repair and test.** Add `category` (S1: `sustainability`, D1: probably `software` plus a documented rationale) to `CLAIMS`, and require `applicability.category` to match. Add A6 as a negative test.

### F7 — Medium — Replay of an earlier trusted anchor survives key revocation

**Reproduction.** Scenario R:

- R1, anchor P1: `REQUIRED_KEY_QUORUMS_RESOLVED`.
- R2: the issuer appends `REVOKE_KEY` for reviewer 0 and publishes anchor P2: `PENDING_REQUIRED_QUORUMS`.
- R3: restore the t0 files and present P1 again: `REQUIRED_KEY_QUORUMS_RESOLVED`, exit 2.
- R4, rollback with old = t1 and new = t0: correctly REJECTED.

**Expected.** Revocation stays effective for any later evaluation. The output already says `checkpoint_freshness_verified: false` and the 011a README states "no… persistent monotonic state," so this is a disclosed limit rather than a silent one.

**Impact.** Any holder of an earlier trusted anchor can keep presenting a pre-revocation state, including one approved by a compromised key.

**Repair and test.** Keep a monotonic local checkpoint store keyed by `stream_id`, or require a signed "latest checkpoint" statement with an expiry. Reject any `new_checkpoint` older than the stored head. Add R3 as a test.

### F8 — Low — Historical execution provenance is loosely bound

**Source.** `integrate.py:67-69` accepts any 40-hex `checkout.commit`. `:100-102` uses it as a tree-ish for `ls-tree`/`show` and compares `rev-parse <commit>^{tree}`.

**Reproduction.**

- A8: an execution record with `python: "FABRICATED-NEVER-EXECUTED"` and `checkout.commit` = `checkout.tree` = the tree ID `29d6a6cd…` (a tree object rather than a commit) gives `INTEGRATED_RESEARCH_REPRODUCTION_MATCH`, exit 2.
- A9: a record attributed to the older commit `f20a96e9…` also passes.

**Expected.** `git cat-file -t` equals `commit`. The commit is the audited implementation, or comes from an allowlist in the integration policy. The output flag `historical_execution_authenticity_verified: false` already discloses that authenticity stays unproven; the type confusion is extra.

**Repair and test.** Check the object type, add `checker_commit` to the integration policy, and add A8 and A9 as tests.

### F9 — Low — Evidence on unreviewed axes stays unverified

**Source.** `axis_review.py:167-172` requires evidence references for all ten axes, but `:189` checks bytes only for axes holding a current review.

**Reproduction.** N7 (placeholder bytes for `source_fidelity` replaced) and N7b (`physical_validation` evidence file deleted) both give exit 2, `PENDING_REQUIRED_QUORUMS`.

**Expected.** The policy's full evidence inventory is present and byte-exact, matching DIY-VER-001's "reject absent or mismatched evidence."

**Repair and test.** Verify every policy evidence reference regardless of review state, and add N7 and N7b as tests.

### F10 — Low — Uncaught exception path in the S1 gate check

**Source.** `claim.py:86` calls `x.get("baseline",{}).get(...)`. A non-dict `baseline` raises AttributeError, which is absent from the catch lists at `claim.py:158` and `integrate.py:138`.

**Reproduction.** Calling `claim.validate_gate(<S1 gate JSON with "baseline":1>, "DIY-S1-002", 2)` raises AttributeError. Through the CLI with a supplied historical `gate.stdout`, the process ends with a traceback and exit 1. The outcome still fails closed, but outside the documented `REJECT:` path.

**Repair and test.** Type-check with `review.obj` before access, and add a malformed-gate test.

### F11 — Low — Regression record binding is narrow

**Source.** `regression.py:67-72` records per-suite counts, return codes and log digests, the checkout, the Python version, Git and a hash of `regression.py` alone. It omits test identities, interpreter flags, the parent environment and other files in `research/diy-ver-013/`, a directory that `:31-33` excludes from baseline comparison. The record is also unsigned (`operator_authenticated: false`).

**Evidence.** CE-2 and CE-3 produced the byte-identical record `c164e431…` from two different attack routes, so the record holds too little to tell them apart.

**Repair.** Record the sorted test IDs per suite (parsed from verbose output or collected with the loader), `sys.flags`, the scrubbed environment, and the hashes of all loaded repository modules. Sign the record with an operator key bound in policy.

### F12 — Info — VER-010a anchor check is circular

`reproduce.py:61-62` issues the commitment from the package it just built and verifies it against itself, so `OFFLINE_INTEGRITY_MATCH` there adds no independent anchor. The real binding comes from `pack.verify` against Git objects. My independent recomputation confirms the anchor value. Recommendation: pass a published anchor in as input, as VER-011b already does.

### F13 — Info — Spec and implementation vocabularies differ

DIY-VER-001:22 defines statuses PENDING, REPORTED_PASS, SCOPED_PASS, FAIL, UNSUPPORTED and NOT_APPLICABLE. The implementation uses PASS, FAIL and PENDING for decisions, and REQUIRED, DEFERRED and INAPPLICABLE for applicability. Recommendation: publish a mapping table, or align the spec.

### F14 — Info — Key quorum is a cryptographic, not a human, threshold

Scenario A1: two keys generated locally by one party, both PASS on every required axis, give `REQUIRED_KEY_QUORUMS_RESOLVED`. The VER-011a README discloses this, and the output carries `human_independence_verified: false`. It is recorded here because the VER-012a fixture's PENDING-only reviews rest on convention. The code places no restriction on a positive fixture.

## Controls and checks not executed

All 15 inner-guard negative controls REJECTED through the real `integrate.py evaluate` CLI, each at the intended guard. Every input used real Ed25519 signatures, and the policy and checkpoint anchors were recomputed after each tamper, so the outer anchor check alone could not have caught any of them. The harness is `tools/adv_build.py` and `tools/scenarios.py`; it imports the audited modules read-only.

| ID | Control | Exit | Guard that fired |
| --- | --- | --- | --- |
| P0 | D1, fixture-equivalent (2 PENDING) | 2 | — `PENDING_REQUIRED_QUORUMS` (positive) |
| P1 | S1 baseline | 2 | — `PENDING_REQUIRED_QUORUMS` (positive) |
| N1 | Broken `previous_sha256` chain | 1 | chain mismatch |
| N2 | Same envelope re-registered under supersession | 1 | envelope replay |
| N3 | Re-authorize a revoked key | 1 | key or policy |
| N4 | Other reviewer's public key file | 1 | key mismatch |
| N5 | Different validly signed envelope (PASS→FAIL swap) | 1 | envelope mismatch |
| N6 | Byte flip: tests.stdout, tests.stderr, gate.stdout | 1 | log digest mismatch |
| N6 | Byte flip: operator.json / operator.pem | 1 | operator envelope anchor / OpenSSL key parse |
| N6 | Byte flip: roles.json, applicability.json | 1 | JSON parse |
| N8 | Wrong external policy anchor | 1 | integration policy anchor |
| N9 | D1 records under S1 claim ID | 1 | registration differs from pinned profile |
| N10 | Runner digest absent from Git | 1 | recorded checker identity |
| N11 | Boolean `true` as sequence number | 1 | chain mismatch |
| N12 | Duplicate JSON key | 1 | duplicate key |
| N13 | Gate output total 24 (record re-hashed) | 1 | D1 fixture mismatch |
| N14 | Extra noncurrent review file | 1 | noncurrent or missing review file |
| N15 | Subject changed after reviews | 1 | state identity |
| R4 | Rollback, new history shorter than old | 1 | policy version or old anchor |

Additional positives: the audited checkout stayed clean and unchanged after every procedure, and all 120 generated synthetic private keys were deleted at the end. A full sweep found zero `.key` files left.

Checks not executed:

- Timeout handling by experiment (a suite exceeding 180 s). From reading the code it fails closed with REJECT and exit 1, leaving partial logs and no `regression.json`. Children of a timed-out test process, such as git or openssl, may outlive it.
- `core.fsmonitor` and `assume-unchanged` variants of CE-1, which belong to the same class and the same repair.
- Output-directory TOCTOU races under a concurrent local attacker.
- Ed25519 malleability or non-canonical signature encodings in OpenSSL 3.0.13. Envelope digests in the history make substitution moot for review envelopes.
- SHA-1 collision resistance of the Git pins (`--no-replace-objects` was confirmed in use).
- Python 3.8–3.12 or other OpenSSL builds; I ran only the versions listed.
- Integrity of the historical VPS raw files, which are unavailable.
- Semantic fidelity of D1/S1 implementations to their specifications, and any physical measurement.

## Trust boundaries and release decision

What this infrastructure establishes today is byte and source correspondence to pinned Git objects, plus locally reproducible synthetic fixture execution. Each item below is kept separate, as the prompt asks.

| Distinction | Established by this audit | Still open |
| --- | --- | --- |
| Cryptographic vs human identity | Signatures verify against the keys the policy names | Every key here, including the VER-012a operator and reviewers, is a local synthetic fixture key. Human identity and independence stay unestablished (F5, F14) |
| Fresh reproduction vs historical authenticity | Fresh D1/S1 runs reproduce; registration and deterministic log digests match the VPS reports | Historical records are internally consistent but unauthenticated; a fabricated record passes (F8). VPS raw files are unavailable |
| Self-issued vs independent anchors | Package anchor recomputed independently | Policy, role, applicability and checkpoint anchors in VER-012a are generated by the same process that consumes them (F12 for VER-010a) |
| Software verification vs physical validation | Synthetic accounting arithmetic reproduces (`SYNTHETIC_ACCOUNTING`, `STRICTLY_LOWER`) | No physical, energy, emissions or payout observation exists anywhere in scope; F6 shows the category can defer it |
| Regression evidence vs executed code | Genuine run: 262/262 with matching log digests | The record alone can be forged from the operator side (F1, F11) |

**Decision: HOLD** for research-infrastructure release. Research acceptance stays **PENDING** and release authority stays **false**.

Minimum to move to a merge recommendation:

1. Repair F1: run from an extracted pinned tree, isolate the parent interpreter, and check ignored and flagged paths. Add the CE-1 to CE-4 runner tests.
2. Repair F3: give BLOCKED a distinct exit code.
3. Turn this audit's negative controls into tests and rerun the mutation sweep (F2).
4. Repair or explicitly re-scope F4 through F7 in the READMEs, so the documented guarantees match the evaluator.
5. Rerun the regression and both fixtures at the new commit, and commission a fresh independent audit of that commit.

The audit tooling is preserved in this branch under `research/diy-ver-014-audit/` (see README.md).
