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
    pending=[(0,"software_execution","PENDING")]
    passes=[(n,a,"PASS") for a in sorted(B.profiles.MINIMUM["software"]) for n in (0,1)]
    def inapp(c):
        p=c.rv/"applicability.json";x=B.review.parse(p.read_bytes())
        x["obligations"]["physical_validation"]["classification"]="INAPPLICABLE"
        x["obligations"]["physical_validation"]["revisit_condition"]=None
        B.W(p,x)
    def withdraw(c):return ("WITHDRAW_REVIEW",{"review_id":c.review_ids[-1]})
    def archive(c):
        idx=len(c.review_ids)-1;stem,raw=c.envelopes[idx];rid=c.review_ids[idx]
        (c.rv/("history--"+rid+".json")).write_bytes(raw)
        (c.rv/("history--"+rid+".pem")).write_bytes(c.rk[2][1].read_bytes())
        for ext in (".json",".pem"):(c.rv/(stem+ext)).unlink()
    votes=passes+[(2,"software_execution","FAIL")]
    cases=[("no-reviews",[],{},2,"PENDING_REQUIRED_QUORUMS","PENDING",False,"DEFERRED"),
           ("pending",pending,{},2,"PENDING_REQUIRED_QUORUMS","PENDING",False,"DEFERRED"),
           ("partial-pass",[(0,"software_execution","PASS")],{},2,"PENDING_REQUIRED_QUORUMS","REPORTED_PASS",False,"DEFERRED"),
           ("resolved",passes,{},0,"REQUIRED_KEY_QUORUMS_RESOLVED","REPORTED_PASS",True,"DEFERRED"),
           ("reported-fail",votes,dict(n_reviewers=3),3,"BLOCKED_REPORTED_FAILURE","FAIL",True,"DEFERRED"),
           ("retained-fail",votes,dict(n_reviewers=3,after=(withdraw,),hook_inputs=archive),3,"BLOCKED_REPORTED_FAILURE","FAIL",True,"DEFERRED"),
           ("inapplicable",passes,dict(hook_inputs=inapp),0,"REQUIRED_KEY_QUORUMS_RESOLVED","REPORTED_PASS",True,"INAPPLICABLE")]
    for name,votes,kwargs,expected,status,reported,quorum,physical in cases:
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
                v=nested.get("axis_vocabulary",{});sw=v.get("software_execution",{});ph=v.get("physical_validation",{})
                ok=ok and nested.get("vocabulary_version")==1 and r.get("vocabulary_version")==1 and r.get("axis_vocabulary")==v and len(v)==10 and sw==dict(applicability="REQUIRED",reported_evidence_status=reported,semantic_status_verified=False,key_quorum_met=quorum) and ph==dict(applicability=physical,reported_evidence_status="PENDING",semantic_status_verified=False,key_quorum_met=False)
                ok=ok and all(x["semantic_status_verified"] is False and x["reported_evidence_status"] in ("PENDING","REPORTED_PASS","FAIL") for x in v.values()) and nested.get("human_independence_verified") is False and nested.get("policy_evidence_integrity_verified") is True
                if kind=="integrated":ok=ok and r.get("historical_checker_identity_verified") is True and r.get("claim_category_binding_verified") is True
                rows.append(dict(case=label,expected_exit=expected,actual_exit=p.returncode,expected_status=status,actual_status=nested.get("status"),passed=ok,stdout_sha256=sha(p.stdout),stderr_sha256=sha(p.stderr)))
                print(label+": "+("PASS" if ok else "FAIL"),file=sys.stderr,flush=True)
        finally:
            import shutil
            shutil.rmtree(c.kd,ignore_errors=True)
    need(before==iso.checkout(ROOT,pin),"checkout changed")
    result=dict(schema_version=1,evaluator="diy-ver-017e",status="VOCABULARY_CONTROLS_MATCH" if all(x["passed"] for x in rows) else "CONTROLS_FAIL",checkout=pin,cases=rows,passed=sum(x["passed"] for x in rows),controls=len(rows),synthetic_keys=True,acceptance="PENDING",release_authority=False)
    raw=(json.dumps(result,sort_keys=True,indent=2)+"\n").encode();(out/"controls.json").write_bytes(raw)
    return {k:result[k] for k in ("status","passed","controls","acceptance","release_authority")}|{"record_sha256":sha(raw)}
def main():
    if len(sys.argv)!=7:return 64
    try:
        r=run(sys.argv[1],*(Path(x).absolute() for x in sys.argv[2:]));print(json.dumps(r,sort_keys=True));return 2 if r["status"]=="VOCABULARY_CONTROLS_MATCH" else 1
    except (ValueError,OSError,TypeError,KeyError,subprocess.SubprocessError) as e:
        print("REJECT: "+str(e),file=sys.stderr);return 1
if __name__=="__main__":sys.exit(main())
