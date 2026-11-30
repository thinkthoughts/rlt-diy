"""Real signed synthetic scenarios, adapted from preserved audit builder."""
import sys
if not (sys.flags.isolated and sys.flags.no_site and sys.flags.dont_write_bytecode):
    print("REJECT: use -I -S -B",file=sys.stderr);sys.exit(1)
import os,json,hashlib,subprocess
from pathlib import Path
HERE=Path(__file__).resolve().parent
ROOT=HERE.parents[1]
TARGET=ROOT/"research/diy-ver-016d"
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
    sys.path.insert(0,str(ROOT/"research/diy-ver-014-audit/tools"))
    import adv_build as B
    B.PKG=pkg;B.CM=cm;B.RUNS["DIY-D1-002"]=(reg,execution)
    out.mkdir();rows=[]
    required=sorted(B.profiles.MINIMUM["software"])
    passes=[(n,a,"PASS") for a in required for n in (0,1)]
    votes=passes+[(2,"software_execution","FAIL")]
    def withdraw(c):return ("WITHDRAW_REVIEW",{"review_id":c.review_ids[-1]})
    def revoke(c):return ("REVOKE_AUTHORIZATION",{"authorization_id":"auth-2"})
    def revoke_key(c):return ("REVOKE_KEY",{"key_sha256":c.roles["reviewers"]["auth-2"]["key_sha256"]})
    def archive(c):
        idx=len(c.review_ids)-1;stem,raw=c.envelopes[idx];rid=c.review_ids[idx]
        (c.rv/("history--"+rid+".json")).write_bytes(raw)
        (c.rv/("history--"+rid+".pem")).write_bytes(c.rk[2][1].read_bytes())
        for ext in (".json",".pem"):(c.rv/(stem+ext)).unlink()
    def drop(c):
        stem,_=c.envelopes[len(c.review_ids)-1]
        for ext in (".json",".pem"):(c.rv/(stem+ext)).unlink()
    def supersede(c,linked):
        idx=len(c.review_ids)-1;rid=c.review_ids[idx];stem,raw=c.envelopes[idx]
        (c.rv/("history--"+rid+".json")).write_bytes(raw)
        (c.rv/("history--"+rid+".pem")).write_bytes(c.rk[2][1].read_bytes())
        b=B.review.parse((c.kd/("b"+str(idx)+".json")).read_bytes())
        b["review_id"]="replacement";b["decision"]="PASS"
        if linked:b["limitations"].append("supersedes-sha256:"+sha(raw))
        B.W(c.kd/"replacement-body.json",b);ep=c.kd/"replacement.json"
        B.AR.sign(c.kd/"replacement-body.json",c.rk[2][0],ep)
        (c.rv/(stem+".json")).write_bytes(ep.read_bytes())
        return ("REGISTER_REVIEW",{"review_id":"replacement","authorization_id":"auth-2","axis":"software_execution","subject":c.subject,"envelope_sha256":sha(ep.read_bytes()),"supersedes":rid})
    cases=[("current",votes,(),None,3,"BLOCKED_REPORTED_FAILURE",1),
           ("withdraw",votes,(withdraw,),archive,3,"BLOCKED_REPORTED_FAILURE",1),
           ("revoke-auth",votes,(revoke,),archive,3,"BLOCKED_REPORTED_FAILURE",1),
           ("revoke-key",votes,(revoke_key,),archive,3,"BLOCKED_REPORTED_FAILURE",1),
           ("missing-history",votes,(withdraw,),drop,1,None,None),
           ("linked-pass",votes,(lambda c:supersede(c,True),),None,0,"REQUIRED_KEY_QUORUMS_RESOLVED",0),
           ("unlinked-pass",votes,(lambda c:supersede(c,False),),None,3,"BLOCKED_REPORTED_FAILURE",1),
           ("no-dissent",passes,(),None,0,"REQUIRED_KEY_QUORUMS_RESOLVED",0)]
    for name,votes,after,hook,expected,status,count in cases:
        c=B.build(out/name,n_reviewers=3,reviews=votes,after=after,hook_inputs=hook)
        try:
            ap=c.root/"axis-policy.json"
            argv=[str(c.rv),str(ap),sha(ap.read_bytes()),str(c.out/"old-history.json"),str(c.out/"old-checkpoint.json"),c.old[2],str(c.out/"new-history.json"),str(c.out/"new-checkpoint.json")]
            cp=B.review.parse(c.new[1])
            refpath=c.out/"trusted-reference.json"
            refraw=B.W(refpath,dict(schema_version=1,stream_id=cp["stream_id"],event_count=cp["event_count"],checkpoint_sha256=sha(c.new[1]),axis_policy_sha256=sha(ap.read_bytes())))
            reference=[str(refpath),sha(refraw),cp["stream_id"]]
            integration=c.argv();integration[0]=str(TARGET/"integrate016d.py")
            for kind,cmd in [("axis",[str(TARGET/"axis016d.py"),"evaluate",*argv]),("integrated",integration)]:
                p=subprocess.run([sys.executable,"-I","-S","-B",*cmd,*reference],cwd=ROOT,env={"PATH":"/usr/bin:/bin","LANG":"C.UTF-8","LC_ALL":"C.UTF-8"},capture_output=True,timeout=300)
                label=name+"-"+kind
                (out/(label+".stdout")).write_bytes(p.stdout);(out/(label+".stderr")).write_bytes(p.stderr)
                try:r=json.loads(p.stdout)
                except ValueError:r={}
                nested=r if kind=="axis" else r.get("reviews",{})
                ok=(p.returncode==expected and nested.get("status")==status and nested.get("acceptance")=="PENDING" and nested.get("release_authority") is False and r.get("acceptance")=="PENDING" and r.get("release_authority") is False)
                if expected==1:ok=p.returncode==1 and not p.stdout and p.stderr.startswith(b"REJECT:")
                else:
                    ok=ok and len(nested.get("retained_dissent",[]))==count
                    if kind=="integrated":ok=ok and r.get("status")==("BLOCKED_REPORTED_FAILURE" if expected==3 else "INTEGRATED_RESEARCH_REPRODUCTION_MATCH")
                if expected!=1:
                    ok=ok and r.get("trusted_current_reference_match") is True and nested.get("trusted_current_reference_match") is True and r.get("checkpoint_freshness_verified") is False and nested.get("checkpoint_freshness_verified") is False
                    if kind=="integrated":ok=ok and r.get("operator_credential_separation_verified") is True and r.get("claim_category_binding_verified") is True and r.get("human_independence_verified") is False
                rows.append(dict(case=label,expected_exit=expected,actual_exit=p.returncode,expected_status=status,actual_status=nested.get("status"),passed=ok,stdout_sha256=sha(p.stdout),stderr_sha256=sha(p.stderr)))
                print(label+": "+("PASS" if ok else "FAIL"),file=sys.stderr,flush=True)
        finally:
            import shutil
            shutil.rmtree(c.kd,ignore_errors=True)
    need(before==iso.checkout(ROOT,pin),"checkout changed")
    result=dict(schema_version=1,evaluator="diy-ver-016d",status="DISSENT_CONTROLS_MATCH" if all(x["passed"] for x in rows) else "CONTROLS_FAIL",checkout=pin,cases=rows,passed=sum(x["passed"] for x in rows),controls=len(rows),synthetic_keys=True,acceptance="PENDING",release_authority=False)
    raw=(json.dumps(result,sort_keys=True,indent=2)+"\n").encode();(out/"controls.json").write_bytes(raw)
    return {k:result[k] for k in ("status","passed","controls","acceptance","release_authority")}|{"record_sha256":sha(raw)}
def main():
    if len(sys.argv)!=7:return 64
    try:
        r=run(sys.argv[1],*(Path(x).absolute() for x in sys.argv[2:]));print(json.dumps(r,sort_keys=True));return 2 if r["status"]=="DISSENT_CONTROLS_MATCH" else 1
    except (ValueError,OSError,TypeError,KeyError,subprocess.SubprocessError) as e:
        print("REJECT: "+str(e),file=sys.stderr);return 1
if __name__=="__main__":sys.exit(main())
