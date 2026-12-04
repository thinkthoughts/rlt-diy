# DIY-S1-003 — Specification questions for review

Each question needs an author or reviewer decision before acceptance. Status of every item: OPEN.

**Q0. RLT-ASSESS-001 location.** The brief names RLT-ASSESS-001 as methodological guidance. No file or branch in thinkthoughts/rlt, rlt-diy, rlt-dsc or CurecoinSource mentions it (all remote branches grepped, 2026-12-03). This work followed the separation stated in the brief and in rlt-dsc `docs/VERIFICATION-POLICY.md`. Please pin the assessment so a reviewer can check conformance.

**Q1. Claim-layer wiring.** DIY-VER `011b/claim.py` pins `DIY-S1-002` at `5099cf7` with 12 tests and a fixture check. Should S1-003 enter the claim layer as a new obligation (`DIY-S1-003`, 37 tests) alongside 002, leaving every existing pin and gate intact? A boundary-pin move needs its own review (see DIY-VER-020b).

**Q2. Work-window rule.** S1-003 requires each work record to sit inside its run's contiguous energy window. Should it also require the energy window to equal the hull of the work windows (forbidding leading or trailing idle energy), or keep idle energy inside the boundary as DIY-S1-001 asks ("count … idle allocation within the declared boundary")? Current choice: keep idle energy.

**Q3. Curecoin / Folding@home work units.** What record carries an accepted work unit at source: F@H work-unit result, project/WU/clone/gen tuple, stats-server credit line, or Curecoin distribution entry? DIY-S1-001 warns that points vary by project; the `unit` field currently checks label equality only. A stratification rule (per project or workload class) needs specification.

**Q4. Meter identity.** The cross-run overlap check keys on the `meter` label. An independent meter registry (serial, calibration certificate, owner, location granularity) would let one physical meter carry one identity. Who maintains it, and what consent and privacy terms apply to participant hardware?

**Q5. Digest semantics.** Which bytes does each `digest` name (raw meter export, signed capture, stats-server response)? A later stage could stage those bytes and recompute digests; that step moves link 3 from structural to evidenced.

**Q6. Carbon-intensity methods.** Allowed set: `location_based_average`, `location_based_marginal`, `market_based`. Should residual-mix or hourly-matched certificates enter as distinct methods? Should market-based results be reported only alongside a location-based result for the same window (dual reporting)?

**Q7. Physical evidence class.** A future `measured` class needs: capture chain, calibration, sampling interval, clock synchronisation, uncertainty model, independent operator, consent. Which of these are mandatory for an S1-02 SCOPED_PASS?

**Q8. Identifier alphabet.** S1-003 widens identifiers to include `.` (for versioned labels). Confirm or revert.
