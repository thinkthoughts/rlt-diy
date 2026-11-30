# DIY-VER-015h — Supported execution entrypoint (migration candidate)

Use scripts/verify.py with python3 -I -S -B, full externally selected checkout commit, action, and new absolute output directory. Routes regression, claim and fixture to VER-015b, provenance to VER-015c. Validates boundary dependency bytes against pinned f8b63c6, uses fixed environment, checks checkout before/after, verifies exit 2 and boundary record digest, writes entrypoint.json. Historical files unchanged; direct historical invocations remain possible and unsupported for new evidence. This is an interface migration, not an enforcement mechanism or a repair of every legacy entrypoint. Claim registration and other legacy operations remain outside scope. Trusted host, entrypoint and external checkout pin required. Child-process limitations remain. No release authority.

Argument order after output:
- regression/provenance: none
- claim: PACKAGE COMMITMENT ANCHOR CLAIM_ID REGISTRATION REGISTRATION_SHA256
- fixture: PACKAGE COMMITMENT CLAIM_ID REGISTRATION EXECUTION_DIRECTORY

Stage A: python3 -B -m unittest discover -s research/diy-ver-015h -v (17 tests expected).
Stage B: python3 -I -S -B scripts/verify.py . EXPECTED_COMMIT provenance /tmp/diy-ver015h-provenance
Expected SUPPORTED_EXECUTION_MATCH, exit 2. Other routes require separate reproduction. No new execution claimed.

Stage B repair: outer Git commands retain their controlled Git environment; boundary Python children receive only PATH, LANG and LC_ALL. Previously the child rejected the outer launcher's GIT_ variables. The inner runner applies its own Git controls. Historical implementation bytes remain unchanged. Reported initial Stage A 14/14; Stage B rejected exit 1. Repaired tests and routes pending.
