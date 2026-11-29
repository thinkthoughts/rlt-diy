# Independent adversarial audit assignment — DIY-VER-013

Review the exact candidate commit/tree supplied by the requester, not a moving
branch. Read-only first; do not merge or change prior evidence. Reproduce all 18
suites and both integrated fixtures from pinned D1/S1 artifacts; report commands,
environment, exact checkout, results and log digests. If raw historical evidence
is unavailable, reproduce fresh records and label them distinct from VPS records.
Check that the candidate baseline and test inventory are complete, source pins
cannot be substituted, dirty/untracked/ignored files and import shadowing cannot
silently alter execution, and failure/skip/timeout/exception paths fail closed.
Challenge JSON type/duplicate key handling, signature domains/key substitution,
operator/reviewer role separation, record and log correspondence, current review
inventory, revocation/supersession, checkpoint extension and external anchor
assumptions, all ten applicability axes, quorum and decision handling.
Try tampering with each cross-layer digest and replaying old checkpoints,
swapping claim identities and fabricating execution records. Test both positive
and negative controls, including actual evaluator paths, not merely mocks.
Separate local synthetic trust from real independent authorization. Identify
any false claim of semantic validity, physical verification or release authority.
Report each finding with severity, exact source location, minimal reproduction,
observed result, expected result, recommended repair and regression test.
State explicitly which checks were not run, and recommend merge or hold for
research-infrastructure release only. No claim of scientific acceptance.
