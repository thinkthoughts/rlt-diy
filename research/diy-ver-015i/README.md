# DIY-VER-015i — Supported entrypoint CLI rejection controls

Nineteen negative controls exercise actual scripts/verify.py at frozen repaired VER-015h commit a8107151e9edeeeca8dd8fb0a5f83807d3934010. Each uses a disposable clone, exact expected exit 1 and rejection diagnostic, empty stdout, unchanged output destination and absent sentinel. Existing and dangling destinations are compared before and after. No positive execution is counted as a negative control. C18 commits a synthetic driver change in a disposable clone and supplies its actual commit, testing dependency pinning independently of dirty-worktree rejection. C16 tests skip-worktree on a modified dependency. C14/C15 use inert-unless-imported sentinel modules. C02 supplies a shadow module through PYTHONPATH. No modification of production implementation or historical artifacts. The caller's checkout is verified before/after. Logs and record hashes are retained.

Stage A: python3 -B -m unittest discover -s research/diy-ver-015i -v (9 tests expected).
Stage B: python3 -I -S -B research/diy-ver-015i/controls.py . EXPECTED_COMMIT /tmp/diy-ver015i-controls
Expected SUPPORTED_ENTRYPOINT_CONTROLS_MATCH, 19/19, exit 2.

Limitations: host and launcher trusted; this is a bounded negative population. Direct legacy entrypoints remain accessible, child process provenance remains bounded, and output snapshots are not a complete filesystem side-effect census. No independent review or release authority. Positive VER-015h evidence is operator-reported with reported digest and clean checkout confirmation, not raw record inspection. Release HOLD.
