"""Consolidated pending-only verifier; fixed source-backed research profile."""
import json
import sys
from pathlib import Path

HERE=Path(__file__).resolve().parents[1]
for n in ("005","007","010a","010b","010c"):
    sys.path.insert(0,str(HERE/("diy-ver-"+n)))
import review
import lifecycle
import reproduce
import trust
import profile_check as profiles

# Explicit coverage map. Axes with no existing signed-review scope remain pending.
COVERAGE={"artifact_integrity":("source_fidelity",),
          "statement_fidelity":("statement_identity",),
          "software_execution":("software_execution",),
          "implementation_correspondence":("implementation_correspondence",),
          "physical_validation":("physical_validation",)}
LIMIT=2_000_000

def require(ok,msg):
    if not ok:
        raise ValueError(msg)

def read(p):
    return lifecycle.read(Path(p))

def anchored(path,digest):
    raw=read(path)
    require(review.hex64(digest) and review.digest(raw)==digest,"anchor mismatch")
    return raw

def consolidate(repo,package,commitment,inputs,policy_path,anchor,old_history,old_checkpoint,old_anchor):
    # All supplied paths are local; stable trusted filesystem assumed.
    p=review.obj(review.parse(anchored(policy_path,anchor)),
        ("schema_version","subject","stream_id","old_checkpoint_sha256","new_checkpoint_sha256",
         "applicability_sha256","quorum_policy_sha256","evidence"))
    require(type(p["schema_version"]) is int and p["schema_version"]==1,"policy version")
    subject=lifecycle.subject(p["subject"])
    require(p["old_checkpoint_sha256"]==old_anchor,"trusted previous checkpoint mismatch")
    require(lifecycle.ident(p["stream_id"]),"stream identity")
    for k in ("old_checkpoint_sha256","new_checkpoint_sha256","applicability_sha256","quorum_policy_sha256"):
        require(review.hex64(p[k]),"policy digest syntax")
    evidence=review.obj(p["evidence"],lifecycle.SCOPES)
    for scope,refs in evidence.items():
        require(type(refs) is list and refs and len(refs)<=100 and
                all(review.hex64(h) for h in refs) and len(set(refs))==len(refs),"evidence inventory")
    root=Path(inputs)
    require(root.is_dir() and not root.is_symlink(),"input directory")
    def local(name):
        return root/name
    # Snapshots ensure all cross-layer control checks use identical bytes.
    import tempfile
    with tempfile.TemporaryDirectory() as tmp:
        dst=Path(tmp)
        for name in ("history.json","checkpoint.json","applicability.json","quorum.json"):
            (dst/name).write_bytes(read(local(name)))
        history=dst/"history.json"; checkpoint=dst/"checkpoint.json"
        ext=trust.extension(Path(old_history),Path(old_checkpoint),old_anchor,
                            history,checkpoint,p["new_checkpoint_sha256"])
        life=lifecycle.verify(history,checkpoint,p["new_checkpoint_sha256"])
        require(life["stream_id"]==p["stream_id"] and life["current_subject"]==subject,
                "lifecycle identity mismatch")
        app=profiles.applicability(read(dst/"applicability.json"),p["applicability_sha256"])
        require(app["subject"]==subject,"applicability subject mismatch")
        qp=trust.policy(anchored(dst/"quorum.json",p["quorum_policy_sha256"]))
        require(qp["subject"]==subject and qp["stream_id"]==p["stream_id"],"quorum identity mismatch")
        # VER-007 has one current review per scope. No unsafe reinterpretation as multi-vote lifecycle.
        require(all(n==1 for n in qp["quorum"].values()),"multi-review lifecycle not implemented")
        h=lifecycle.parse(read(history))
        auth={e["data"]["authorization_id"]:e["data"] for e in h["events"] if e["kind"]=="AUTHORIZE"}
        active=life["current_review_references"]
        votes=[]
        axis_results={a:"PENDING" for a in app["required_axes"]}
        failures=[]
        for scope in sorted(lifecycle.SCOPES):
            ep=local(scope+".bound.json"); kp=local(scope+".public.pem")
            if scope not in active:
                require(not ep.exists() and not ep.is_symlink() and not kp.exists() and not kp.is_symlink(),
                        "noncurrent review supplied")
                continue
            raw=read(ep); key=read(kp)
            rid=active[scope]; entry=life["review_history"][rid]
            require(review.digest(raw)==entry["envelope_sha256"],"envelope identity mismatch")
            x=trust.verify_bound(raw,key,qp); r=x["review"]; aid=x["authorization_id"]
            require(r["review_id"]==rid and r["scope"]==scope and aid==entry["authorization_id"],
                    "review lifecycle mismatch")
            require(aid in life["active_authorizations"],"inactive authorization")
            a=auth[aid]; q=qp["reviewers"][aid]
            require(a["reviewer_id"]==q["reviewer_id"] and a["public_key_sha256"]==q["key_sha256"] and
                    a["policy_sha256"]==p["quorum_policy_sha256"] and scope in a["scopes"],
                    "authorization policy mismatch")
            require(set(r["evidence_sha256"])==set(evidence[scope]),"evidence inventory mismatch")
            for digest in evidence[scope]:
                require(review.digest(read(local(digest+".evidence")))==digest,"evidence digest mismatch")
            ep2=dst/(scope+".bound.json"); kp2=dst/(scope+".public.pem")
            ep2.write_bytes(raw);kp2.write_bytes(key);votes.append((ep2,kp2))
            if r["decision"]=="FAIL": failures.append(scope)
            for axis in COVERAGE[scope]:
                if axis in axis_results:
                    axis_results[axis]="REPORTED_"+r["decision"]+"_RESOLVED"
        quorum=trust.evaluate(dst/"quorum.json",p["quorum_policy_sha256"],votes)
        source=reproduce.source_check(Path(repo),Path(package),Path(commitment),subject["artifact_anchor_sha256"])
        env=profiles.preflight()
        # A source blob match is a separate fact, not a substitute for required scoped review.
        # No mapping for analytical proof, Lean/RLT, external observation or independent review.
        status="BLOCKED_REPORTED_FAILURE" if failures else "PENDING_UNSATISFIED_AXES"
        return {"status":status,"subject":subject,"applicability":app,"axes":axis_results,
                "quorum":quorum["status"],"extension":ext["status"],"source":source,
                "environment":env,"resolved_failure_scopes":failures,
                "checkpoint_freshness_verified":False,"semantic_validity_verified":False,
                "human_independence_verified":False,"acceptance":"PENDING","release_authority":False}

def main(argv):
    if len(argv)!=10:
        print("usage: consolidate.py REPO PACKAGE COMMITMENT INPUTS POLICY POLICY_SHA256 OLD_HISTORY OLD_CHECKPOINT OLD_CHECKPOINT_SHA256",file=sys.stderr)
        return 64
    try:
        repo,pkg,cm,inp,pol,anchor,oh,oc,oa=argv[1:]
        r=consolidate(Path(repo),Path(pkg),Path(cm),Path(inp),Path(pol),anchor,Path(oh),Path(oc),oa)
        print(json.dumps(r,sort_keys=True));return 2
    except (ValueError,OSError,KeyError,TypeError,RecursionError,review.subprocess.SubprocessError) as e:
        print("REJECT: "+str(e),file=sys.stderr);return 1

if __name__=="__main__":
    sys.exit(main(sys.argv))
