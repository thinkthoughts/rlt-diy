# DIY-VER-017f — Cumulative evidence controls

Eleven historical records, 92 operator-reported component tests and 127 CLI controls (56 from 016 and 71 from 017). Check exact historical record digests, stage commit/tree identities, raw stdout/stderr digests and ordered case/exit/status inventories. Replay 122 cases through unchanged 017e applicable evaluator interfaces (fresh synthetic signatures); replay five F12 reproduction controls through unchanged 017c with the previously recorded expected digest. Each replay retains its stage-specific assertions. No changes to evaluator or historical files. Prior scenario replay, not exhaustive interaction coverage or execution authentication. No independent human acceptance, anchor trust, semantic/physical validation, freshness store or supported-interface migration. Release HOLD.

Stage A: python3 -B -m unittest discover -s research/diy-ver-017f -v (11 tests).
Stage B: python3 -I -S -B research/diy-ver-017f/run.py EXPECTED_COMMIT NEW_OUTPUT HISTORICAL_ROOT PACKAGE COMMITMENT D1_REG D1_EXEC S1_REG S1_EXEC
Expected CUMULATIVE_EVIDENCE_CONTROLS_MATCH, 11 records, 127 controls, exit 2. Historical root contains original control directories, not prior cumulative replays.

First replay attempt at d45c73a: 3/6 VER-016 controls passed; all integrated cases rejected schema mismatch (same stderr digest 07d1302692024c0e71c9f743875114fd4aa052a3fbb71f142db41c6fb842d638). The 016 and 016a adapters still imported the audit-era builder lacking mandatory checker_commit. Use the same 017e builder as the other evaluator replays. No verdict expectations or evaluator source changed. Preserve failed output and rerun with fresh directory. Added static adapter-selection regression test; actual CLI replay remains necessary.
