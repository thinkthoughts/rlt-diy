# DIY-VER-015c — Exact test identity and observed module provenance

262 test IDs registered from the preserved independent audit stderr test-start lines. Multiline test output is allowed; the new runner separately requires every registered test to succeed. Recheck IDs against the pinned audit commit. Run in isolated subprocesses over the frozen implementation and pinned package. Compare discovered, started and passed IDs including multiplicity. Record before/after file-backed module snapshots and compare research paths within frozen checkout and package to pinned bytes. Record runtime flags, paths, invocation and log digests.

Snapshots are not a complete import trace: transient/unloaded modules, subprocess imports, native code and modules outside research roots are not verified. Trusted host and launcher assumed. No release authority or historical execution authenticity. Eight component tests authored, not run by author. Legacy migration and mutation analysis pending.

From clean checkout:

    git fetch origin diy-d1-002 diy-s1-002
    python3 -B -m unittest discover -s research/diy-ver-015c -v

Then run with independently pinned checkout identity and new output directory:

    python3 -I -S -B research/diy-ver-015c/provenance.py . EXPECTED_COMMIT /tmp/diy-ver015c-provenance

Expected EXACT_TEST_INVENTORY_MATCH, 262 tests, 18 suites, exit 2.
