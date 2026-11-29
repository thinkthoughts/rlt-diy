# F10: non-dict "baseline" in S1 gate output raises an exception outside main()'s catch list.
import sys; sys.dont_write_bytecode = True; sys.path.insert(0, sys.argv[1] + "/research/diy-ver-011b"); import claim
gate = (b'{"status":"SYNTHETIC_ACCOUNTING","acceptance":"PENDING","comparability_verified":false,'
        b'"physical_validation":false,"comparison":{"emissions_per_work":"STRICTLY_LOWER",'
        b'"energy_per_work":"STRICTLY_LOWER"},"baseline":1}')
try: claim.validate_gate(gate, "DIY-S1-002", 2); print("F10: NOT REPRODUCED (accepted)"); sys.exit(1)
except Exception as e:
    caught = isinstance(e, (ValueError, OSError, KeyError, TypeError, RecursionError))
    print("raised", type(e).__name__, "caught_by_main:", caught)
    print("F10: REPRODUCED" if not caught else "F10: NOT REPRODUCED"); sys.exit(0 if not caught else 1)
