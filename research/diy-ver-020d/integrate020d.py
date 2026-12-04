"""DIY-VER-020d successor of integrate017e: identical except it evaluates reviews with axis020d (SPEC.md R11)."""
import sys
if __name__=="__main__" and not (sys.flags.isolated and sys.flags.no_site and sys.flags.dont_write_bytecode):
    print("REJECT: use -I -S -B",file=sys.stderr);sys.exit(1)
import json
import tempfile
from pathlib import Path
HERE=Path(__file__).resolve().parents[1]
for n in ("005","007","010c","011a","011b"):
    sys.path.insert(0,str(HERE/("diy-ver-"+n)))
import review
import lifecycle
import profile_check as profiles
import claim
sys.path.insert(0,str(HERE/"diy-ver-017e"))
sys.path.insert(0,str(Path(__file__).resolve().parent))
import axis020d as axis_review
import claim017b as candidate_claim
import provenance017
import decision

DOMAIN=b"DIY-VER-012/operator-attestation/v1\x00"

def require(ok,msg):
    if not ok:raise ValueError(msg)

def digest(raw):return review.digest(raw)
def read(p):return lifecycle.read(Path(p))
def exact(a,b):return review.canonical(a)==review.canonical(b)

def operator_body(raw):
    b=review.obj(review.parse(raw),("schema_version","operator_id","subject","claim_id",
                 "registration_sha256","execution_sha256","run_id"))
    require(type(b["schema_version"]) is int and b["schema_version"]==1,"operator version")
    require(lifecycle.ident(b["operator_id"]) and lifecycle.ident(b["run_id"]),"operator identity")
    lifecycle.subject(b["subject"])
    require(type(b["claim_id"]) is str and b["claim_id"] in claim.CLAIMS,"claim identity")
    require(all(review.hex64(b[k]) for k in ("registration_sha256","execution_sha256")),"record digest")
    return b

def sign_operator(body_path,key,out):
    b=operator_body(read(body_path))
    with tempfile.TemporaryDirectory() as t:
        m=Path(t)/"message";s=Path(t)/"sig"
        m.write_bytes(DOMAIN+review.canonical(b))
        review.openssl(["pkeyutl","-sign","-rawin","-inkey",key,"-in",m,"-out",s])
        sig=s.read_bytes();require(len(sig)==64,"signature length")
        with Path(out).open("xb") as f:f.write(review.canonical({"body":b,"signature_hex":sig.hex()})+b"\n")

def verify_operator(raw,key,key_digest,expected):
    e=review.obj(review.parse(raw),("body","signature_hex"))
    b=operator_body(review.canonical(e["body"]))
    require(exact(b,expected),"operator attestation identity mismatch")
    s=e["signature_hex"]
    require(type(s) is str and len(s)==128 and all(c in "0123456789abcdef" for c in s),"signature syntax")
    with tempfile.TemporaryDirectory() as t:
        p=Path(t)/"key";m=Path(t)/"message";sig=Path(t)/"sig"
        p.write_bytes(key);m.write_bytes(DOMAIN+review.canonical(b));sig.write_bytes(bytes.fromhex(s))
        require(digest(review.public_der(p))==key_digest,"operator key mismatch")
        review.openssl(["pkeyutl","-verify","-rawin","-pubin","-inkey",p,"-in",m,"-sigfile",sig])
    return b

def checked_record(raw,reg,regraw,root):
    e=review.obj(review.parse(raw),("schema_version","kind","registration_sha256","claim_id","subject",
        "checkout","python","runner_sha256","executions","status","acceptance","release_authority",
        "operator_authenticated","semantic_validity_verified"))
    require(type(e["schema_version"]) is int and e["schema_version"]==1 and
        e["kind"]=="local_claim_execution" and e["status"]=="PINNED_CLAIM_EXECUTION_MATCH" and
        e["acceptance"]=="PENDING" and e["release_authority"] is False and
        e["operator_authenticated"] is False and e["semantic_validity_verified"] is False,"record status")
    require(e["registration_sha256"]==digest(regraw) and e["claim_id"]==reg["claim_id"] and
        exact(e["subject"],reg["subject"]),"record/registration identity")
    c=claim.CLAIMS[reg["claim_id"]]
    checkout=review.obj(e["checkout"],("commit","tree"))
    require(all(type(x) is str and len(x)==40 and all(k in "0123456789abcdef" for k in x)
                for x in checkout.values()),"checkout syntax")
    require(type(e["python"]) is str and e["python"] and review.hex64(e["runner_sha256"]),"runtime record")
    rows=e["executions"]
    require(type(rows) is list and len(rows)==2,"execution inventory")
    for stage,row in zip(("tests","gate"),rows):
        review.obj(row,("stage","argv","returncode","stdout_sha256","stderr_sha256","result"))
        require(row["stage"]==stage,"stage order")
        argv=row["argv"]
        require(type(argv) is list and argv and type(argv[0]) is str and argv[0].startswith("/"),"argv syntax")
        tail=["-I","-c",claim.TEST_DRIVER] if stage=="tests" else ["-I","verify.py",*c["args"]]
        require(argv[1:]==tail,"command mismatch")
        out=read(root/(stage+".stdout"));err=read(root/(stage+".stderr"))
        require(digest(out)==row["stdout_sha256"] and digest(err)==row["stderr_sha256"],"log digest mismatch")
        result=claim.validate_test_summary(out,c["tests"],row["returncode"]) if stage=="tests" else candidate_claim.validate_gate(out,reg["claim_id"],row["returncode"])
        require(exact(result,row["result"]),"record result mismatch")
    return e

def evaluate(repo,pkg,commitment,root,policy_raw,anchor,oh,oc,oa,nh,nc,fresh_out,latest):
    require(review.hex64(anchor) and digest(policy_raw)==anchor,"integration policy anchor")
    p=review.obj(review.parse(policy_raw),("schema_version","claim_id","package_anchor",
         "registration_sha256","execution_sha256","operator_id","operator_key_sha256",
         "run_id","operator_envelope_sha256","axis_policy_sha256","checker_commit"))
    require(type(p["schema_version"]) is int and p["schema_version"]==1,"integration version")
    require(all(review.hex64(p[k]) for k in ("package_anchor","registration_sha256","execution_sha256",
        "operator_key_sha256","operator_envelope_sha256","axis_policy_sha256")),"policy digests")
    root=Path(root);require(root.is_dir() and not root.is_symlink(),"input root")
    rr=read(root/"registration.json");er=read(root/"execution.json")
    require(digest(er)==p["execution_sha256"],"execution anchor")
    reg=claim.bind(repo,pkg,commitment,p["package_anchor"],p["claim_id"],rr,p["registration_sha256"])
    e=checked_record(er,reg,rr,root)
    provenance017.check(repo,e["checkout"],p["checker_commit"])
    # Check recorded checker source against Git, not just a supplied digest.
    expected_runner=claim.reproduce.pack.blob(repo,e["checkout"]["commit"],"research/diy-ver-011b/claim.py")
    require(digest(expected_runner)==e["runner_sha256"] and
            claim.reproduce.git(repo,"rev-parse",e["checkout"]["commit"]+"^{tree}").decode().strip()==e["checkout"]["tree"],"recorded checker identity")
    opraw=read(root/"operator.json")
    require(digest(opraw)==p["operator_envelope_sha256"],"operator envelope anchor")
    expected={"schema_version":1,"operator_id":p["operator_id"],"run_id":p["run_id"],
              "subject":reg["subject"],"claim_id":p["claim_id"],"registration_sha256":digest(rr),"execution_sha256":digest(er)}
    verify_operator(opraw,read(root/"operator.pem"),p["operator_key_sha256"],expected)
    ar=read(root/"axis-policy.json")
    require(digest(ar)==p["axis_policy_sha256"],"axis policy anchor")
    ap=review.parse(ar)
    require(exact(ap["subject"],reg["subject"]),"axis subject mismatch")
    require(set(ap["evidence"]["software_execution"])=={digest(rr),digest(er),digest(opraw)},
            "software execution evidence must bind registration, record and attestation")
    # Independently rerun pinned fixture, rather than accepting a signature as execution proof.
    environment=profiles.preflight()
    fresh=candidate_claim.run(repo,pkg,commitment,p["package_anchor"],p["claim_id"],rr,p["registration_sha256"],fresh_out)
    require(fresh["status"]=="PINNED_CLAIM_EXECUTION_MATCH","fresh run mismatch")
    # Read review data from a separate directory; exclude operator PEM from review inventory.
    axis=axis_review.evaluate(root/"reviews",ar,p["axis_policy_sha256"],oh,oc,oa,nh,nc,operator={"operator_id":p["operator_id"],"key_sha256":p["operator_key_sha256"]},claim_id=reg["claim_id"],latest=latest)
    require(exact(axis["subject"],reg["subject"]),"review result subject")
    return {"status":"BLOCKED_REPORTED_FAILURE" if axis["status"]=="BLOCKED_REPORTED_FAILURE" else
            "INTEGRATED_RESEARCH_REPRODUCTION_MATCH","claim_id":p["claim_id"],"subject":reg["subject"],
            "claim_category_binding_verified":axis["claim_category_binding_verified"],"category":axis["category"],"operator_key_signature_verified":True,"operator_credential_separation_verified":axis["operator_credential_separation_verified"],"historical_execution_authenticity_verified":False,"historical_checker_identity_verified":True,"historical_checker_commit":p["checker_commit"],
            "reviewer_credential_assessment":axis["reviewer_credential_assessment"],"vocabulary_version":axis["vocabulary_version"],"axis_vocabulary":axis["axis_vocabulary"],"policy_evidence_integrity_verified":axis["policy_evidence_integrity_verified"],"policy_evidence_inventory":axis["policy_evidence_inventory"],"fresh_execution":fresh,"environment":environment,"reviews":axis,
            "acceptance":"PENDING","release_authority":False,"semantic_validity_verified":False,
            "human_independence_verified":False,"checkpoint_freshness_verified":False,"trusted_current_reference_match":axis["trusted_current_reference_match"],"trusted_current_reference":axis["trusted_current_reference"]}

def main(argv):
    try:
        if len(argv)==5 and argv[1]=="sign":
            sign_operator(*map(Path,argv[2:]));r={"status":"OPERATOR_ATTESTATION_CREATED","acceptance":"PENDING"}
        elif len(argv)==17 and argv[1]=="evaluate":
            repo,pkg,cm,root,pol,anchor,oh,oc,oa,nh,nc,out,latest_path,latest_anchor,latest_stream=argv[2:]
            from freshness import load
            latest=load(read(latest_path),latest_anchor,latest_stream)
            r=evaluate(Path(repo),Path(pkg),Path(cm),Path(root),read(pol),anchor,read(oh),read(oc),oa,read(nh),read(nc),Path(out),latest)
        else:
            print("usage: integrate.py sign BODY KEY OUTPUT | evaluate REPO PACKAGE COMMITMENT INPUTS POLICY ANCHOR OLD_HISTORY OLD_CHECKPOINT OLD_ANCHOR NEW_HISTORY NEW_CHECKPOINT FRESH_OUTPUT TRUSTED_REFERENCE TRUSTED_REFERENCE_SHA256 TRUSTED_STREAM",file=sys.stderr);return 64
        code=decision.signing_exit(r,"OPERATOR_ATTESTATION_CREATED") if argv[1]=="sign" else decision.integration_exit(r)
        print(json.dumps(r,sort_keys=True));return code
    except (ValueError,OSError,TypeError,KeyError,RecursionError,review.subprocess.SubprocessError) as e:
        print("REJECT: "+str(e),file=sys.stderr);return 1

if __name__=="__main__":sys.exit(main(sys.argv))
