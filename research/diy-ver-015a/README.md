# DIY-VER-015a — CLI-level execution boundary controls

Unmerged candidate, based on Stage A 3e42ebbc4fb4b112773523f919b462a84da6920b. Preserves the audit
and the operator-reported Stage A reproduction. The controls adapt the four
original audit scenarios to the actual new launcher. They run in disposable
clones checked out at Stage A; the source repository is read only. CE-1 uses
the original sentinel modification, CE-2/3 use the preserved forge module,
and CE-4 uses the preserved sentinel module. CE-4 uses nonexistent package
paths deliberately: the intended preflight rejection must occur before any
claim processing. This is not a full positive claim run. The clean control
uses an unknown action to confirm that clean preflight reaches action
validation. The separate Stage B positive regression is already reported.

Expected exit 1 and exact reason for each inner CLI invocation; no output
directory, stdout verdict or sentinel may appear. The outer harness exits 2
on all five matching controls, 1 otherwise, 64 usage. Records stdout/stderr
bytes and digests. No release authority. This tests a bounded threat model,
not arbitrary operator control of the host. Historical entrypoints remain
unchanged; direct invocation still unsafe. No new mutation score claimed.
Original audit scripts remain untouched, and their full historical
reproduction is distinct from these adapted controls.

From a clean repository root:
    python3 -I -S -B research/diy-ver-015a/controls.py . /tmp/diy-ver015a-controls
    echo "Controls exit: $?"

Expected EXECUTION_BOUNDARY_CONTROLS_MATCH, 5/5, exit 2.
Use new output directory; partial output may remain on failure.
No author-side execution. Full positive claim/fixture isolation, test identity
binding, loaded-module provenance, migration and mutation retesting remain open.
