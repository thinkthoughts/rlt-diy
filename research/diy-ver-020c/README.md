# DIY-VER-020c — Supported execution of the current integrated and axis evaluators (N1 remediation)

Status: **Release HOLD / Acceptance PENDING / release_authority false.** These are developer-run results only, and no independent audit has reviewed this branch. N3 and N4 are out of scope and remain open. S1-003 is not integrated into the claim layer.

## Identities

| Item | Value |
|---|---|
| Development baseline | `59b2d9c07fe6df8f0bae14d42594f0966e12b6fb` (VER-020b evidence commit), tree `ec871761d07d965857d81dbb41ea9d24c32ac2f8` |
| Independent audit (N1 source) | `1c950731dd8f41a9ae7684ef9102d3e025b20182`, `research/diy-ver-020a/REPORT-ARCHIVED.md` |
| Frozen VER-019 candidate, pinned as the evaluator commit (unchanged) | `41caeb93c627b9fda8eb1660f1fe528e193961ec`, tree `c59c7f94bb602766d7453916e737b9d2f9bc31b9` |
| Launcher / dependency-pin commit (`CURRENT_PIN`) | `c672e83d2141def453ee2bf10168ac13fe533cbe`, tree `3195beb955e83e06c7a71e6b9b7330b91cdc5883` |
| Entrypoint implementation commit | `aaf8439cccca509db9384189966ead816a1fa42c`, tree `e9071d7d6357cffa7d3978cb287c8421ce5e5be1` |
| Controls harness commit (evidence checkout) | `f47ea3fc4b8cc5f40de2e1694b61b3b50973b95f`, tree `79d43f265dc520ce5343f0c9f05a6ed616027c9c` |
| `scripts/verify.py` SHA-256 | `2d231d628267331ebbdfb840d83bae85caa19f6c16890ef4b1805e101f50d6e9` (baseline `32fb5e60…`) |
| `current.py` / `runner.py` / `inventory.json` SHA-256 | `f2ec4282…81502` / `c1dcfbd5…0f58a` / `0b428dd3…f8e5` |
| VER-020b boundary pin | `PIN f8b63c67…`, `TREE 790279f8…` and `DEPENDENCIES`, all unchanged |
| Evidence commit and manifest | the commit that adds `manifest.json`; per-file SHA-256 in `manifest.json` |

## Finding N1 (reproduced before any change)

`evidence/n1-baseline/` was produced by `evidence/tools/n1_baseline.py` at the unmodified baseline. It builds the audit's A3 scenario: the operator key and ID act as reviewer `auth-0`, the author key is unrelated, and every required software axis has a PASS.

- **Pristine clone:** `REJECT: operator key absent from author keys`, exit 1.
- **With one untracked `research/diy-ver-011a/separation.py`:** exit **0**, `REQUIRED_KEY_QUORUMS_RESOLVED`, `operator_credential_separation_verified: true`, and `fresh_execution.checkout` = `59b2d9c…` / `ec871761…`. The shadow ran once, as the sentinel confirms.
- **Root cause:** `claim017b`'s status check uses `--untracked-files=no` and returns an empty status, while the full status shows `?? research/diy-ver-011a/separation.py`.

## Change

1. **`research/diy-ver-020c/inventory.json`** lists 20 top-level modules by path, blob ID and SHA-256 at the frozen candidate, plus the two routes.
   - `integrated`: main `integrate017e`, 19 modules.
   - `axis`: main `axis017e`, 8 modules.
   - This is the observed import graph of both evaluators. All 20 blobs are identical at `59b2d9c` and `41caeb9`. There are six fetch pins: `41caeb9`, `fb8910a`, `8c1eff6`, `5099cf7`, `14541fd` and `87c6647`.
2. **`current.py` (launcher)** does the following, in order:
   1. Checks the input checkout: HEAD equals the pin; the tree is clean including untracked and ignored files; no index flags; and every inventory path in the checkout carries exactly its pinned bytes.
   2. Fetches the pins into a new object store and checks out `41caeb9` there.
   3. Re-verifies every inventory file and the clean state of that store.
   4. Runs the evaluator through `runner.py`. The integrated evaluator receives the materialized repository, never a caller-supplied one.
   5. Checks the loaded-module record and classifies the result.
   6. Re-checks that both checkouts are unchanged.
3. **`runner.py`** works in four steps:
   1. It reads each approved file once, checks its SHA-256 and compiles it from memory; `__pycache__` is never consulted.
   2. It replaces `sys.meta_path` with builtin, frozen and pinned finders. Only standard-library names resolve from the interpreter's start-up stdlib path. The evaluators' own `sys.path.insert` calls therefore cannot select a module.
   3. Any name that the modified `sys.path` would resolve outside the inventory and stdlib is refused (exit 70). Names that exist nowhere are recorded as absent; in practice these are the stdlib's `nt`, `msvcrt` and `_winapi` probes. Ignored shadows are recorded.
   4. After the evaluator returns, every `sys.modules` entry must be a pinned module (loader, path and digest) or stdlib.
4. **`scripts/verify.py`** gains the `integrated` (14 arguments) and `axis` (11 arguments) routes.
   - The new dependency set `CURRENT_DEPENDENCIES` is pinned separately to `CURRENT_PIN`. This is the only new pin: a launcher cannot name its own commit, so a later commit has to pin it, as in 020b. The existing pin, dependency list and preflight are byte-identical; a test checks this.
   - Exit codes: **RESOLVED 0, PENDING 2, BLOCKED 3, REJECTED 1.** REJECTED arrives with a JSON result and an evaluation record. A boundary rejection stays exit 1 with empty stdout. Usage stays 64.
   - Exit 0 keeps its F3 meaning: a scoped key-quorum resolution (`resolution_scope: REQUIRED_KEY_QUORUMS_ONLY`), never acceptance or release.
5. **Authority checks.** The launcher walks the whole evaluator result and rejects any of the following:
   - a true `release_authority` or a true human-independence, physical, semantic, authenticity or freshness flag;
   - any `acceptance` other than PENDING;
   - any `SCOPED_PASS`;
   - a status/exit mismatch;
   - a fresh execution that does not attest `41caeb9` and the pinned `claim017b` bytes.

   `verify.py` checks the record again: decision, exit, evaluator identity, scope, `acceptance` PENDING and six false flags.

## Results (developer-run: this container, CPython 3.13.18, git 2.43.0, OpenSSL 3.0.13, Linux)

| Check | Result | Evidence |
|---|---|---|
| N1 at baseline (requirement 1) | reproduced: pristine exit 1; shadowed exit 0 with separation `true` | `n1-baseline/` |
| Unit tests `diy-ver-020c` | 36/36 OK | `unit-020c.log` |
| Unit tests `diy-ver-020b` and `diy-ver-015h` (unchanged) | 31/31 and 17/17 OK | `unit-020b.log`, `unit-015h.log` |
| N1 CLI controls through real `verify.py` | **20/20 pass, 20/20 calibrated**, `N1_BOUNDARY_CONTROLS_MATCH` | `n1-controls/` |
| F3–F10, F13 and F14 stage replays (unchanged 017f files) routed through `verify.py` | **122/122**: 120 supported executions plus 2 usage translations; decisions RESOLVED 24, PENDING 26, BLOCKED 18, REJECTED 52 | `stage-replay/` |
| VER-020b N2 controls against the 020c entrypoint | 18/18; baseline calibration 18/18 (live cases 917, 917, 1, 917, 917, 917, 917 executions) | `n2-controls/` |
| Original F1 controls (015i C01–C19) | 19/19 | `n2-controls/` |
| Existing `regression` route | `SUPPORTED_EXECUTION_MATCH`, exit 2; inner `REGRESSION_MATCH` 262/262 in 18 suites | `route-regression/` |
| Existing `provenance` route | `SUPPORTED_EXECUTION_MATCH`, exit 2; `EXACT_TEST_INVENTORY_MATCH` | `route-provenance/` |

Every evidence checkout ended clean at `f47ea3f`, including untracked and ignored files.

### N1 controls (`controls.py`)

Each case uses a disposable clone of the implementation commit. A case passes only if:

- the supported route gives exactly the expected outcome, and
- its sentinel stays empty.

**Calibration** runs the historical evaluator directly in the same prepared clone. Every planted module was live on that path. Seven calibrations forged exit 0 with `operator_credential_separation_verified: true`: N1-01 to N1-05, N1-10 and S-01.

| Case | Plant | Supported route |
|---|---|---|
| P-01 / P-02 | none (pristine, integrated / axis) | REJECTED (operator key absent), exit 1 / RESOLVED, exit 0 |
| N1-01 | original: untracked `011a/separation.py` | `REJECT: dirty or ignored checkout` |
| N1-02 | ignored `011a/separation.py` (committed `.gitignore`) | `REJECT: dirty or ignored checkout` |
| N1-03 / 04 / 05 | **committed** `separation.py` in `011a` / `015b` / `010a` | executed; pinned `017e/separation.py` loaded; REJECTED as pristine; sentinel 0 |
| N1-06 / 07 | committed `005/freshness.py`, `007/category.py` | executed; pinned modules loaded; REJECTED as pristine; sentinel 0 |
| N1-08 (axis) | committed unchecked-hash `.pyc` for `017e/freshness.py` | executed; source bytes loaded; RESOLVED as pristine; sentinel 0 |
| N1-09 (axis) | untracked `.pyc` for `017e/evidence017a.py` | `REJECT: dirty or ignored checkout` |
| N1-10 | committed `.pyc` for `017e/separation.py` | executed; REJECTED as pristine; sentinel 0 |
| S-01 / S-02 / S-03 | committed modification of an inventory module (`017e/separation`, `005/review`, `017e/decision` on axis) | launcher `REJECT: checkout module differs from pinned inventory: <name>`, then `REJECT: boundary execution rejected` |
| S-04 / S-05 / S-06 | committed modification of `runner.py`, of `inventory.json` (redirecting `separation`) and of `current.py` | `REJECT: boundary bytes mismatch: research/diy-ver-020c/<file>` |
| S-07 | `PYTHONPATH` pointing to a shadow directory | `REJECT: unsafe inherited environment` |
| B-01 (axis) | N2 filter in `.git/info/attributes` | `REJECT: repository metadata: info/attributes` |

### Stage replay (`route_replay.py`)

Each 017f replay file runs unchanged. Its own scenarios and stage-specific assertions decide each case; their SHA-256 digests are in `replay.json`.

- Only the evaluator subprocess call is redirected. The adapter returns the evaluator's own stdout, stderr and exit, read back from `evaluator.stdout` / `evaluator.stderr`, after checking them against the digests in `current.json` and `entrypoint.json`.
- The adapter also checks the module-correspondence record and the authority fields on every call.
- **Usage translations:** the two `016d missing-reference` calls (axis and integrated) receive `verify.py`'s pre-execution `REJECT: argument count` as usage exit 64. Each is logged as `USAGE_BOUNDARY`, and no evaluator ran.

| Stage | Finding | Controls | Decisions through the supported route |
|---|---|---|---|
| 016 | F3 decision exits | 6/6 | BLOCKED 2, PENDING 2, RESOLVED 2 |
| 016a | F4 retained dissent | 16/16 | BLOCKED 10, REJECTED 2, RESOLVED 4 |
| 016b | F5 operator separation | 8/8 | PENDING 1, REJECTED 6, RESOLVED 1 |
| 016c | F6 category binding | 8/8 | PENDING 1, REJECTED 5, RESOLVED 2 |
| 016d | F7 trusted current reference | 18/18 | PENDING 2, REJECTED 10, RESOLVED 4 (+2 usage) |
| 017 | F8 historical checker identity | 7/7 | PENDING 2, REJECTED 4, RESOLVED 1 |
| 017a | F9 evidence integrity | 18/18 | PENDING 4, REJECTED 12, RESOLVED 2 |
| 017b | F10 malformed S1 gate | 15/15 | PENDING 2, REJECTED 13 |
| 017d | F13 vocabulary | 14/14 | BLOCKED 4, PENDING 6, RESOLVED 4 |
| 017e | F14 credential boundary | 12/12 | BLOCKED 2, PENDING 6, RESOLVED 4 |

F12 (017c) does not use these evaluators and was not replayed. In every RESOLVED case, the record keeps `acceptance` PENDING and `release_authority`, `human_independence_verified`, `physical_validation_verified` and `semantic_validity_verified` all false.

## Reproduction

Prepare the inputs in a separate clone at `fb8910a`, as 015b and 020b document:

```sh
git clone https://github.com/thinkthoughts/rlt-diy.git src && cd src
for b in $(git branch -r --format='%(refname:short)' | grep -v HEAD); do git branch -q "${b#origin/}" "$b" 2>/dev/null; done
git checkout -q --detach fb8910a334b1d4ef7da0202683def9a5f93e8ad3
E="env -i PATH=/usr/bin:/bin HOME=/root LANG=C.UTF-8"; I=/tmp/v020c-inputs; mkdir -p $I
A=c5dfd2a937b520ae1d0e692568eb3e8539ecbc2434612c72f8d2b319d2b9d74b
$E python3 research/diy-ver-010a/reproduce.py reproduce . $I/run010a          # exit 2, anchor $A
$E python3 research/diy-ver-011b/claim.py register . DIY-D1-002 $A $I/d1-registration.json   # a7870ab4…
$E python3 research/diy-ver-011b/claim.py register . DIY-S1-002 $A $I/s1-registration.json   # 90890d99…
```

D1 and S1 claim executions come through the existing supported `claim` route, from a clean clone at any pinned commit (here `59b2d9c`):

```sh
$E python3 -I -S -B scripts/verify.py "$PWD" "$(git rev-parse HEAD)" claim $I/d1-claim $I/run010a/package $I/run010a/commitment.json $A DIY-D1-002 $I/d1-registration.json a7870ab48d7e5864c101e0e765a23dd2e15cd16b184e9aa2f40ab685ce30a348
$E python3 -I -S -B scripts/verify.py "$PWD" "$(git rev-parse HEAD)" claim $I/s1-claim $I/run010a/package $I/run010a/commitment.json $A DIY-S1-002 $I/s1-registration.json 90890d99475f57880582b1b7a89a01edbf16ed89fef8a5a52dce5d531f8f4973
```

Then, from a dedicated clean clone detached at the harness commit (fresh output paths each time):

```sh
C=f47ea3fc4b8cc5f40de2e1694b61b3b50973b95f; git checkout -q --detach $C
$E python3 -B -m unittest discover -s research/diy-ver-020c -p 'test_*.py' -v      # 36
$E python3 -B -m unittest discover -s research/diy-ver-020b -p 'test_*.py' -v      # 31
$E python3 -B -m unittest discover -s research/diy-ver-015h -p 'test_*.py' -v      # 17
$E python3 -I -S -B research/diy-ver-020c/controls.py "$PWD" $C /tmp/v020c-n1 $I/run010a/package $I/run010a/commitment.json $I/d1-registration.json $I/d1-claim   # exit 2
$E python3 -I -S -B research/diy-ver-020c/route_replay.py "$PWD" $C /tmp/v020c-replay $I/run010a/package $I/run010a/commitment.json $I/d1-registration.json $I/d1-claim $I/s1-registration.json $I/s1-claim   # exit 2
$E python3 -I -S -B research/diy-ver-020c/n2.py "$PWD" $C /tmp/v020c-n2                                                  # exit 2
$E python3 -I -S -B scripts/verify.py "$PWD" $C regression /tmp/v020c-regression; echo $?   # 2
$E python3 -I -S -B scripts/verify.py "$PWD" $C provenance /tmp/v020c-provenance; echo $?   # 2
```

A single evaluation through the supported route takes the evaluator's own arguments, with `REPO` omitted on the integrated route:

```sh
$E python3 -I -S -B scripts/verify.py "$PWD" $C integrated /abs/new-out PACKAGE COMMITMENT INPUTS POLICY ANCHOR OLD_HISTORY OLD_CHECKPOINT OLD_ANCHOR NEW_HISTORY NEW_CHECKPOINT /abs/new-fresh TRUSTED_REFERENCE TRUSTED_SHA256 STREAM
$E python3 -I -S -B scripts/verify.py "$PWD" $C axis /abs/new-out INPUTS POLICY ANCHOR OLD_HISTORY OLD_CHECKPOINT OLD_ANCHOR NEW_HISTORY NEW_CHECKPOINT TRUSTED_REFERENCE TRUSTED_SHA256 STREAM
```

Output digests vary between runs, because records include temporary paths and fresh synthetic keys.

## Limitations and unresolved cases

- **Interpreter and host trust.** The runner trusts the interpreter's start-up standard-library path, together with `/usr/bin/git`, OpenSSL, the Git templates used by `git init`, and system libraries. A writable standard-library directory is out of scope. Only CPython 3.13.18 on Linux was exercised.
- **Child processes of the evaluator.** The integrated evaluator runs the pinned D1/S1 suites and gate in temporary directories, using `python3 -I` without the runner. Those children execute only pinned Git blob bytes written by `claim017b`, and they sit outside the module-correspondence record. Likewise, OpenSSL and Git subprocesses are not module-pinned.
- **Inventory derivation.** The inventory is the observed import graph for the exercised scenarios. A lazy import of an unlisted research module would be refused (exit 70 and launcher rejection), not silently loaded. Route coverage is therefore fail-closed, not proved complete for unexercised code paths.
- **Standard-library shadows.** No standard-library module is first imported after the evaluators edit `sys.path`, so a stdlib-name shadow is not live in these evaluators. The runner's stdlib-only resolution is covered by a unit test, not by a CLI control.
- **TOCTOU.** The materialized repository is private to the launcher and re-verified after execution. A concurrent writer with access to the launcher's temporary directory, or to the source `.git`, between checks remains out of model, as in 020b.
- **Usage translation.** For the two `016d missing-reference` cases, the adapter presents the boundary's `argument count` rejection as the evaluator's usage exit 64. This is disclosed and logged; no evaluator executed.
- **Unchanged items.** Historical entrypoints and direct invocation of `integrate017e.py`, `axis017e.py`, `isolate.py` and `provenance.py` bypass this boundary and remain unsupported for new evidence. `claim017b`'s tracked-only status check is unchanged, because it is pinned at the frozen candidate; the supported route does not depend on it.
- **Evidence.** All results are developer-executed, unsigned and unauthenticated, and logs contain container paths. Synthetic keys were generated per scenario and removed. Not run: VPS or second-platform replay, macOS, other Python or git versions, the mutation populations, and any independent audit.
- **Out of scope, still open.** N3 (subject transitions and retained dissent), N4 (uncovered mutation survivors), human independence, physical validation, trusted current-reference distribution and historical execution authenticity.
