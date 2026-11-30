# DIY-VER-015d — RLT-MUT-001 component mutation baseline

Registers 56 single-line need(...) call sites at the beginning of a logical source line, in VER-015/isolate.py, VER-015b/isolate.py and VER-015c/provenance.py. Each mutation changes the first argument to True or original, short-circuiting the predicate. Inline calls after semicolons/if, explicit if/raise guards, driver code, other source and historical 98-guard population are excluded. Separate population, not comparable as a before/after score.

Reconstruct registered inventory from pinned Git objects and compare exactly. Materialize three component directories from pinned blobs into a disposable copy. Run unmutated 9, 3, 12-test baselines first; then mutate one guard and rerun its owning suite and, for 015b, dependent 015c suite. Restore original bytes in finally. Source checkout never mutated. DETECTED means assertion failure with exact run count and no test errors; SURVIVED means all selected tests pass; errors, timeouts and malformed summaries are INCONCLUSIVE, not detection. A survivor is not proof of a defect; it may be redundant or simply outside current component coverage. CLI controls and full regression not rerun per mutation at this stage. No claim of comprehensive mutation coverage. Eight harness tests authored, not executed by author.

From clean checkout:
    python3 -B -m unittest discover -s research/diy-ver-015d -v

Then with independently pinned checkout commit:
    python3 -I -S -B research/diy-ver-015d/mutate.py . EXPECTED_COMMIT /tmp/diy-ver015d-mutation

Expected complete accounting of 56 mutants, exit 2 if no inconclusive rows; exit 1 otherwise. Detection count unknown until execution. Acceptance PENDING; release authority false; HOLD remains.
