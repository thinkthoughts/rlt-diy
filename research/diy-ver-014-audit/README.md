# DIY-VER-014-AUDIT — Preserved independent audit, tooling and evidence

Audit result: **HOLD** for research-infrastructure release. Research acceptance **PENDING**; release authority **false**.
This directory holds audit material only. It adds no implementation change, no repair and no merge.

| Item | Value |
| --- | --- |
| Audited implementation (frozen) | commit `fb8910a334b1d4ef7da0202683def9a5f93e8ad3`, tree `29d6a6cd1dffd23ba92b1258924b7a1a92c2a261` |
| Branch base (audit preparation) | commit `89ed606d45d110e9c12ade43104fe406c93f6a19`, tree `c194dfce419c7a8256cfd9760a08b8ef0e3a259e` |
| Branch | `diy-ver-014-audit` |
| Auditor | Claude (AI auditor), requested by Dan Hawkley. Identity unauthenticated |
| Audit run | 2026-11-28, ~21:47–22:02 America/Denver |
| Report | [REPORT.md](REPORT.md); living copy https://claude.ai/artifact/YBGjYQw7vQaFVHdKnDrhkQ (rev 9) |

## Layout

```
REPORT.md                 complete audit report (findings F1–F14, controls, decision)
README.md                 this file: reproduction, dependencies, evidence classes
INVENTORY.json            every file: path, bytes, sha256, evidence class
MANIFEST.sha256           sha256sum -c manifest of every file except itself
reproduce.sh              baseline procedures: regression, VER-010a, independent anchor, VER-011b, VER-012a
run-all.sh                reproduce.sh + CE-1..CE-4 + F10 + scenarios + mutation sweep + check_results
tools/indep_anchor.py     package anchor recomputed from Git objects, no repository imports
tools/mutate.py           mutation sweep: neutralize each require(...), rerun owning suite
tools/mutate2.py          recheck survivors against every dependent suite
tools/adv_build.py        integrated-evaluator scenario builder (real Ed25519 keys, real CLI)
tools/scenarios.py        positive controls P*, attacks A*, replay R*, negative controls N*
tools/check_results.py    compares a rerun with the original observed outcomes
tools/expected_results.json  original observed outcomes (39 scenarios, 75 mutants)
tools/PARAMETRIZATION.diff   exact diff between as-run and committed adv_build.py / scenarios.py
ce/                       CE-1..CE-4 reproductions, shadow modules, F10 reproduction
evidence/observed/        raw evidence from the original audit run (independently observed)
evidence/rerun/           raw evidence from rerunning the committed tooling (independently observed)
evidence/vps-reported.json  index of VPS-reported values (operator-reported, NOT independently verified)
```

## Evidence classes

Three classes, kept apart in directory and in `INVENTORY.json` (`class` field):

1. **observed-original**: files produced by the auditor's own execution during the audit, copied byte for byte from the audit workspace. Paths inside the files (`/tmp/...`, `/home/claude/...`) are the original run paths.
2. **observed-rerun**: files produced by `run-all.sh` from the committed copy of the tooling, in a fresh scratch directory, after the report was written. This shows the preserved tooling reproduces the findings.
3. **vps-reported**: values the operator reported from the VPS. They live in the existing evidence JSONs of this repository; `evidence/vps-reported.json` indexes them with their Git blob IDs. Their raw files were never available to the auditor, so their integrity and authenticity are **unverified**. Where a VPS value is deterministic (registrations, test and gate stdout, package anchor), the observed value matches it exactly; the remaining record digests differ by design (interpreter string, timing, fresh random keys).

Synthetic-trust note: every key used anywhere here is a locally generated synthetic Ed25519 fixture key. A `REQUIRED_KEY_QUORUMS_RESOLVED` result in any scenario is a cryptographic threshold over such keys, never human or independent authorization. Nothing here is physical validation, an energy or emissions measurement, or a payout.

## Requirements

No Python packages beyond the standard library. Tested exactly with:

| Dependency | Version used | Requirement |
| --- | --- | --- |
| Python | 3.13.18 (CPython, Clang 23.1.3), `/usr/local/bin/python3` | 3.8+ expected by the audited code; tooling verified only on 3.13.18 |
| Git | 2.43.0 | `--no-replace-objects`, `update-index --skip-worktree` |
| OpenSSL CLI | 3.0.13 (30 Jan 2024) | 3.x with Ed25519 `genpkey`/`pkeyutl -rawin` |
| Shell tools | bash 5, GNU coreutils (`sha256sum`, `cp -a`, `wc`, `tr`, `cut`), grep, sed | |
| Disk / time | ~10 MB scratch; 3 min 30 s for `run-all.sh` on the audit host | |

Network access is needed only to clone and fetch.

## Reproduction

```bash
# 1. A pristine clone of the frozen implementation (read only for every script here).
git clone https://github.com/thinkthoughts/rlt-diy.git rlt-diy-frozen
cd rlt-diy-frozen
git fetch origin diy-d1-002 diy-s1-002 diy-ver-014-audit
git checkout --detach fb8910a334b1d4ef7da0202683def9a5f93e8ad3
git rev-parse HEAD^{tree}        # 29d6a6cd1dffd23ba92b1258924b7a1a92c2a261
cd ..

# 2. The audit material, from this branch, in a separate directory.
git -C rlt-diy-frozen worktree add --detach ../rlt-diy-audit origin/diy-ver-014-audit
#    (or clone a second copy; keep it outside the frozen checkout's working tree)
cd rlt-diy-audit/research/diy-ver-014-audit
sha256sum -c MANIFEST.sha256

# 3. Run everything into a NEW scratch directory outside both checkouts.
./run-all.sh ../../../rlt-diy-frozen /tmp/diy-ver-014-rerun
#    ends with AUDIT_REPRODUCTION_MATCH (exit 0) when outcomes equal the original audit
```

Individual parts, each with `REPO WORK` arguments:

- `./reproduce.sh REPO WORK` prints `BASELINE_REPRODUCTION_OK`.
- `ce/ce1-skip-worktree.sh`, `ce/ce2-ignored-shadow.sh` and `ce/ce4-untracked-claim.sh` act on copies of REPO made inside WORK. `ce/ce3-pythonpath.sh` runs against REPO itself and modifies nothing; it checks that REPO stays clean before and after. CE-4 needs `reproduce.sh` outputs in the same WORK.
- `python3 -I ce/f10-validate-gate.py REPO`.
- `AUDIT_REPO=REPO AUDIT_WORK=WORK AUDIT_SCEN=WORK/scen python3 -I -B tools/scenarios.py P A` (also `A7R N`). The scenarios need `reproduce.sh` outputs in WORK.
- The mutation sweep rewrites files in place and restores them, so always point it at a disposable copy: `cp -a REPO WORK/mut; python3 -I tools/mutate.py WORK/mut diy-ver-012/integrate.py diy-ver-011a/axis_review.py diy-ver-011b/claim.py > WORK/mutants.jsonl; python3 -I tools/mutate2.py WORK/mut WORK/mutants.jsonl`.

Expected run-specific differences: `regression.json`, claim `execution.json` and VER-012a `result.json` digests vary with interpreter path, test timing and fresh random keys. The CE-2/CE-3 forged record is deterministic (`c164e431c971067657a6d05654f709e0a0f3b2b322b855b61b70d58de6c529e9` in both the original run and the rerun on the same interpreter).

## Tool provenance

SHA-256 of the tools exactly as run during the audit (workspace `/home/claude/audit/tools/`):

```
31965eed5493cf45ccac54d6eb10b2f738681d1e052af33e9d28a3095e955f94  indep_anchor.py   (committed unchanged)
fd2674338329691d498246c43a4dd861b63a27114e3b2ca2e64ef9d39ffd7ee3  mutate.py         (committed unchanged)
558cc7f6f77219f43b20556f36c2d20364fb220a97e2129a8a2e55e68b47d031  mutate2.py        (committed unchanged)
b3921dad9ea98a4284c15aeb842f38e859c0716225e9b3fcce346a5cfcb6472a  adv_build.py      (committed with path parametrization)
f2feca19264a0dccc2fcaae7b297aa51207d06b520088987ca25856292a2199a  scenarios.py      (committed with path parametrization)
```

The committed `adv_build.py` and `scenarios.py` differ from the as-run versions only as shown in `tools/PARAMETRIZATION.diff`:

- Paths come from the `AUDIT_REPO`, `AUDIT_WORK` and `AUDIT_SCEN` environment variables, with the original paths as defaults.
- Synthetic key directories are removed at interpreter exit. During the audit they were deleted by hand: 120 keys, with zero left afterwards.

One harness change happened during the audit itself, and it is part of the as-run `adv_build.py`. The P* and A* scenarios first ran with a builder that derived checkpoints through `axis_review.replay()`. Before the N* and R* runs it was switched to compute checkpoints independently, so malformed histories reach the evaluator. The rerun of all 39 scenarios with the committed builder reproduces every original outcome (`evidence/rerun/check_results.log`).

Packaging incident, corrected before commit: the first rerun of the committed `run-all.sh` invoked the F10 script with `python3 -I` and without `-B`. Importing `claim.py` therefore wrote eight untracked `__pycache__/*.pyc` files into the frozen checkout. Tracked files and HEAD were unaffected. The original audit's own F10 run used `-I -B`, and its final clean check recorded 0 entries. The correction runs every `run-all.sh` step with `-B`, sets `sys.dont_write_bytecode` in the F10 script, and adds a final assertion (`frozen-checkout-after.log`) that the frozen checkout has zero porcelain entries, including ignored files, and zero flagged index entries. I removed the bytecode and redid the rerun from a fresh directory. `evidence/rerun/` holds that second rerun only.

## Exclusions

- **Private keys and credentials.** No private key was ever written into the repository tree. All scenario keys lived in temporary directories and were deleted; a sweep for `PRIVATE KEY` over all included evidence finds none. Included `.pem` files are Ed25519 public keys of synthetic fixtures.
- **Scenario input directories** (~6.3 MB per run of policies, histories, signed envelopes and fresh runs). They contain random per-run keys and are regenerated by `tools/scenarios.py`; their outcomes are preserved in `evidence/*/scenarios/results-*.json`.
- **The VER-010a `package/` directory.** These are byte copies of pinned Git blobs already in this repository; `commitment.json` (anchor `c5dfd2a9…`) records every file's digest.
- **Copies of the repository** used for CE-1, CE-2, CE-4 and the mutation sweep, and the 3,431-line CE-1 sentinel file (line count recorded in the logs).
