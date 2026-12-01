# Independent adversarial re-audit assignment
Review the frozen candidate in manifest.json, not the later packaging commit. Record auditor identity and authentication status, environment, exact source and test identities, commands, raw logs, and SHA-256. No implementation edits or merges. Run counterexamples in disposable copies. Read the entire original report and supported execution boundary. Distinguish observed findings from developer-reported results.

## Initial checkout
```sh
git clone https://github.com/thinkthoughts/rlt-diy.git rlt-diy-audit
cd rlt-diy-audit
git fetch origin diy-ver-018 diy-ver-014-audit diy-d1-002 diy-s1-002
git checkout --detach 41caeb93c627b9fda8eb1660f1fe528e193961ec
test "$(git rev-parse HEAD^{tree})" = "c59c7f94bb602766d7453916e737b9d2f9bc31b9" || exit 1
git status --porcelain=v1 --untracked-files=all --ignored
git ls-files -v | grep -v '^H '
```
Both final inspections should print nothing. Use fresh external output directories. Record tool versions. For the supported regression and provenance routes:
```sh
python3 -I -S -B scripts/verify.py "$PWD" 41caeb93c627b9fda8eb1660f1fe528e193961ec regression /tmp/audit019-regression
echo "regression exit: $?"
python3 -I -S -B scripts/verify.py "$PWD" 41caeb93c627b9fda8eb1660f1fe528e193961ec provenance /tmp/audit019-provenance
echo "provenance exit: $?"
```
Expected exit 2; independently examine records and log digests. These routes deliberately use pinned historical implementations, not an assertion that every candidate module is covered.

## Mutation replay
The existing 018f1 cumulative runner requires the exact historical 47-test baseline record and logs and full CLI record whose digests are listed in manifest.json. Obtain the original raw artifacts from operator (not embedded in Git); preserve them and verify digests. Then:
```sh
python3 -I -S -B research/diy-ver-018e/cumulative_mutations_s1.py 41caeb93c627b9fda8eb1660f1fe528e193961ec /tmp/audit019-mutations /path/to/historical/components.json /path/to/historical/mutation.json
echo "mutation exit: $?"
```
Expected 98 component detections, 0 survivors, 0 inconclusive; 135 test IDs per mutant, 13,365 executions including baseline, exit 2. Do not bypass hash guards if original artifacts are unavailable. Instead independently construct an equivalent replay from the pinned Git inventory and record the distinction. Verify every original guard mapping, mutation source digest and test ID, not merely headline counts. Inspect whether assertion failures genuinely test the removed predicate, including mocked dependencies and converted downstream exceptions.

## Adversarial scope
Reproduce all original F1–F14 cases where applicable, including D1 and S1 full fixture execution and re-anchored signed CLI negatives. Derive commands from the candidate READMEs and scripts; distinguish historical fixture routes from current evaluators. Test supported boundary shadowing, flagged paths, environment, altered dependencies, result forgery and output races. Test retained dissent, review credential separation, category, rollback with old and new trusted references, provenance, evidence inventories, malformed input and anchor issuer independence. Explore new counterexamples beyond the fixed 98 guards. Assess timeout/child process, platform and runtime trust limits. Do not equate key quorum with distinct humans or synthetic energy/emissions comparisons with measurements.

## Deliverables
Per-finding disposition (confirmed remediation, partial, unresolved, not reproduced, or new finding), severity and minimal reproducible counterexample; raw artifact manifest; independent verdict HOLD or merge recommendation with conditions. Preserve acceptance PENDING and release_authority false absent separate authorized decision. Explicitly list tests not run and unavailable evidence. No automatic release.

## VER-019b evidence handoff
Use HANDOFF.md and archive-receipt.json for the pinned archive transfer and verifier. The five principal raw record directories are available on the VPS; delivery to the auditor remains pending. Distinguish archive integrity verification from independent execution. The archive verifier lives in a later tooling checkout, not the frozen candidate.
