# DIY-VER-010a — Source-backed reproduction and execution provenance

Unmerged research candidate. A2/A5/A8 partial repairs, not complete closure.
Builds a real VER-003 package from its three fixed Git commits, checks exact
source blob correspondence and the VER-004 commitment, then runs the pinned
D1 and S1 unittest suites in disposable directories. These remain synthetic
scientific fixtures, not physical validation. The checker does not run arbitrary
caller-supplied package code; the fixed pinned test sources are trusted.
The earlier integrated checker is unchanged. Its exit ambiguity remains until
a future integrated revision; the new CLI distinguishes usage 64, rejection or
execution failure 1, and valid pending 2. No release exit 0.

Execution metadata and raw test logs are separate from invariant package bytes.
The record captures checkout commit/tree, Python and Git versions, runner digest,
test commands, exit codes and log digests. It is self-reported local execution,
not authenticated attestation. A trusted runtime and stable files are assumed.
Tracked dirty check does not exclude untracked or ignored files. Test discovery
success is not proof of expected test count; inspect raw logs. A failed or
interrupted run can leave an incomplete output directory; never reuse it.
No source semantic verification or independent acceptance. No physical data.

Run from research/diy-ver-010a:
    python3 -m unittest -v

Nine wrapper tests authored, several mocked; not executed by author.
For the actual source-backed execution, from repository root:
    git fetch origin diy-d1-002 diy-s1-002
    git rev-parse HEAD
    git rev-parse HEAD^{tree}
    python3 research/diy-ver-010a/reproduce.py reproduce . /tmp/diy-ver010a-run1
    echo "Reproduction exit: $?"
    cat /tmp/diy-ver010a-run1/d1.log /tmp/diy-ver010a-run1/s1.log

Choose a fresh output path if it exists. The output directory must be outside
the repository. Expected status TEST_EXECUTION_PASS, exit 2, subject to actual
execution. The fixed D1/S1/VER Git objects must be available locally.
VER-009 test summary preserved in evidence/ver009-vps-001.json.
