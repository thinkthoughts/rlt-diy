# DIY-VER-015 — Stage A: isolated frozen execution

New opt-in launcher; historical entrypoints remain vulnerable and unchanged.
Do not interpret this as F1 closure or a release gate. Run only with
python3 -I -S -B. Trusted host, interpreter, Git, OS and launcher bytes assumed.
Reject inherited PYTHON*, GIT_*, LD_* and DYLD_* variables, ignored/untracked
paths and flagged index entries. Verify tracked bytes directly against Git
objects. Fetch exact frozen implementation and D1/S1 pins into a new temporary
Git repository with controlled environment; run only there. Recheck both
checkouts and preserve an outer record with frozen source inventory hashes.
The outer record is unsigned and does not establish historical execution truth.
The launcher itself must be obtained from an independently pinned trusted source;
an adversarial machine can falsify any local output.

Nine component tests authored, not executed by author. They exercise the
preflight conditions corresponding to CE-1..4 and related variants, not the
complete original counterexample harness. Full positive execution, original
counterexample retests against the new entrypoint, exact test ID inventory,
loaded module hashes, runtime provenance, and migration of old CLI paths
remain outstanding. This stage intentionally runs the frozen 262-test
implementation, not a new release regression. Linux /usr/bin/git assumed.
No mutation score improvement claimed.

From repository root:
    python3 -B -m unittest discover -s research/diy-ver-015 -v

After component tests, use a fresh clean checkout and independently pinned
HEAD, then:
    python3 -I -S -B research/diy-ver-015/isolate.py . EXPECTED_CHECKOUT_COMMIT regression /tmp/diy-ver015-regression

Expected outer ISOLATED_EXECUTION_MATCH, inner REGRESSION_MATCH, exit 2.
No release authority. F1/F11 remain open pending end-to-end verification.
