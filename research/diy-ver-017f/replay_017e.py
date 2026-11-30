"""Real signed synthetic scenarios, adapted from preserved audit builder."""
import sys
if not (sys.flags.isolated and sys.flags.no_site and sys.flags.dont_write_bytecode):
    print("REJECT: use -I -S -B",file=sys.stderr);sys.exit(1)
import os,json,hashlib,subprocess
from pathlib import Path
HERE=Path(__file__).resolve().parent
ROOT=HERE.parents[1]
TARGET=ROOT/"research/diy-ver-017e"
sys.path.insert(0,str(ROOT/"research/diy-ver-015b"))
import isolate as iso
def need(ok,msg):
    if not ok:raise ValueError(msg)
def sha(raw):return hashlib.sha256(raw).hexdigest()
def run(pin,out,pkg,cm,reg,execution):
    need(not any(k.startswith(("PYTHON","GIT_","LD_","DYLD_")) for k in os.environ),"unsafe inherited environment")
    need(out.is_absolute() and not out.exists() and not out.is_symlink() and ROOT not in out.resolve().parents,"invalid output")
    before=iso.checkout(ROOT,pin)
    os.environ["AUDIT_REPO"]=str(ROOT)
    sys.path.insert(0,str(TARGET))
    import builder as B
    B.PKG=pkg;B.CM=cm;B.RUNS["DIY-D1-002"]=(reg,execution)
    out.mkdir();rows=[]
    required=sorted(B.profiles.MINIMUM["software"])
    passes=[(n,a,"PASS") for a in required for n in (0,1)]
    cases=[("no-reviews",[],{},2,"PENDING_REQUIRED_QUORUMS",2,0,0,False,False),
           ("single-signer",[(0,a,"PASS") for a in required],{},2,"PENDING_REQUIRED_QUORUMS",2,1,1,False,False),
           ("original-A1-single-controller",passes,{},0,"REQUIRED_KEY_QUORUMS_RESOLVED",2,2,2,True,False),
           ("three-keys-single-controller",[(n,a,"PASS") for a in required for n in (0,1,2)],dict(n_reviewers=3,quorum=3),0,"REQUIRED_KEY_QUORUMS_RESOLVED",3,3,3,True,False),
           ("mixed-pending",[(0,a,"PASS") for a in required]+[(1,a,"PENDING") for a in required],{},2,"PENDING_REQUIRED_QUORUMS",2,2,1,False,False),
           ("quorum-with-dissent",passes+[(2,"software_execution","FAIL")],dict(n_reviewers=3),3,"BLOCKED_REPORTED_FAILURE",3,3,2,True,True)]
    for name,votes,kwargs,expected,status,registered,used,passing,quorum,dissent in cases:
        c=B.build(out/name,reviews=votes,**kwargs)
        try:
            ap=c.root/"axis-policy.json"
            argv=[str(c.rv),str(ap),sha(ap.read_bytes()),str(c.out/"old-history.json"),str(c.out/"old-checkpoint.json"),c.old[2],str(c.out/"new-history.json"),str(c.out/"new-checkpoint.json")]
            cp=B.review.parse(c.new[1]);rp=c.out/"trusted-reference.json"
            raw=B.W(rp,dict(schema_version=1,stream_id=cp["stream_id"],event_count=cp["event_count"],checkpoint_sha256=sha(c.new[1]),axis_policy_sha256=sha(ap.read_bytes())))
            integration=c.argv();integration[0]=str(TARGET/"integrate017e.py");integration.extend([str(rp),sha(raw),cp["stream_id"]])
            axis=[str(TARGET/"axis017e.py"),"evaluate",*argv,str(rp),sha(raw),cp["stream_id"]]
            for kind,cmd in [("axis",axis),("integrated",integration)]:
                p=subprocess.run([sys.executable,"-I","-S","-B",*cmd],cwd=ROOT,env={"PATH":"/usr/bin:/bin","LANG":"C.UTF-8","LC_ALL":"C.UTF-8"},capture_output=True,timeout=300)
                label=name+"-"+kind
                (out/(label+".stdout")).write_bytes(p.stdout);(out/(label+".stderr")).write_bytes(p.stderr)
                try:r=json.loads(p.stdout)
                except ValueError:r={}
                nested=r if kind=="axis" else r.get("reviews",{})
                ok=(p.returncode==expected and nested.get("status")==status and nested.get("acceptance")=="PENDING" and nested.get("release_authority") is False and r.get("acceptance")=="PENDING" and r.get("release_authority") is False)
                assessment=dict(scope="CRYPTOGRAPHIC_CREDENTIALS_ONLY",registered_reviewer_ids=registered,registered_reviewer_keys=registered,current_signing_credentials=used,current_pass_credentials=passing,required_key_quorums_met=quorum,reported_dissent_present=dissent,distinct_human_reviewers_verified=False,human_independence_verified=False,independent_judgment_verified=False,independent_acceptance_verified=False)
                ok=ok and nested.get("reviewer_credential_assessment")==assessment and r.get("reviewer_credential_assessment")==assessment and r.get("human_independence_verified") is False and nested.get("human_independence_verified") is False and nested.get("semantic_validity_verified") is False and nested.get("policy_evidence_integrity_verified") is True
                ok=ok and all(x["reported_evidence_status"]!="SCOPED_PASS" for x in nested.get("axis_vocabulary",{}).values())
                if kind=="integrated":ok=ok and r.get("operator_credential_separation_verified") is True and r.get("historical_checker_identity_verified") is True
                rows.append(dict(case=label,expected_exit=expected,actual_exit=p.returncode,expected_status=status,actual_status=nested.get("status"),passed=ok,stdout_sha256=sha(p.stdout),stderr_sha256=sha(p.stderr)))
                print(label+": "+("PASS" if ok else "FAIL"),file=sys.stderr,flush=True)
        finally:
            import shutil
            shutil.rmtree(c.kd,ignore_errors=True)
    need(before==iso.checkout(ROOT,pin),"checkout changed")
    result=dict(schema_version=1,evaluator="diy-ver-017e",status="CREDENTIAL_BOUNDARY_CONTROLS_MATCH" if all(x["passed"] for x in rows) else "CONTROLS_FAIL",checkout=pin,cases=rows,passed=sum(x["passed"] for x in rows),controls=len(rows),synthetic_keys=True,single_test_controller=True,acceptance="PENDING",release_authority=False)
    raw=(json.dumps(result,sort_keys=True,indent=2)+"\n").encode();(out/"controls.json").write_bytes(raw)
    return {k:result[k] for k in ("status","passed","controls","acceptance","release_authority")}|{"record_sha256":sha(raw)}
def main():
    if len(sys.argv)!=7:return 64
    try:
        r=run(sys.argv[1],*(Path(x).absolute() for x in sys.argv[2:]));print(json.dumps(r,sort_keys=True));return 2 if r["status"]=="CREDENTIAL_BOUNDARY_CONTROLS_MATCH" else 1
    except (ValueError,OSError,TypeError,KeyError,subprocess.SubprocessError) as e:
        print("REJECT: "+str(e),file=sys.stderr);return 1
if __name__=="__main__":sys.exit(main())
