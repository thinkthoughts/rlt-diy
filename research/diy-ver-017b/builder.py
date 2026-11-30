# Adversarial scenario builder for DIY-VER-012 integrate.py evaluate.
# Imports audited modules read-only from the pristine checkout; never writes inside it.
import atexit, json, os, shutil, subprocess, sys, tempfile
from pathlib import Path

# Configuration (defaults are the paths used in the original audit run).
REPO = Path(os.environ.get("AUDIT_REPO", "/home/claude/audit/src/repo"))
WORK = Path(os.environ.get("AUDIT_WORK", "/tmp"))
sys.path.insert(0, str(REPO / "research" / "diy-ver-012"))
import integrate as I
from integrate import review, axis_review as AR, profiles, lifecycle

PKG = WORK / "audit-010a/package"; CM = WORK / "audit-010a/commitment.json"
RUNS = {"DIY-D1-002": (WORK / "audit-d1-registration.json", WORK / "audit-d1-claim-run"),
        "DIY-S1-002": (WORK / "audit-s1-registration.json", WORK / "audit-s1-claim-run")}

def W(p, o):
    raw = review.canonical(o) + b"\n"; Path(p).write_bytes(raw); return raw

def keypair(d, name):
    k = d / (name + ".key"); p = d / (name + ".pem")
    review.openssl(["genpkey", "-algorithm", "ED25519", "-out", k])
    review.openssl(["pkey", "-in", k, "-pubout", "-out", p])
    return k, p, review.digest(review.public_der(p))

class Ctx: pass

def build(out, claim="DIY-D1-002", n_reviewers=2, quorum=2, category="software",
          reviews=(), after=(), operator_as_reviewer=None, author_keys="operator",
          hook_record=None, hook_events=None, hook_inputs=None, hook_policy=None,
          checkpoint_old_at=1, keys_dir=None, operator_id_only=None, operator_key_only=None, extra_required=(), defer_axis=None):
    """reviews: list of (reviewer_index, axis, decision[, supersede_index]); after: extra events
    as callables(ctx)->(kind,data). Returns ctx with argv for the evaluator."""
    out = Path(out); shutil.rmtree(out, ignore_errors=True); out.mkdir(parents=True)
    c = Ctx(); c.out = out; c.claim = claim
    regp, runp = RUNS[claim]; runp = Path(runp)
    rr = Path(regp).read_bytes(); reg = review.parse(rr)
    root = out / "inputs"; root.mkdir(); rv = root / "reviews"; rv.mkdir(); c.root = root; c.rv = rv
    er = (runp / "execution.json").read_bytes()
    logs = {n: (runp / n).read_bytes() for n in ("tests.stdout", "tests.stderr", "gate.stdout", "gate.stderr")}
    if hook_record: er, logs = hook_record(er, logs, c)
    (root / "registration.json").write_bytes(rr); (root / "execution.json").write_bytes(er)
    for n, b in logs.items(): (root / n).write_bytes(b)
    subject = reg["subject"]; stream = "adv-" + claim; c.subject = subject
    kd = Path(keys_dir or tempfile.mkdtemp(prefix="advkeys-")); c.kd = kd
    # Synthetic private keys are never kept: removed at interpreter exit.
    atexit.register(shutil.rmtree, kd, True)
    op, opub, ohash = keypair(kd, "operator"); c.ohash = ohash
    ob = {"schema_version": 1, "operator_id": "adv-operator", "run_id": "adv-run", "subject": subject,
          "claim_id": claim, "registration_sha256": review.digest(rr), "execution_sha256": review.digest(er)}
    W(kd / "ob.json", ob); I.sign_operator(kd / "ob.json", op, root / "operator.json")
    (root / "operator.pem").write_bytes(opub.read_bytes()); opraw = (root / "operator.json").read_bytes()
    rk = []
    for n in range(n_reviewers):
        if operator_as_reviewer == n or operator_key_only == n: rk.append((op, opub, ohash))
        else: rk.append(keypair(kd, "rev" + str(n)))
    c.rk = rk
    if author_keys == "operator": ak = [ohash]
    else: ak = [keypair(kd, "unrelated-author")[2]]
    roles = {"schema_version": 1, "stream_id": stream, "subject": subject, "author_keys": ak,
             "reviewers": {}, "quorum": {a: quorum for a in AR.AXES}}
    for n in range(n_reviewers):
        rid = "adv-operator" if operator_as_reviewer == n or operator_id_only == n else "adv-reviewer-" + str(n)
        roles["reviewers"]["auth-" + str(n)] = {"reviewer_id": rid, "key_sha256": rk[n][2], "axes": list(AR.AXES)}
    c.roles = roles
    rp = W(rv / "roles.json", roles); rh = review.digest(rp)
    app = {"schema_version": 1, "subject": subject, "category": category, "obligations": {}}
    for axis in AR.AXES:
        req = (axis in profiles.MINIMUM[category] or axis in extra_required) and axis != defer_axis
        app["obligations"][axis] = {"classification": "REQUIRED" if req else "DEFERRED", "rationale": "adversarial audit",
                                    "revisit_condition": None if req else "audit"}
    ap = W(rv / "applicability.json", app)
    evidence = {}
    for axis in AR.AXES:
        data = [rr, er, opraw] if axis == "software_execution" else [review.canonical({"axis": axis, "audit": True})]
        evidence[axis] = [review.digest(x) for x in data]
        for x in data: (rv / (review.digest(x) + ".evidence")).write_bytes(x)
    c.evidence = evidence
    events = []; c.events = events
    def add(kind, data):
        events.append({"sequence": len(events) + 1, "previous_sha256":
                       review.digest(review.canonical(events[-1])) if events else lifecycle.ZERO, "kind": kind, "data": data})
    c.add = add
    def history(prefix, evs):
        raw = review.canonical({"schema_version": 2, "stream_id": stream, "events": evs}) + b"\n"
        (out / (prefix + "-history.json")).write_bytes(raw)
        # Independent of replay() so malformed histories still reach the evaluator.
        head = review.digest(review.canonical(evs[-1])) if evs else lifecycle.ZERO
        cp = W(out / (prefix + "-checkpoint.json"), {"schema_version": 2, "stream_id": stream, "event_count": len(evs),
              "head_sha256": head, "history_sha256": review.digest(raw)})
        return raw, cp, review.digest(cp)
    c.history = history
    add("SET_SUBJECT", subject)
    for n in range(n_reviewers):
        add("AUTHORIZE", dict(roles["reviewers"]["auth-" + str(n)], authorization_id="auth-" + str(n), policy_sha256=rh))
    c.review_ids = []; c.envelopes = {}
    for idx, r in enumerate(reviews):
        n, axis, decision = r[:3]; sup = c.review_ids[r[3]] if len(r) > 3 else None
        aid = "auth-" + str(n); rid = "rev-" + str(idx)
        b = {"schema_version": 1, "stream_id": stream, "authorization_id": aid, "review_id": rid,
             "reviewer_id": roles["reviewers"][aid]["reviewer_id"], "subject": subject, "axis": axis, "decision": decision,
             "evidence_sha256": evidence[axis], "limitations": ["Adversarial audit synthetic key."]}
        W(kd / ("b" + str(idx) + ".json"), b)
        ep = kd / ("env" + str(idx) + ".json"); AR.sign(kd / ("b" + str(idx) + ".json"), rk[n][0], ep)
        stem = axis + "--" + aid
        shutil.copy(ep, rv / (stem + ".json")); (rv / (stem + ".pem")).write_bytes(rk[n][1].read_bytes())
        c.envelopes[idx] = (stem, ep.read_bytes())
        add("REGISTER_REVIEW", {"review_id": rid, "authorization_id": aid, "axis": axis, "subject": subject,
                                "envelope_sha256": review.digest(ep.read_bytes()), "supersedes": sup})
        c.review_ids.append(rid)
    for f in after:
        kind, data = f(c); add(kind, data)
    if hook_events: hook_events(c)
    old, oc, oa = history("old", events[:checkpoint_old_at])
    new, nc, na = history("new", events)
    c.old = (old, oc, oa); c.new = (new, nc, na)
    if hook_inputs: hook_inputs(c)
    axp = {"schema_version": 1, "stream_id": stream, "subject": subject, "old_checkpoint_sha256": oa,
           "new_checkpoint_sha256": na, "applicability_sha256": review.digest((rv / "applicability.json").read_bytes()),
           "role_policy_sha256": review.digest((rv / "roles.json").read_bytes()), "evidence": evidence}
    arraw = W(root / "axis-policy.json", axp)
    pol = {"schema_version": 1, "claim_id": claim, "package_anchor": reg["subject"]["artifact_anchor_sha256"],
           "registration_sha256": review.digest(rr), "execution_sha256": review.digest(er),
           "operator_id": ob["operator_id"], "operator_key_sha256": ohash, "run_id": ob["run_id"],
           "operator_envelope_sha256": review.digest(opraw), "axis_policy_sha256": review.digest(arraw), "checker_commit": "fb8910a334b1d4ef7da0202683def9a5f93e8ad3"}
    if hook_policy: pol = hook_policy(pol, c)
    praw = W(out / "policy.json", pol); c.anchor = review.digest(praw)
    c.argv = lambda anchor=None, oldt=None, newt=None, fresh="fresh": [
        str(REPO / "research/diy-ver-012/integrate.py"), "evaluate", str(REPO), str(PKG), str(CM), str(root),
        str(out / "policy.json"), anchor or c.anchor,
        str(out / ((oldt or "old") + "-history.json")), str(out / ((oldt or "old") + "-checkpoint.json")),
        review.digest((out / ((oldt or "old") + "-checkpoint.json")).read_bytes()),
        str(out / ((newt or "new") + "-history.json")), str(out / ((newt or "new") + "-checkpoint.json")), str(out / fresh)]
    return c

def evaluate(c, **kw):
    p = subprocess.run([sys.executable, "-I", "-B", *c.argv(**kw)], capture_output=True, timeout=300)
    try: r = json.loads(p.stdout)
    except ValueError: r = None
    return p.returncode, r, p.stderr.decode(errors="replace").strip().splitlines()[-1:] if p.stderr else []
