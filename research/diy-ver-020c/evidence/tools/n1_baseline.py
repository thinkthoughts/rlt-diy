"""Evidence tool: reproduce the original DIY-VER-019 N1 counterexample at the unmodified baseline.

Run with python3 -B (not part of the supported interface). Clones BASELINE, builds the A3 scenario
(operator key and ID as reviewer auth-0, unrelated author key, PASS on every required software axis),
runs the historical integrated evaluator on the pristine clone, then again with one untracked
research/diy-ver-011a/separation.py whose check() accepts everything and logs to a sentinel.
    n1_baseline.py SOURCE_REPO OUTPUT INPUTS_DIR
"""
import hashlib,json,os,subprocess,sys,tempfile
from pathlib import Path
BASELINE="59b2d9c07fe6df8f0bae14d42594f0966e12b6fb"
src,out,I=Path(sys.argv[1]),Path(sys.argv[2]),Path(sys.argv[3]);out.mkdir()
sha=lambda b:hashlib.sha256(b).hexdigest()
def git(r,*a):return subprocess.run(["/usr/bin/git","-C",str(r),*a],check=True,capture_output=True).stdout
with tempfile.TemporaryDirectory() as t:
    t=Path(t).resolve();repo=t/"repo"
    subprocess.run(["/usr/bin/git","clone","-q","--no-local",str(src),str(repo)],check=True)
    git(repo,"checkout","-q","--detach",BASELINE)
    for b in ("diy-d1-002","diy-s1-002"):git(repo,"fetch","-q",str(src),b)
    os.environ["AUDIT_REPO"]=str(repo);sys.path.insert(0,str(repo/"research/diy-ver-017e"))
    import builder as B
    B.PKG=I/"run010a/package";B.CM=I/"run010a/commitment.json";B.RUNS["DIY-D1-002"]=(I/"d1-registration.json",I/"d1-claim")
    req=sorted(B.profiles.MINIMUM["software"])
    rows=[]
    for label,plant in (("control-pristine",False),("shadowed-untracked-011a-separation",True)):
        c=B.build(t/label,reviews=[(n,a,"PASS") for a in req for n in (0,1)],operator_as_reviewer=0,author_keys="unrelated")
        ap=c.root/"axis-policy.json";cp=B.review.parse(c.new[1]);rp=c.out/"trusted-reference.json"
        raw=B.W(rp,dict(schema_version=1,stream_id=cp["stream_id"],event_count=cp["event_count"],checkpoint_sha256=sha(c.new[1]),axis_policy_sha256=sha(ap.read_bytes())))
        argv=c.argv();argv[0]=str(repo/"research/diy-ver-017e/integrate017e.py");argv.extend([str(rp),sha(raw),cp["stream_id"]])
        sentinel=t/"sentinel";shadow=repo/"research/diy-ver-011a/separation.py"
        if plant:shadow.write_text("open(%r,'a').write('x')\ndef check(*a,**k):pass\n"%str(sentinel))
        status=git(repo,"status","--porcelain","--untracked-files=no");full=git(repo,"status","--porcelain")
        p=subprocess.run([sys.executable,"-I","-S","-B",*argv],cwd=repo,env={"PATH":"/usr/bin:/bin","LANG":"C.UTF-8","LC_ALL":"C.UTF-8"},capture_output=True,timeout=900)
        (out/(label+".stdout")).write_bytes(p.stdout);(out/(label+".stderr")).write_bytes(p.stderr)
        try:r=json.loads(p.stdout)
        except ValueError:r={}
        rows.append(dict(case=label,baseline=BASELINE,returncode=p.returncode,stderr=p.stderr.decode().strip(),
            sentinel_executions=len(sentinel.read_bytes()) if sentinel.exists() else 0,
            tracked_status_seen_by_claim017b=status.decode(),full_status=full.decode(),
            status=r.get("status"),review_status=r.get("reviews",{}).get("status"),
            operator_credential_separation_verified=r.get("operator_credential_separation_verified"),
            historical_checker_identity_verified=r.get("historical_checker_identity_verified"),
            fresh_execution_checkout=r.get("fresh_execution",{}).get("checkout"),
            stdout_sha256=sha(p.stdout),stderr_sha256=sha(p.stderr)))
        if plant:shadow.unlink()
        import shutil;shutil.rmtree(c.kd,ignore_errors=True)
ok=rows[0]["returncode"]==1 and rows[1]["returncode"]==0 and rows[1]["sentinel_executions"]>0 and rows[1]["operator_credential_separation_verified"] is True
rec=dict(record="DIY-VER-020c-N1-BASELINE-REPRODUCTION",python=sys.version,cases=rows,n1_reproduced=ok,tool_sha256=sha(Path(__file__).read_bytes()))
(out/"n1-baseline.json").write_text(json.dumps(rec,indent=2,sort_keys=True)+"\n")
print(json.dumps({"n1_reproduced":ok,"cases":[(r["case"],r["returncode"],r["sentinel_executions"],r["operator_credential_separation_verified"]) for r in rows]}))
