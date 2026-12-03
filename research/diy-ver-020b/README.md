# DIY-VER-020b — Repository-local Git execution boundary (N2 remediation)

Status: **Release HOLD / Acceptance PENDING / release_authority false.** Developer evidence only; no independent audit has reviewed this branch. N1, N3 and N4 are out of scope and remain open.

## Identities

| Item | Value |
|---|---|
| Development baseline | `d0f7b6b2541c449020c8cfe6908e7e8371d19b1c` |
| Frozen audited candidate (unchanged) | `41caeb93c627b9fda8eb1660f1fe528e193961ec`, tree `c59c7f94bb602766d7453916e737b9d2f9bc31b9` |
| Implementation commit | `29f08ab6f48b0212baf6536f963020be3cb4bbaf`, tree `66a5711625d1c337cc9bdfec14a128ad7fea4ee1` |
| Controls harness commit | `4b7e595c9e7e693787e4dc3b3cb285b1182888c9`, tree `911948c22c727ea8776b51f226f61f7b5b6f578e` |
| scripts/verify.py SHA-256 | `32fb5e6062a8796be69bf927eb17e21c2a1d001872d2a35a2168f9546f30a644` |
| Pinned boundary dependencies | unchanged (`f8b63c67…`, tree `790279f8…`); bytes still checked by verify.py |

Evidence commit and manifest digest: see `manifest.json` and the commit that adds it.

## Finding N2

The DIY-VER-019 re-audit showed a clean filter defined in `.git/config` and activated through `.git/info/attributes` executing during the supported regression route, which still reported `SUPPORTED_EXECUTION_MATCH`. Developer reproduction on the baseline: 917 executions, exit 2. The count depends on the environment; the auditor observed 911.

Execution path: `scripts/verify.py` → `git status --porcelain --ignored` on the checkout (stat-dirty files pass through the clean filter) → pinned `isolate.py` / `provenance.py` children, which run the same `git status` and `ls-files` and `fetch` from the checkout (`upload-pack` reads repository config). The pinned children cannot be edited without moving the boundary pin, so the boundary sits in the entrypoint, ahead of every Git command.

## Change (scripts/verify.py only)

`preflight(repo)` runs inside `check_boundary`, immediately after the `repo == ROOT` identity check and before any Git command touches the checkout. It runs again before the post-execution boundary check.

1. `.git` must be a real directory; a gitfile or a symlink fails (worktree and gitdir redirection). `.git`, `.git/info`, `.git/objects` and `.git/objects/info` must hold no symlinks.
2. Forbidden metadata: `commondir`, `gitdir`, `config.worktree`, `shallow`, `modules`, `info/grafts`, `objects/info/alternates`, `objects/info/http-alternates`.
3. `.git/info/attributes` may hold only blank and comment lines.
4. `.git/config` is a regular file, parsed by the same Git with `git config --file … --no-includes --null --list` (cwd `/`, controlled environment), so no parser differential is introduced. Key allowlist: `core.{repositoryformatversion,filemode,bare,logallrefupdates,ignorecase,precomposeunicode,symlinks}`, `remote.*.{url,fetch}`, `branch.*.{remote,merge}`, `user.{name,email}`. `core.bare` must be false; format version 0 or 1, with every `extensions.*` key rejected. Every other key fails, including `filter.*`, `include.*`, `includeIf.*`, `core.worktree`, `core.fsmonitor`, `core.hooksPath`, `core.attributesFile`, `core.autocrlf`, `core.checkStat`, `diff.*`, `remote.*.promisor` and `extensions.*`.
5. `rev-parse --absolute-git-dir` and `--show-toplevel` must equal the checkout. The index may hold no gitlink and no unmerged entry (`ls-files -s`).
6. The digests of the config and attributes files taken before the child must equal those taken after it; otherwise the run fails with `repository metadata changed`.
7. `GIT_ATTR_NOSYSTEM=1` is added to the entrypoint's own Git environment. The child environment is unchanged.

Legitimate checkouts: a plain `git clone` with `git fetch origin <branches>` and a detached checkout passes. Operator-local settings such as `commit.gpgsign`, `pull.rebase` or `credential.helper` cause rejection. Use a dedicated clone.

## Results (developer-run, this container: git 2.43.0, CPython 3.13.18, Linux)

| Check | Result |
|---|---|
| Unit tests: `research/diy-ver-020b` | 31/31 OK |
| Unit tests: `research/diy-ver-015h` (existing entrypoint) | 17/17 OK |
| N2 CLI negative controls | 18/18 pass: exit 1, exact diagnostic, empty stdout, no output, **0 sentinel bytes** |
| Baseline calibration of the same setups | 7 execution-capable cases live on the baseline (917, 917, 1, 917, 917, 917, 917 executions); 2 of them still reported `SUPPORTED_EXECUTION_MATCH` |
| Original F1 controls (015i C01–C19, including the CE-1–CE-4 analogues C16, C15, C02, C14) | 19/19 pass against the new entrypoint |
| Positive supported routes on 29f08ab | regression, provenance, claim D1/S1, fixture D1/S1: all exit 2, `SUPPORTED_EXECUTION_MATCH`; inner `REGRESSION_MATCH`, `EXACT_TEST_INVENTORY_MATCH`, `PINNED_CLAIM_EXECUTION_MATCH`, `INTEGRATED_RESEARCH_REPRODUCTION_MATCH`; checkout clean after each run |

Eight baseline-accepted configurations are newly rejected: alternates, grafts, shallow, config symlink, fsmonitor, hooksPath, promisor and checkStat. On the baseline these produced `SUPPORTED_EXECUTION_MATCH` without sentinel execution; the `-c` overrides already neutralised fsmonitor and hooksPath. They are rejected as identity-redirection or fail-closed controls.

The claim and fixture inputs were regenerated with 010a `reproduce.py` and 011b `claim.py register` in a separate checkout of `fb8910a3`. They reproduce the documented anchor `c5dfd2a9…`, D1 registration `a7870ab4…` and S1 registration `90890d99…`.

## Reproduction

```sh
git clone https://github.com/thinkthoughts/rlt-diy.git r && cd r
git fetch origin diy-ver-020b diy-ver-018 diy-d1-002 diy-s1-002
for b in $(git branch -r --format='%(refname:short)' | grep -v HEAD); do git branch -q "${b#origin/}" "$b" 2>/dev/null; done
git checkout -q --detach 4b7e595c9e7e693787e4dc3b3cb285b1182888c9
python3 -B -m unittest discover -s research/diy-ver-020b -p 'test_*.py' -v      # 31 tests
python3 -I -S -B research/diy-ver-020b/controls.py "$PWD" 4b7e595c9e7e693787e4dc3b3cb285b1182888c9 /tmp/v020b-controls
echo "controls exit: $?"   # expect 2, N2_BOUNDARY_CONTROLS_MATCH, 18/18, calibration 18, F1 19/19
git checkout -q --detach 29f08ab6f48b0212baf6536f963020be3cb4bbaf
python3 -I -S -B scripts/verify.py "$PWD" 29f08ab6f48b0212baf6536f963020be3cb4bbaf regression /tmp/v020b-regression; echo $?   # 2
python3 -I -S -B scripts/verify.py "$PWD" 29f08ab6f48b0212baf6536f963020be3cb4bbaf provenance /tmp/v020b-provenance; echo $?  # 2
```

The local branch loop makes the historical pins reachable in the disposable clones that the harness creates. For claim and fixture, regenerate the inputs as described in 015b, 010a and 011b, then pass them in the 015h argument order. Run every command from a fresh output path. Record digests will differ between runs because they include paths and timing.

## Limitations and unresolved cases

- **TOCTOU / concurrent writers.** The preflight and the Git commands that follow it are not atomic. A process that can write the `.git` directory between the preflight and the child's `git status` can still inject a filter. The post-run fingerprint detects a change to config or attributes only after the fact, and execution may already have happened. The model requires that no concurrent writer exists.
- **Local filesystem trust.** Hard links, bind mounts, FUSE, or a filesystem that returns different bytes on successive reads are not detected. Only symlinks are checked, and only at the named levels. Ownership and permissions are not checked beyond Git's own `safe.directory` behaviour.
- **Runtime and host trust.** `/usr/bin/git`, `/usr/share/git-core/templates` (used by the child's `git init`), the Python interpreter, `sh` and system libraries are trusted. Host-level files (`/etc/gitattributes` in the pinned child, which lacks `GIT_ATTR_NOSYSTEM`, and `/` as cwd for the config parse) are host trust. Git semantics may change between versions; only git 2.43.0 was exercised.
- **Child boundary.** The pinned `isolate.py` and `provenance.py` are unchanged. Their direct invocation, and every historical entrypoint, bypass this preflight and remain unsupported for new evidence.
- **Allowlist scope.** The allowlist is a fixed, version-specific population. The 18 controls are a bounded negative population, not an exhaustive enumeration of Git's execution-capable configuration. `remote.*.url` values are permitted but never used by the boundary operations. Tracked `.gitattributes` built-in conversions (eol, working-tree-encoding) are not rejected; identity there relies on the existing byte comparison in `isolate.checkout`, and no tracked `.gitattributes` exists at the pins.
- **Evidence.** All runs are developer-executed, unsigned and unauthenticated. A sentinel count measures one observable channel, not total side effects. Logs contain local container paths.
- Not run: a VPS or second-platform replay, macOS (`DYLD_`, `precomposeunicode`), other git versions, the mutation replay, and the independent audit.
