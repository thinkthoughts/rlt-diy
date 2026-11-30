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
    tree="29d6a6cd1dffd23ba92b1258924b7a1a92c2a261"
    older="f20a96e94ee57c5f149484e70571bcf9f41aeeb9"
    def alter(commit,tree,python=None):
        def hook(er,logs,c):
            e=B.review.parse(er);e["checkout"]={"commit":commit,"tree":tree}
            if python is not None:e["python"]=python
            return B.review.canonical(e)+b"\n",logs
        return hook
    def old_policy(p,c):p["checker_commit"]=older;return p
    def missing_policy(p,c):del p["checker_commit"];return p
    cases=[("approved-pending",pending,{},2,"PENDING_REQUIRED_QUORUMS",None,"software"),
           ("approved-resolved",passes,{},0,"REQUIRED_KEY_QUORUMS_RESOLVED",None,"software"),
           ("original-A8",pending,dict(hook_record=alter(tree,tree,"FABRICATED-NEVER-EXECUTED")),1,None,"historical checker object is not a commit",None),
           ("original-A9",pending,dict(hook_record=alter(older,"39d331496b16dd6b73967f9f2d44d2cd454659a5")),1,None,"historical checker commit mismatch",None),
           ("unapproved-policy",pending,dict(hook_record=alter(older,"39d331496b16dd6b73967f9f2d44d2cd454659a5"),hook_policy=old_policy),1,None,"checker commit not approved",None),
           ("wrong-tree",pending,dict(hook_record=alter("fb8910a334b1d4ef7da0202683def9a5f93e8ad3","f"*40)),1,None,"historical checker tree mismatch",None),
           ("fabricated-runtime-disclosed",pending,dict(hook_record=alter("fb8910a334b1d4ef7da0202683def9a5f93e8ad3",tree,"FABRICATED-NEVER-EXECUTED")),2,"PENDING_REQUIRED_QUORUMS",None,"software")]
    for name,votes,kwargs,expected,status,diagnostic,category in cases:
        c=B.build(out/name,reviews=votes,**kwargs)
        try:
            ap=c.root/"axis-policy.json"
            argv=[str(c.rv),str(ap),sha(ap.read_bytes()),str(c.out/"old-history.json"),str(c.out/"old-checkpoint.json"),c.old[2],str(c.out/"new-history.json"),str(c.out/"new-checkpoint.json")]
            cp=B.review.parse(c.new[1]);rp=c.out/"trusted-reference.json"
            raw=B.W(rp,dict(schema_version=1,stream_id=cp["stream_id"],event_count=cp["event_count"],checkpoint_sha256=sha(c.new[1]),axis_policy_sha256=sha(ap.read_bytes())))
            integration=c.argv();integration[0]=str(TARGET/"integrate017e.py");integration.extend([str(rp),sha(raw),cp["stream_id"]])
            for kind,cmd in [("integrated",integration)]:
                p=subprocess.run([sys.executable,"-I","-S","-B",*cmd],cwd=ROOT,env={"PATH":"/usr/bin:/bin","LANG":"C.UTF-8","LC_ALL":"C.UTF-8"},capture_output=True,timeout=300)
                label=name+"-"+kind
                (out/(label+".stdout")).write_bytes(p.stdout);(out/(label+".stderr")).write_bytes(p.stderr)
                try:r=json.loads(p.stdout)
                except ValueError:r={}
                nested=r if kind=="axis" else r.get("reviews",{})
                ok=(p.returncode==expected and nested.get("status")==status and nested.get("acceptance")=="PENDING" and nested.get("release_authority") is False and r.get("acceptance")=="PENDING" and r.get("release_authority") is False)
                if expected==1:ok=p.returncode==1 and not p.stdout and p.stderr.decode().strip()=="REJECT: "+diagnostic
                else:ok=ok and r.get("status")=="INTEGRATED_RESEARCH_REPRODUCTION_MATCH" and r.get("operator_credential_separation_verified") is True and nested.get("operator_credential_separation_verified") is True and r.get("human_independence_verified") is False and r.get("claim_category_binding_verified") is True and nested.get("claim_category_binding_verified") is True and nested.get("category")==category and (category!="sustainability" or {"physical_validation","external_observation","software_execution"}.issubset(nested.get("required_axes",[])))
                if expected!=1:ok=ok and r.get("historical_checker_identity_verified") is True and r.get("historical_execution_authenticity_verified") is False and r.get("historical_checker_commit")=="fb8910a334b1d4ef7da0202683def9a5f93e8ad3" and r.get("trusted_current_reference_match") is True
                rows.append(dict(case=label,expected_exit=expected,actual_exit=p.returncode,expected_status=status,actual_status=nested.get("status"),passed=ok,stdout_sha256=sha(p.stdout),stderr_sha256=sha(p.stderr)))
                print(label+": "+("PASS" if ok else "FAIL"),file=sys.stderr,flush=True)
        finally:
            import shutil
            shutil.rmtree(c.kd,ignore_errors=True)
    need(before==iso.checkout(ROOT,pin),"checkout changed")
    result=dict(schema_version=1,evaluator="diy-ver-017e",status="HISTORICAL_CHECKER_CONTROLS_MATCH" if all(x["passed"] for x in rows) else "CONTROLS_FAIL",checkout=pin,cases=rows,passed=sum(x["passed"] for x in rows),controls=len(rows),synthetic_keys=True,acceptance="PENDING",release_authority=False)
    raw=(json.dumps(result,sort_keys=True,indent=2)+"\n").encode();(out/"controls.json").write_bytes(raw)
    return {k:result[k] for k in ("status","passed","controls","acceptance","release_authority")}|{"record_sha256":sha(raw)}
def main():
    if len(sys.argv)!=7:return 64
    try:
        r=run(sys.argv[1],*(Path(x).absolute() for x in sys.argv[2:]));print(json.dumps(r,sort_keys=True));return 2 if r["status"]=="HISTORICAL_CHECKER_CONTROLS_MATCH" else 1
    except (ValueError,OSError,TypeError,KeyError,subprocess.SubprocessError) as e:
        print("REJECT: "+str(e),file=sys.stderr);return 1
if __name__=="__main__":sys.exit(main())
