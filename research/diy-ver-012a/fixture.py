"""Generate and run a synthetic trust fixture over actual pinned execution records."""
import json
import sys
import tempfile
from pathlib import Path
HERE=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(HERE/"diy-ver-012"))
import integrate as i
from integrate import review, claim, axis_review as ar, profiles, lifecycle

def write(path,obj):
    raw=review.canonical(obj)+b"\n"
    path.write_bytes(raw)
    return raw

def require(ok,msg):
    if not ok:raise ValueError(msg)

def keypair(root,name):
    key=root/(name+".key");pub=root/(name+".pem")
    review.openssl(["genpkey","-algorithm","ED25519","-out",key])
    review.openssl(["pkey","-in",key,"-pubout","-out",pub])
    return key,pub,review.digest(review.public_der(pub))

def fixture(repo,pkg,cm,claim_id,regpath,runpath,out):
    require(claim_id in claim.CLAIMS,"unknown claim")
    require(not out.exists() and not out.is_symlink(),"output exists")
    require(repo.resolve() not in (out.resolve(),*out.resolve().parents),"output inside repository")
    rr=i.read(regpath);reg=review.parse(rr)
    require(reg["claim_id"]==claim_id,"claim mismatch")
    er=i.read(runpath/"execution.json")
    e=i.checked_record(er,reg,rr,runpath)
    anchor=reg["subject"]["artifact_anchor_sha256"]
    claim.bind(repo,pkg,cm,anchor,claim_id,rr,review.digest(rr))
    out.mkdir();root=out/"inputs";root.mkdir();reviews=root/"reviews";reviews.mkdir()
    (root/"registration.json").write_bytes(rr);(root/"execution.json").write_bytes(er)
    for name in ("tests.stdout","tests.stderr","gate.stdout","gate.stderr"):
        (root/name).write_bytes(i.read(runpath/name))
    subject=reg["subject"];stream="synthetic-"+claim_id
    # No private key is written to the persistent fixture.
    with tempfile.TemporaryDirectory() as tmp:
        keys=Path(tmp)
        op,opub,ohash=keypair(keys,"operator")
        ob={"schema_version":1,"operator_id":"synthetic-operator","run_id":"synthetic-run",
            "subject":subject,"claim_id":claim_id,"registration_sha256":review.digest(rr),
            "execution_sha256":review.digest(er)}
        write(keys/"operator-body.json",ob)
        i.sign_operator(keys/"operator-body.json",op,root/"operator.json")
        (root/"operator.pem").write_bytes(opub.read_bytes())
        opraw=i.read(root/"operator.json")
        # Synthetic reviewer keys, not independent human judgments.
        roles={"schema_version":1,"stream_id":stream,"subject":subject,"author_keys":[ohash],
               "reviewers":{},"quorum":{a:2 for a in ar.AXES}}
        reviewer_keys={}
        for n in range(2):
            aid="synthetic-auth-"+str(n)
            k,p,h=keypair(keys,"reviewer"+str(n));reviewer_keys[aid]=(k,p)
            roles["reviewers"][aid]={"reviewer_id":"synthetic-reviewer-"+str(n),"key_sha256":h,
                                    "axes":list(ar.AXES)}
        rp=write(reviews/"roles.json",roles);rh=review.digest(rp)
        app={"schema_version":1,"subject":subject,"category":"software","obligations":{}}
        for axis in ar.AXES:
            req=axis in profiles.MINIMUM["software"]
            app["obligations"][axis]={"classification":"REQUIRED" if req else "DEFERRED",
                "rationale":"Synthetic software fixture; no scientific acceptance.",
                "revisit_condition":None if req else "Claim-specific obligation independently reviewed."}
        ap=write(reviews/"applicability.json",app)
        evidence={}
        for axis in ar.AXES:
            # Unreviewed axes have registered placeholders, not passing reports.
            data=[rr,er,opraw] if axis=="software_execution" else [
                review.canonical({"axis":axis,"status":"UNREVIEWED_SYNTHETIC_PLACEHOLDER"})]
            evidence[axis]=[review.digest(x) for x in data]
            for x in data:(reviews/(review.digest(x)+".evidence")).write_bytes(x)
        events=[]
        def add(kind,data):
            events.append({"sequence":len(events)+1,"previous_sha256":
                review.digest(review.canonical(events[-1])) if events else lifecycle.ZERO,
                "kind":kind,"data":data})
        def history(prefix):
            raw=write(out/(prefix+"-history.json"),{"schema_version":2,"stream_id":stream,"events":events})
            state=ar.replay(raw)
            cp=write(out/(prefix+"-checkpoint.json"),{"schema_version":2,"stream_id":stream,
                "event_count":state["event_count"],"head_sha256":state["head_sha256"],
                "history_sha256":review.digest(raw)})
            return raw,cp,review.digest(cp)
        add("SET_SUBJECT",subject);old,oc,oa=history("old")
        for aid,r in roles["reviewers"].items():
            add("AUTHORIZE",dict(r,authorization_id=aid,policy_sha256=rh))
            # PENDING is deliberate: fixture keys must not manufacture positive reviews.
            rid="synthetic-review-"+aid
            b={"schema_version":1,"stream_id":stream,"authorization_id":aid,"review_id":rid,
               "reviewer_id":r["reviewer_id"],"subject":subject,"axis":"software_execution",
               "decision":"PENDING","evidence_sha256":evidence["software_execution"],
               "limitations":["Synthetic fixture signature; no independent review or human attestation."]}
            bp=keys/(aid+".json");write(bp,b)
            stem="software_execution--"+aid;ep=reviews/(stem+".json")
            k,p=reviewer_keys[aid];ar.sign(bp,k,ep)
            (reviews/(stem+".pem")).write_bytes(p.read_bytes())
            add("REGISTER_REVIEW",{"review_id":rid,"authorization_id":aid,"axis":"software_execution",
                 "subject":subject,"envelope_sha256":review.digest(ep.read_bytes()),"supersedes":None})
        new,nc,na=history("new")
        arraw=write(root/"axis-policy.json",{"schema_version":1,"stream_id":stream,"subject":subject,
            "old_checkpoint_sha256":oa,"new_checkpoint_sha256":na,"applicability_sha256":review.digest(ap),
            "role_policy_sha256":rh,"evidence":evidence})
        p=write(out/"policy.json",{"schema_version":1,"claim_id":claim_id,"package_anchor":anchor,
            "registration_sha256":review.digest(rr),"execution_sha256":review.digest(er),
            "operator_id":ob["operator_id"],"operator_key_sha256":ohash,"run_id":ob["run_id"],
            "operator_envelope_sha256":review.digest(opraw),"axis_policy_sha256":review.digest(arraw)})
        result=i.evaluate(repo,pkg,cm,root,p,review.digest(p),old,oc,oa,new,nc,out/"fresh")
    require(result["status"]=="INTEGRATED_RESEARCH_REPRODUCTION_MATCH","integration result")
    require(result["reviews"]["status"]=="PENDING_REQUIRED_QUORUMS","synthetic reviews unexpectedly resolved")
    require(result["acceptance"]=="PENDING" and result["release_authority"] is False,"acceptance boundary")
    record={"schema_version":1,"kind":"synthetic_trust_fixture_real_source_reproduction",
            "claim_id":claim_id,"policy_sha256":review.digest(p),"old_checkpoint_sha256":oa,
            "new_checkpoint_sha256":na,"historical_execution_sha256":review.digest(er),
            "synthetic_keys":True,"independent_review":False,"result":result}
    raw=write(out/"result.json",record)
    return {"status":result["status"],"claim_id":claim_id,"result_sha256":review.digest(raw),
            "historical_execution_sha256":review.digest(er),"review_status":result["reviews"]["status"],
            "fresh_execution_sha256":result["fresh_execution"]["execution_sha256"],
            "acceptance":"PENDING","release_authority":False,"synthetic_keys":True}

def main(argv):
    if len(argv)!=8:
        print("usage: fixture.py REPO PACKAGE COMMITMENT CLAIM REGISTRATION HISTORICAL_RUN OUTPUT",file=sys.stderr)
        return 64
    try:
        repo,pkg,cm,c,reg,run,out=argv[1:]
        r=fixture(Path(repo).resolve(),Path(pkg),Path(cm),c,Path(reg),Path(run),Path(out).absolute())
        print(json.dumps(r,sort_keys=True));return 2
    except (ValueError,OSError,TypeError,KeyError,RecursionError,review.subprocess.SubprocessError) as e:
        print("REJECT: "+str(e),file=sys.stderr);return 1

if __name__=="__main__":sys.exit(main(sys.argv))
