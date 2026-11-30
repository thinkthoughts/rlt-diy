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
    votes=[(n,a,"PASS") for a in required for n in (0,1)]
    import shutil
    c=B.build(out/"sequence",reviews=votes)
    try:
        ap=c.root/"axis-policy.json"
        t0ap=ap.read_bytes();t0pol=(c.out/"policy.json").read_bytes()
        def ref(name,cp,policy):
            obj=B.review.parse(cp)
            path=out/(name+".json")
            raw=B.W(path,dict(schema_version=1,stream_id=obj["stream_id"],event_count=obj["event_count"],checkpoint_sha256=sha(cp),axis_policy_sha256=sha(policy)))
            return (str(path),sha(raw),obj["stream_id"])
        t0=ref("reference-t0",c.new[1],t0ap)
        def run_case(name,reference,expected,status,diagnostic=None,newt="new"):
            integration=c.argv(anchor=sha((c.out/"policy.json").read_bytes()),newt=newt,fresh="fresh-"+name)
            integration[0]=str(TARGET/"integrate017e.py")
            axis=[str(TARGET/"axis017e.py"),"evaluate",str(c.rv),str(ap),sha(ap.read_bytes()),str(c.out/"old-history.json"),str(c.out/"old-checkpoint.json"),c.old[2],str(c.out/(newt+"-history.json")),str(c.out/(newt+"-checkpoint.json"))]
            for kind,cmd in (("axis",axis),("integrated",integration)):
                p=subprocess.run([sys.executable,"-I","-S","-B",*cmd,*reference],cwd=ROOT,env={"PATH":"/usr/bin:/bin","LANG":"C.UTF-8","LC_ALL":"C.UTF-8"},capture_output=True,timeout=300)
                label=name+"-"+kind
                (out/(label+".stdout")).write_bytes(p.stdout);(out/(label+".stderr")).write_bytes(p.stderr)
                try:r=json.loads(p.stdout)
                except ValueError:r={}
                nested=r if kind=="axis" else r.get("reviews",{})
                if expected in (1,64):
                    ok=p.returncode==expected and not p.stdout and (diagnostic is None or p.stderr.decode().strip()=="REJECT: "+diagnostic)
                else:
                    ok=(p.returncode==expected and nested.get("status")==status and nested.get("trusted_current_reference_match") is True and r.get("trusted_current_reference_match") is True and nested.get("checkpoint_freshness_verified") is False and r.get("checkpoint_freshness_verified") is False and r.get("acceptance")=="PENDING" and r.get("release_authority") is False)
                rows.append(dict(case=label,expected_exit=expected,actual_exit=p.returncode,expected_status=status,actual_status=nested.get("status"),passed=ok,stdout_sha256=sha(p.stdout),stderr_sha256=sha(p.stderr)))
                print(label+": "+("PASS" if ok else "FAIL"),file=sys.stderr,flush=True)
        run_case("R1-current-t0",t0,0,"REQUIRED_KEY_QUORUMS_RESOLVED")
        c.add("REVOKE_KEY",{"key_sha256":c.roles["reviewers"]["auth-0"]["key_sha256"]})
        for idx,(stem,raw) in c.envelopes.items():
            if not stem.endswith("--auth-0"):continue
            rid=c.review_ids[idx]
            (c.rv/("history--"+rid+".json")).write_bytes(raw)
            (c.rv/("history--"+rid+".pem")).write_bytes(c.rk[0][1].read_bytes())
            for ext in (".json",".pem"):(c.rv/(stem+ext)).unlink()
        _,cp1,anchor1=c.history("t1new",c.events)
        ax=B.review.parse(t0ap);ax["new_checkpoint_sha256"]=anchor1
        ap1=B.W(ap,ax)
        pol=B.review.parse(t0pol);pol["axis_policy_sha256"]=sha(ap1)
        B.W(c.out/"policy.json",pol)
        t1=ref("reference-t1",cp1,ap1)
        run_case("R2-current-t1",t1,2,"PENDING_REQUIRED_QUORUMS",newt="t1new")
        run_case("wrong-reference-anchor",(t1[0],"f"*64,t1[2]),1,None,"trusted reference anchor mismatch",newt="t1new")
        run_case("wrong-stream",(t1[0],t1[1],"other"),1,None,"trusted reference stream mismatch",newt="t1new")
        wrong=B.review.parse(Path(t1[0]).read_bytes());wrong["checkpoint_sha256"]="f"*64
        wp=out/"fork-reference.json";wr=B.W(wp,wrong)
        run_case("same-count-fork",(str(wp),sha(wr),t1[2]),1,None,"current reference checkpoint mismatch",newt="t1new")
        wrong=B.review.parse(Path(t1[0]).read_bytes());wrong["axis_policy_sha256"]="f"*64
        wp=out/"policy-reference.json";wr=B.W(wp,wrong)
        run_case("policy-substitution",(str(wp),sha(wr),t1[2]),1,None,"current reference policy mismatch",newt="t1new")
        ap.write_bytes(t0ap);(c.out/"policy.json").write_bytes(t0pol)
        for idx,(stem,raw) in c.envelopes.items():
            if not stem.endswith("--auth-0"):continue
            rid=c.review_ids[idx]
            for ext in (".json",".pem"):(c.rv/("history--"+rid+ext)).unlink()
            (c.rv/(stem+".json")).write_bytes(raw)
            (c.rv/(stem+".pem")).write_bytes(c.rk[0][1].read_bytes())
        run_case("R3-replay-against-t1",t1,1,None,"current reference event count mismatch")
        run_case("missing-reference",(),64,None)
        # Explicit negative boundary: if the caller trusts the old reference again, replay remains possible.
        run_case("old-reference-trusted-again",t0,0,"REQUIRED_KEY_QUORUMS_RESOLVED")
    finally:
        shutil.rmtree(c.kd,ignore_errors=True)
    need(before==iso.checkout(ROOT,pin),"checkout changed")
    result=dict(schema_version=1,evaluator="diy-ver-017e",status="CURRENT_REFERENCE_CONTROLS_MATCH" if all(x["passed"] for x in rows) else "CONTROLS_FAIL",checkout=pin,cases=rows,passed=sum(x["passed"] for x in rows),controls=len(rows),synthetic_keys=True,acceptance="PENDING",release_authority=False)
    raw=(json.dumps(result,sort_keys=True,indent=2)+"\n").encode();(out/"controls.json").write_bytes(raw)
    return {k:result[k] for k in ("status","passed","controls","acceptance","release_authority")}|{"record_sha256":sha(raw)}
def main():
    if len(sys.argv)!=7:return 64
    try:
        r=run(sys.argv[1],*(Path(x).absolute() for x in sys.argv[2:]));print(json.dumps(r,sort_keys=True));return 2 if r["status"]=="CURRENT_REFERENCE_CONTROLS_MATCH" else 1
    except (ValueError,OSError,TypeError,KeyError,subprocess.SubprocessError) as e:
        print("REJECT: "+str(e),file=sys.stderr);return 1
if __name__=="__main__":sys.exit(main())
