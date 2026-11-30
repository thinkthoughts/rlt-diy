# DIY-VER-016 — F3 decision exit separation

Original F3: both axis_review.py and integrate.py returned exit 2 for BLOCKED_REPORTED_FAILURE and pending. Preserve historical files; candidate copies axis016.py and integrate016.py introduce a shared fail-closed decision exit contract. Integrated evaluator derives exit from nested axis decision and checks outer status correspondence.

| Exit | Meaning |
|---|---|
| 0 | Required key quorums resolved (scoped decision only; no release) |
| 1 | Rejected input or invalid decision |
| 2 | Pending decision or successful signing operation |
| 3 | Blocked by reported failure |
| 64 | Usage error |

Exit 0 is not acceptance. All evaluated results retain acceptance PENDING and release_authority false. Consumers must distinguish evaluation from signing and must not use shell success as release authorization. Historical CLIs still return legacy codes and are not migrated by this patch. This candidate is not integrated into the VER-015h supported execution interface; that interface continues frozen research replay. F4–F7 remain open, including unsigned retirement, self-review, category binding and freshness. F1/F11 execution limitations also remain; use a trusted clean checkout and isolated interpreter. No new operator authentication or release authority.

Stage A: python3 -B -m unittest discover -s research/diy-ver-016 -v (12 tests expected).
Stage B: controls.py EXPECTED_COMMIT NEW_OUTPUT PACKAGE COMMITMENT REGISTRATION EXECUTION_DIRECTORY with python3 -I -S -B. Adapts original audit builder for real synthetic Ed25519 reviews, calls both candidate CLIs for pending, blocked, resolved. Uses historical D1 execution evidence and fresh execution. Six controls expected; synthetic PASS votes are not actual independent approval. Private synthetic keys removed after use. No live release. 
