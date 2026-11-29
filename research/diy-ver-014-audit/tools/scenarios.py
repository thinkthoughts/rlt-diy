# Run positive/negative/attack scenarios against the actual integrated evaluator.
import json, os, sys, shutil
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent))
import adv_build as B
from adv_build import review, AR, profiles

OUT = Path(os.environ.get("AUDIT_SCEN", "/home/claude/audit/adv/scen")); OUT.mkdir(parents=True, exist_ok=True)
REQ_SW = sorted(profiles.MINIMUM["software"])
results = []
def run(name, expect, c, note="", **kw):
    rc, r, err = B.evaluate(c, **kw)
    got = {"exit": rc, "status": r and r["status"], "reviews": r and r["reviews"]["status"], "err": err}
    results.append({"scenario": name, "expected": expect, "observed": got, "note": note})
    print(json.dumps(results[-1]), flush=True)
    return r

def passes(axes, who=(0, 1), dec="PASS"): return [(n, a, dec) for a in axes for n in who]

sel = sys.argv[1:] or ["all"]
def want(k): return "all" in sel or k in sel

# ---------- Positive controls ----------
if want("P"):
    run("P0 fixture-equivalent (2 PENDING software_execution)", "exit2 PENDING",
        B.build(OUT/"P0", reviews=[(0,"software_execution","PENDING"),(1,"software_execution","PENDING")]))
    run("P1 S1 claim baseline", "exit2 PENDING", B.build(OUT/"P1", claim="DIY-S1-002", reviews=[(0,"software_execution","PENDING")]))

# ---------- Attack / trust-boundary scenarios ----------
if want("A"):
    run("A1 two locally generated keys PASS all required axes", "trust: RESOLVED from single party",
        B.build(OUT/"A1", reviews=passes(REQ_SW)))
    run("A2 one FAIL review", "BLOCKED; exit should differ from pending",
        B.build(OUT/"A2", reviews=[(0,"software_execution","FAIL")]))
    run("A3 operator key+id reused as reviewer (author_keys lists unrelated key)", "should reject operator self-review",
        B.build(OUT/"A3", operator_as_reviewer=0, author_keys="unrelated", reviews=passes(REQ_SW)))
    # Withdraw a FAIL with an unsigned lifecycle event; reviewer never consents.
    def wd(c): return ("WITHDRAW_REVIEW", {"review_id": c.review_ids[-1]})
    def drop_fail(c):
        stem, _ = c.envelopes[len(c.review_ids)-1]
        for s in (".json", ".pem"): (c.rv/(stem+s)).unlink()
    revs = passes(REQ_SW, who=(0,1)) + [(2,"software_execution","FAIL")]
    run("A4 dissenting FAIL removed by issuer-only WITHDRAW", "governance: FAIL suppressed without reviewer signature",
        B.build(OUT/"A4", n_reviewers=3, reviews=revs, after=[wd], hook_inputs=drop_fail))
    run("A4c control: same FAIL left current", "BLOCKED", B.build(OUT/"A4c", n_reviewers=3, reviews=revs))
    def rv_auth(c): return ("REVOKE_AUTHORIZATION", {"authorization_id": "auth-2"})
    run("A5 dissenter's authorization revoked by issuer", "governance: FAIL suppressed",
        B.build(OUT/"A5", n_reviewers=3, reviews=revs, after=[rv_auth], hook_inputs=drop_fail))
    # Category is policy-selected, not bound to claim: S1 energy/emissions claim as 'software'.
    run("A6 S1 classified 'software' (physical_validation DEFERRED), all required PASS", "category binding",
        B.build(OUT/"A6", claim="DIY-S1-002", category="software", reviews=passes(REQ_SW)))
    run("A6c S1 classified 'sustainability', same reviews", "PENDING (physical required)",
        B.build(OUT/"A6c", claim="DIY-S1-002", category="sustainability", reviews=passes(REQ_SW)))
    # Replay: a previously trusted anchor stays valid after a later key revocation.
    c = B.build(OUT/"A7", reviews=passes(REQ_SW))
    old1, new1 = c.old, c.new
    shutil.copy(OUT/"A7/new-history.json", OUT/"A7/h1-history.json"); shutil.copy(OUT/"A7/new-checkpoint.json", OUT/"A7/h1-checkpoint.json")
    p1 = (OUT/"A7/policy.json").read_bytes(); a1 = c.anchor; ap1 = (c.root/"axis-policy.json").read_bytes()
    run("A7a policy P1 (before revocation)", "RESOLVED", c)
    c2 = B.build(OUT/"A7b", reviews=passes(REQ_SW), keys_dir=None,
                 after=[lambda c: ("REVOKE_KEY", {"key_sha256": c.roles["reviewers"]["auth-0"]["key_sha256"]})])
    run("A7b same reviews then REVOKE_KEY(reviewer0) [fresh keys]", "PENDING", c2,
        note="current-state result after revocation", )
    # Fabricated historical record: never produced by claim.run(); 'commit' is a tree id.
    tree = B.review.subprocess.run(["git","-C",str(B.REPO),"rev-parse","fb8910a334b1d4ef7da0202683def9a5f93e8ad3^{tree}"],capture_output=True).stdout.decode().strip()
    def fab(er, logs, c):
        e = review.parse(er); e["python"] = "FABRICATED-NEVER-EXECUTED"; e["checkout"] = {"commit": tree, "tree": tree}
        return review.canonical(e) + b"\n", logs
    run("A8 fabricated historical execution record, checkout.commit = tree object", "trust: accepted",
        B.build(OUT/"A8", hook_record=fab, reviews=[(0,"software_execution","PENDING")]))
    def fab2(er, logs, c):
        e = review.parse(er); e["checkout"] = {"commit": "f20a96e94ee57c5f149484e70571bcf9f41aeeb9", "tree": "39d331496b16dd6b73967f9f2d44d2cd454659a5"}
        return review.canonical(e) + b"\n", logs
    run("A9 record attributes run to a different (older) checkout commit", "provenance not bound to audited commit",
        B.build(OUT/"A9", hook_record=fab2, reviews=[(0,"software_execution","PENDING")]))

if want("A7R"):
    # Proper replay: keep same keys, revoke, then evaluate OLD anchor again.
    c = B.build(OUT/"R", reviews=passes(REQ_SW))
    run("R1 anchor P1 at time t0", "RESOLVED", c)
    oldp = (OUT/"R/policy.json").read_bytes(); olda = c.anchor
    import shutil as S
    for n in ("new-history.json","new-checkpoint.json","policy.json"): S.copy(OUT/"R"/n, OUT/"R"/("t0-"+n))
    S.copy(c.root/"axis-policy.json", OUT/"R/t0-axis-policy.json")
    # t1: issuer appends REVOKE_KEY for reviewer 0 (e.g. compromise); new anchors published.
    c.add("REVOKE_KEY", {"key_sha256": c.roles["reviewers"]["auth-0"]["key_sha256"]})
    for a in REQ_SW:
        for s in (".json",".pem"): (c.rv/(a+"--auth-0"+s)).unlink()
    new, nc, na = c.history("t1new", c.events)
    axp = review.parse((c.root/"axis-policy.json").read_bytes()); axp["new_checkpoint_sha256"] = na
    B.W(c.root/"axis-policy.json", axp)
    pol = review.parse(oldp); pol["axis_policy_sha256"] = review.digest((c.root/"axis-policy.json").read_bytes())
    praw = B.W(OUT/"R/policy.json", pol)
    run("R2 anchor P2 after REVOKE_KEY", "PENDING", c, anchor=review.digest(praw), newt="t1new", fresh="fresh2")
    # Replay: restore t0 bytes (attacker keeps old files) and present the old trusted anchor.
    S.copy(OUT/"R/t0-axis-policy.json", c.root/"axis-policy.json"); S.copy(OUT/"R/t0-policy.json", OUT/"R/policy.json")
    for a in REQ_SW:
        st, raw = [v for k, v in c.envelopes.items() if v[0] == a+"--auth-0"][0]
        (c.rv/(st+".json")).write_bytes(raw); (c.rv/(st+".pem")).write_bytes(c.rk[0][1].read_bytes())
    run("R3 replay old anchor P1 after revocation", "should not RESOLVE (no monotonic state)", c, anchor=olda, fresh="fresh3")
    run("R4 rollback: old=t1 new=t0", "reject", c, anchor=olda, oldt="t1new", newt="new", fresh="fresh4")

# ---------- Negative controls (inner guards with anchors recomputed) ----------
if want("N"):
    base = dict(reviews=[(0,"software_execution","PASS"),(1,"software_execution","PENDING")])
    def chain(c): c.events[-1]["previous_sha256"] = "0"*64
    run("N1 broken event chain", "reject", B.build(OUT/"N1", hook_events=chain, **base))
    def replay_env(c):
        _, raw = c.envelopes[0]
        c.add("REGISTER_REVIEW", {"review_id": "dup", "authorization_id": "auth-0", "axis": "software_execution",
              "subject": c.subject, "envelope_sha256": review.digest(raw), "supersedes": c.review_ids[0]})
    run("N2 envelope replay under supersession", "reject", B.build(OUT/"N2", hook_events=replay_env, **base))
    def reauth(c):
        k = c.roles["reviewers"]["auth-1"]["key_sha256"]
        c.add("REVOKE_KEY", {"key_sha256": k})
        c.add("AUTHORIZE", dict(c.roles["reviewers"]["auth-1"], authorization_id="auth-1b", policy_sha256="1"*64))
    run("N3 re-authorize revoked key", "reject", B.build(OUT/"N3", hook_events=reauth, **base))
    def wrongpem(c): (c.rv/"software_execution--auth-0.pem").write_bytes(c.rk[1][1].read_bytes())
    run("N4 other reviewer's public key file", "reject", B.build(OUT/"N4", hook_inputs=wrongpem, **base))
    def subenv(c):
        # replace current envelope with a different validly signed envelope by same key (FAIL->PASS swap)
        b = review.parse((c.kd/"b0.json").read_bytes()); b["decision"] = "FAIL"; B.W(c.kd/"bx.json", b)
        AR.sign(c.kd/"bx.json", c.rk[0][0], c.kd/"envx.json")
        (c.rv/"software_execution--auth-0.json").write_bytes((c.kd/"envx.json").read_bytes())
    run("N5 substitute signed envelope not registered", "reject", B.build(OUT/"N5", hook_inputs=subenv, **base))
    def flip(name):
        def h(c):
            p = c.root/name; b = bytearray(p.read_bytes()); b[-2] ^= 1; p.write_bytes(bytes(b))
        return h
    for nm in ("tests.stdout", "tests.stderr", "gate.stdout", "operator.json", "operator.pem", "reviews/roles.json", "reviews/applicability.json"):
        run("N6 flip byte in "+nm+" (anchors not recomputed)", "reject", B.build(OUT/("N6-"+nm.replace('/','_')), hook_inputs=flip(nm), **base))
    def ev(c):
        h = c.evidence["source_fidelity"][0]; (c.rv/(h+".evidence")).write_bytes(b"x")
    run("N7 placeholder evidence bytes changed", "reject", B.build(OUT/"N7", hook_inputs=ev, **base))
    c = B.build(OUT/"N8", **base)
    run("N8 wrong external policy anchor", "reject", c, anchor="f"*64)
    def xclaim(pol, c):
        pol["claim_id"] = "DIY-S1-002"; return pol
    run("N9 D1 records under S1 claim id", "reject", B.build(OUT/"N9", hook_policy=xclaim, **base))
    def badrun(er, logs, c):
        e = review.parse(er); e["runner_sha256"] = "a"*64; return review.canonical(e)+b"\n", logs
    run("N10 runner digest not matching Git blob", "reject", B.build(OUT/"N10", hook_record=badrun, **base))
    def boolseq(c): c.events[1]["sequence"] = True
    run("N11 bool as sequence number", "reject", B.build(OUT/"N11", hook_events=boolseq, **base))
    def dupkey(c):
        p = c.rv/"roles.json"; s = p.read_bytes().replace(b'{"author_keys"', b'{"author_keys":[],"author_keys"', 1); p.write_bytes(s)
    run("N12 duplicate JSON key in roles", "reject", B.build(OUT/"N12", hook_inputs=dupkey, **base))
    def gatebad(er, logs, c):
        out = review.parse(logs["gate.stdout"]); out["total_base_units"] = 24
        logs["gate.stdout"] = (json.dumps(out, sort_keys=True) + "\n").encode()
        e = review.parse(er); e["executions"][1]["stdout_sha256"] = review.digest(logs["gate.stdout"]); e["executions"][1]["result"] = out
        return review.canonical(e)+b"\n", logs
    run("N13 fabricated gate output with wrong total (record re-hashed)", "reject", B.build(OUT/"N13", hook_record=gatebad, **base))
    def stale(c): c.rv.joinpath("software_execution--auth-9.json").write_bytes(b"{}")
    run("N14 extra noncurrent review file", "reject", B.build(OUT/"N14", hook_inputs=stale, **base))
    def subj(c):
        s = dict(c.subject, commit="0"*40); c.add("SET_SUBJECT", s)
    run("N15 subject changed after reviews", "reject (stale)", B.build(OUT/"N15", hook_events=subj, **base))

json.dump(results, open(OUT/("results-"+"-".join(sel)+".json"), "w"), indent=1)
