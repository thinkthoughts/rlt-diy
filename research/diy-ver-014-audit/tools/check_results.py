# Compare a rerun (run-all.sh WORK) with outcomes observed in the original DIY-VER-014 audit.
import json, sys
from pathlib import Path
W = Path(sys.argv[1]); E = json.load(open(Path(__file__).with_name("expected_results.json")))
bad = 0
def ok(c, m):
    global bad
    print(("OK    " if c else "DIFF  ") + m); bad += (not c)
got = {}
for f in ("scenarios-P-A.jsonl", "scenarios-A7R-N.jsonl"):
    for l in open(W / f):
        try: r = json.loads(l)
        except ValueError: continue
        got.setdefault(r["scenario"], []).append(r["observed"])
seen = {}
for e in E["scenarios"]:
    i = seen.get(e["scenario"], 0); seen[e["scenario"]] = i + 1
    g = got.get(e["scenario"], [None] * (i + 1))[i] if len(got.get(e["scenario"], [])) > i else None
    if g is None: ok(False, e["scenario"] + ": missing"); continue
    err = (g["err"][0] if g["err"] else "").split("/tmp")[0][:60]
    same = (g["exit"], g["status"], g["reviews"]) == (e["exit"], e["status"], e["reviews"]) and err.startswith(e["err_prefix"][:40])
    ok(same, "%s: exit=%s reviews=%s %s" % (e["scenario"], g["exit"], g["reviews"], err))
surv = sorted([json.loads(l)["file"], json.loads(l)["line"]] for l in open(W / "mutants.jsonl"))
ok(surv == E["mutation"]["survivors"], "mutation owning-suite survivors: %d (expected %d)" % (len(surv), len(E["mutation"]["survivors"])))
m2 = json.loads(open(W / "mutants2.txt").readline())
ok(m2["survive_all_dependent_suites"] == 75 and m2["total_guards"] == E["mutation"]["total_guards"], "mutation dependent-suite survivors: %s" % m2["survive_all_dependent_suites"])
for ce in ("ce1-skip-worktree", "ce2-ignored-shadow", "ce3-pythonpath", "ce4-untracked-claim"):
    ok(": REPRODUCED" in open(W / (ce + ".log")).read(), ce)
ok("F10: REPRODUCED" in open(W / "f10.log").read(), "f10-validate-gate")
ok("BASELINE_REPRODUCTION_OK" in open(W / "reproduce.log").read(), "baseline reproduction")
ok(open(W / "frozen-checkout-after.log").read().strip() == "frozen_checkout_entries_after=0 flagged_index_entries_after=0", "frozen checkout unchanged after full run")
print("AUDIT_REPRODUCTION_MATCH" if not bad else "AUDIT_REPRODUCTION_DIFFERS (%d)" % bad); sys.exit(1 if bad else 0)
