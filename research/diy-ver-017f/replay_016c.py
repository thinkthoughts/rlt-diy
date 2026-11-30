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
def run(pin,out,pkg,cm,reg,execution,sreg,sexecution):
    need(not any(k.startswith(("PYTHON","GIT_","LD_","DYLD_")) for k in os.environ),"unsafe inherited environment")
    need(out.is_absolute() and not out.exists() and not out.is_symlink() and ROOT not in out.resolve().parents,"invalid output")
    before=iso.checkout(ROOT,pin)
    os.environ["AUDIT_REPO"]=str(ROOT)
    sys.path.insert(0,str(TARGET))
    import builder as B
    B.PKG=pkg;B.CM=cm;B.RUNS["DIY-D1-002"]=(reg,execution);B.RUNS["DIY-S1-002"]=(sreg,sexecution)
    out.mkdir();rows=[]
    required=sorted(B.profiles.MINIMUM["software"])
    passes=[(n,a,"PASS") for a in required for n in (0,1)]
    sustainability=sorted(B.profiles.MINIMUM["sustainability"]|{"software_execution"})
    svotes=[(n,a,"PASS") for a in sustainability for n in (0,1)]
    cases=[("d1-resolved",passes,{},0,"REQUIRED_KEY_QUORUMS_RESOLVED",None,"software"),
           ("original-A6",passes,dict(claim="DIY-S1-002",category="software"),1,None,"registered claim category mismatch",None),
           ("A6c-pending",passes,dict(claim="DIY-S1-002",category="sustainability",extra_required=("software_execution",)),2,"PENDING_REQUIRED_QUORUMS",None,"sustainability"),
           ("s1-resolved-synthetic",svotes,dict(claim="DIY-S1-002",category="sustainability",extra_required=("software_execution",)),0,"REQUIRED_KEY_QUORUMS_RESOLVED",None,"sustainability"),
           ("s1-omit-physical",passes,dict(claim="DIY-S1-002",category="sustainability",extra_required=("software_execution",),defer_axis="physical_validation"),1,None,"mandatory obligation omitted: physical_validation",None),
           ("s1-omit-external",passes,dict(claim="DIY-S1-002",category="sustainability",extra_required=("software_execution",),defer_axis="external_observation"),1,None,"mandatory obligation omitted: external_observation",None),
           ("s1-omit-software",passes,dict(claim="DIY-S1-002",category="sustainability"),1,None,"registered claim mandatory software execution omitted",None),
           ("d1-substitute",passes,dict(category="simulation"),1,None,"registered claim category mismatch",None)]
    for name,votes,kwargs,expected,status,diagnostic,category in cases:
        c=B.build(out/name,reviews=votes,**kwargs)
        try:
            ap=c.root/"axis-policy.json"
            argv=[str(c.rv),str(ap),sha(ap.read_bytes()),str(c.out/"old-history.json"),str(c.out/"old-checkpoint.json"),c.old[2],str(c.out/"new-history.json"),str(c.out/"new-checkpoint.json")]
            cp=B.review.parse(c.new[1])
            refpath=c.out/"trusted-reference.json"
            refraw=B.W(refpath,dict(schema_version=1,stream_id=cp["stream_id"],event_count=cp["event_count"],checkpoint_sha256=sha(c.new[1]),axis_policy_sha256=sha(ap.read_bytes())))
            reference=[str(refpath),sha(refraw),cp["stream_id"]]
            integration=c.argv();integration[0]=str(TARGET/"integrate017e.py")
            for kind,cmd in [("integrated",integration)]:
                p=subprocess.run([sys.executable,"-I","-S","-B",*cmd,*reference],cwd=ROOT,env={"PATH":"/usr/bin:/bin","LANG":"C.UTF-8","LC_ALL":"C.UTF-8"},capture_output=True,timeout=300)
                label=name+"-"+kind
                (out/(label+".stdout")).write_bytes(p.stdout);(out/(label+".stderr")).write_bytes(p.stderr)
                try:r=json.loads(p.stdout)
                except ValueError:r={}
                nested=r if kind=="axis" else r.get("reviews",{})
                ok=(p.returncode==expected and nested.get("status")==status and nested.get("acceptance")=="PENDING" and nested.get("release_authority") is False and r.get("acceptance")=="PENDING" and r.get("release_authority") is False)
                if expected==1:ok=p.returncode==1 and not p.stdout and p.stderr.decode().strip()=="REJECT: "+diagnostic
                else:ok=ok and r.get("status")=="INTEGRATED_RESEARCH_REPRODUCTION_MATCH" and r.get("operator_credential_separation_verified") is True and nested.get("operator_credential_separation_verified") is True and r.get("human_independence_verified") is False and r.get("claim_category_binding_verified") is True and nested.get("claim_category_binding_verified") is True and nested.get("category")==category and (category!="sustainability" or {"physical_validation","external_observation","software_execution"}.issubset(nested.get("required_axes",[])))
                if expected!=1:
                    ok=ok and r.get("trusted_current_reference_match") is True and nested.get("trusted_current_reference_match") is True and r.get("checkpoint_freshness_verified") is False and nested.get("checkpoint_freshness_verified") is False
                    if kind=="integrated":ok=ok and r.get("operator_credential_separation_verified") is True and r.get("claim_category_binding_verified") is True and r.get("human_independence_verified") is False
                rows.append(dict(case=label,expected_exit=expected,actual_exit=p.returncode,expected_status=status,actual_status=nested.get("status"),passed=ok,stdout_sha256=sha(p.stdout),stderr_sha256=sha(p.stderr)))
                print(label+": "+("PASS" if ok else "FAIL"),file=sys.stderr,flush=True)
        finally:
            import shutil
            shutil.rmtree(c.kd,ignore_errors=True)
    need(before==iso.checkout(ROOT,pin),"checkout changed")
    result=dict(schema_version=1,evaluator="diy-ver-017e",status="CLAIM_CATEGORY_CONTROLS_MATCH" if all(x["passed"] for x in rows) else "CONTROLS_FAIL",checkout=pin,cases=rows,passed=sum(x["passed"] for x in rows),controls=len(rows),synthetic_keys=True,acceptance="PENDING",release_authority=False)
    raw=(json.dumps(result,sort_keys=True,indent=2)+"\n").encode();(out/"controls.json").write_bytes(raw)
    return {k:result[k] for k in ("status","passed","controls","acceptance","release_authority")}|{"record_sha256":sha(raw)}
def main():
    if len(sys.argv)!=9:return 64
    try:
        r=run(sys.argv[1],*(Path(x).absolute() for x in sys.argv[2:]));print(json.dumps(r,sort_keys=True));return 2 if r["status"]=="CLAIM_CATEGORY_CONTROLS_MATCH" else 1
    except (ValueError,OSError,TypeError,KeyError,subprocess.SubprocessError) as e:
        print("REJECT: "+str(e),file=sys.stderr);return 1
if __name__=="__main__":sys.exit(main())
