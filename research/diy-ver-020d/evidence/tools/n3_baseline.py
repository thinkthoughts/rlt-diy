"""Evidence tool: reproduce DIY-VER-019 N3 at the unmodified 020d baseline (7d152f7), before any change.

    python3 -B n3_baseline.py SOURCE_REPO OUTPUT INPUTS_DIR SCENARIO_PY
Cases: direct standalone axis017e (control, cosmetic .git transition); the VER-020c supported axis
route (same two); the VER-020c supported integrated route, reverse direction (dissent on a cosmetic
variant, unsigned transition to the registered subject).
"""
import hashlib,importlib.util,json,os,subprocess,sys,tempfile
from pathlib import Path
BASE="7d152f77555c182225867ef5f1faa154c3585601"
src,out,I,scen=Path(sys.argv[1]),Path(sys.argv[2]),Path(sys.argv[3]),Path(sys.argv[4]);out.mkdir()
sha=lambda b:hashlib.sha256(b).hexdigest()
ENV={"PATH":"/usr/bin:/bin","LANG":"C.UTF-8","LC_ALL":"C.UTF-8"}
def git(r,*a):return subprocess.run(["/usr/bin/git","-C",str(r),*a],check=True,capture_output=True).stdout
spec=importlib.util.spec_from_file_location("scenario020d",scen);S=importlib.util.module_from_spec(spec);spec.loader.exec_module(S)
rows=[]
def record(label,p,extra=None):
    (out/(label+".stdout")).write_bytes(p.stdout);(out/(label+".stderr")).write_bytes(p.stderr)
    try:r=json.loads(p.stdout.splitlines()[-1])
    except (ValueError,IndexError):r={}
    row=dict(case=label,returncode=p.returncode,stdout_sha256=sha(p.stdout),stderr_sha256=sha(p.stderr),
             stderr_last=(p.stderr.decode().strip().splitlines() or [""])[-1],status=r.get("status"),decision=r.get("decision"),
             retained_dissent=r.get("retained_dissent"))
    if extra:row.update(extra)
    if row["decision"] and "record" in (extra or {}):pass
    rows.append(row);return row
with tempfile.TemporaryDirectory() as t:
    t=Path(t).resolve();repo=t/"repo"
    subprocess.run(["/usr/bin/git","clone","-q","--no-local",str(src),str(repo)],check=True)
    git(repo,"checkout","-q","--detach",BASE)
    for b in ("diy-d1-002","diy-s1-002"):git(repo,"fetch","-q",str(src),b)
    axis=str(repo/"research/diy-ver-017e/axis017e.py")
    # Standalone axis: control and the audit's cosmetic transition.
    s=S.blocked_stream(t/"ctl");final={"a0":("rev-0","k0"),"a1":("rev-1","k1"),"a2":("rev-2","k2")}
    a=s.finish(final);s.cleanup()
    record("direct-axis-control",subprocess.run([sys.executable,"-I","-S","-B",axis,"evaluate",*a],cwd=repo,env=ENV,capture_output=True))
    def cosmetic(w):
        s=S.blocked_stream(w);f=S.transition(s,S.subj(S.REPO+".git"));a=s.finish(f,prior_history=False);s.cleanup();return a,s.fail_env
    a,fe=cosmetic(t/"cos1")
    record("direct-axis-cosmetic-git-suffix",subprocess.run([sys.executable,"-I","-S","-B",axis,"evaluate",*a],cwd=repo,env=ENV,capture_output=True),{"fail_envelope":fe})
    # VER-020c supported routes.
    a,_=cosmetic(t/"cos2")
    record("route020c-axis-control-free-cosmetic",subprocess.run([sys.executable,"-I","-S","-B",str(repo/"scripts/verify.py"),str(repo),BASE,"axis",str(t/"o1"),*a],cwd=repo,env=ENV,capture_output=True))
    rec=json.loads((t/"o1/current.json").read_text());rows[-1].update(evaluator_commit=rec["evaluator_commit"],decision=rec["decision"],
        evaluator_stdout_retained_dissent=json.loads((t/"o1/evaluator.stdout").read_text())["retained_dissent"])
    s=S.blocked_stream(t/"ctl2");a=s.finish(final);s.cleanup()
    record("route020c-axis-control",subprocess.run([sys.executable,"-I","-S","-B",str(repo/"scripts/verify.py"),str(repo),BASE,"axis",str(t/"o2"),*a],cwd=repo,env=ENV,capture_output=True))
    os.environ["AUDIT_REPO"]=str(repo);sys.path.insert(0,str(repo/"research/diy-ver-017e"))
    import builder as B
    B.PKG=I/"run010a/package";B.CM=I/"run010a/commitment.json";B.RUNS["DIY-D1-002"]=(I/"d1-registration.json",I/"d1-claim")
    c,full=S.integrated_reverse(B,t/"int1",prior_history=False)
    args=full[3:];args[10]=str(t/"fresh1")
    record("route020c-integrated-reverse-cosmetic",subprocess.run([sys.executable,"-I","-S","-B",str(repo/"scripts/verify.py"),str(repo),BASE,"integrated",str(t/"o3"),*args],cwd=repo,env=ENV,capture_output=True),{"fail_envelope":c.fail_env})
    if (t/"o3/evaluator.stdout").is_file():
        r=json.loads((t/"o3/evaluator.stdout").read_text());rows[-1].update(evaluator_status=r.get("status"),review_status=r["reviews"]["status"],
            evaluator_retained_dissent=r["reviews"]["retained_dissent"],operator_credential_separation_verified=r.get("operator_credential_separation_verified"))
    import shutil;shutil.rmtree(c.kd,ignore_errors=True)
    c,full=S.integrated_reverse(B,t/"int2",prior_history=True)
    args=full[3:];args[10]=str(t/"fresh2")
    record("route020c-integrated-reverse-with-prior-history",subprocess.run([sys.executable,"-I","-S","-B",str(repo/"scripts/verify.py"),str(repo),BASE,"integrated",str(t/"o4"),*args],cwd=repo,env=ENV,capture_output=True))
    shutil.rmtree(c.kd,ignore_errors=True)
    clean=git(repo,"status","--porcelain","--ignored")==b""
by={r["case"]:r for r in rows}
reach={"direct_axis":by["direct-axis-control"]["returncode"]==3 and by["direct-axis-cosmetic-git-suffix"]["returncode"]==0,
       "supported_axis_020c":by["route020c-axis-control"]["returncode"]==3 and by["route020c-axis-control-free-cosmetic"]["returncode"]==0,
       "supported_integrated_020c_reverse":by["route020c-integrated-reverse-cosmetic"]["returncode"]==0}
rec=dict(record="DIY-VER-020d-N3-BASELINE",baseline=BASE,python=sys.version,cases=rows,reachable=reach,checkout_clean=clean,tool_sha256=sha(Path(__file__).read_bytes()))
(out/"n3-baseline.json").write_text(json.dumps(rec,indent=2,sort_keys=True)+"\n")
print(json.dumps({"reachable":reach,"cases":[(r["case"],r["returncode"],r.get("decision"),r["stderr_last"][:70]) for r in rows]},indent=1))
