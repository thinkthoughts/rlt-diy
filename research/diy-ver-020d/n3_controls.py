"""DIY-VER-020d N3 CLI controls through the real scripts/verify.py supported routes.

Each case builds a signed synthetic stream (scenario.py) and runs the supported route in a clean clone
of IMPL. Attack cases are calibrated against the VER-020c supported route at BASELINE (7d152f7), with
the attacker's inputs (prior-subject history omitted), to show the case was reachable before 020d.

    n3_controls.py REPO EXPECTED_COMMIT NEW_OUTPUT PACKAGE COMMITMENT D1_REGISTRATION D1_EXECUTION
"""
import sys
if __name__=="__main__" and not (sys.flags.isolated and sys.flags.no_site and sys.flags.dont_write_bytecode):
    print("REJECT: use -I -S -B",file=sys.stderr);sys.exit(1)
import hashlib,importlib.util,json,os,shutil,subprocess,tempfile
from pathlib import Path
HERE=Path(__file__).resolve().parent;ROOT=HERE.parents[1]
IMPL="282029bad83de01652e306126f226dd62bf39f13";IMPL_TREE="c50dfb0beac48d6db3099a7875f3bf69acf04919"
BASELINE="7d152f77555c182225867ef5f1faa154c3585601"
ENV={"PATH":"/usr/bin:/bin","LANG":"C.UTF-8","LC_ALL":"C.UTF-8"}
GENV={**ENV,"GIT_CONFIG_NOSYSTEM":"1","GIT_CONFIG_GLOBAL":"/dev/null","GIT_NO_REPLACE_OBJECTS":"1"}
EXIT={"RESOLVED":0,"PENDING":2,"BLOCKED":3,"REJECTED":1}
def need(ok,msg):
    if not ok:raise ValueError(msg)
def sha(b):return hashlib.sha256(b).hexdigest()
def git(repo,*a):return subprocess.run(["/usr/bin/git","-c","core.hooksPath=/dev/null","-C",str(repo),*a],env=GENV,check=True,capture_output=True,timeout=300).stdout
spec=importlib.util.spec_from_file_location("scenario020d",HERE/"scenario.py");S=importlib.util.module_from_spec(spec);spec.loader.exec_module(S)
GIT_=S.subj(S.REPO+".git");FINAL2={"b0":("rev-0","k0"),"b1":("rev-1","k1")};FINAL3=dict(FINAL2,b2=("rev-2","k2"))
def entry(d,e):return {"dissent_envelope_sha256":d,"resolution_envelope_sha256":e,"disposition":"RESOLVED_BY_DISSENTING_CREDENTIAL","rationale":"synthetic control"}

# Each axis case: build(work, honest) -> argv. honest=False builds the attacker's inputs (no prior history).
def c_control(w,h):
    s=S.blocked_stream(w);return s,s.finish({"a0":("rev-0","k0"),"a1":("rev-1","k1"),"a2":("rev-2","k2")})
def c_cosmetic(w,h):
    s=S.blocked_stream(w);S.transition(s,GIT_);return s,s.finish(FINAL2,prior_history=h)
def c_successor(w,h):
    s=S.blocked_stream(w);S.transition(s,S.subj(commit="8c1eff6df4dcdec7007449e6b8704de12b4d9f66"));return s,s.finish(FINAL2,prior_history=h)
def c_uncorrelated(w,h):
    s=S.blocked_stream(w);S.transition(s,S.subj("https://example.org/other/project"));return s,s.finish(FINAL2,prior_history=h)
def c_repeated(w,h):
    s=S.blocked_stream(w);S.transition(s,GIT_,"b");S.transition(s,S.subj(S.REPO+"/"),"c");S.transition(s,S.subj("HTTPS://GitHub.com/thinkthoughts/rlt-diy.git/"),"d")
    return s,s.finish({"d0":("rev-0","k0"),"d1":("rev-1","k1")},prior_history=h)
def c_multiple_partial(w,h):
    s=S.blocked_stream(w);s.auth("a3","rev-3","k3");ax=[a for a in S.REQUIRED if a!="software_execution"][0];s.review("fail-a3","a3",ax,"FAIL")
    S.transition(s,GIT_);s.auth("b2","rev-2","k2");s.auth("b3","rev-3","k3")
    e=s.review("res","b2","software_execution","PASS",extra=["resolves-dissent-sha256:"+s.fail_env])
    return s,s.finish(dict(FINAL3,b3=("rev-3","k3")),policy_version=2,resolutions=[entry(s.fail_env,e)])
def c_valid(w,h):
    s=S.blocked_stream(w);S.transition(s,GIT_);s.auth("b2","rev-2","k2")
    e=s.review("res","b2","software_execution","PASS",extra=["resolves-dissent-sha256:"+s.fail_env])
    return s,s.finish(FINAL3,policy_version=2,resolutions=[entry(s.fail_env,e)])
def c_wrong_signer(w,h):
    s=S.blocked_stream(w);S.transition(s,GIT_);s.auth("b2","rev-2","k2")
    e=s.review("res0","b0","software_execution","PASS",extra=["resolves-dissent-sha256:"+s.fail_env],supersedes="pb-0-software_execution")
    return s,s.finish(FINAL3,policy_version=2,resolutions=[entry(s.fail_env,e)])
def c_signature_without_policy(w,h):
    s=S.blocked_stream(w);S.transition(s,GIT_);s.auth("b2","rev-2","k2")
    s.review("res","b2","software_execution","PASS",extra=["resolves-dissent-sha256:"+s.fail_env]);return s,s.finish(FINAL3)
def c_key_rotation(w,h):
    s=S.blocked_stream(w);s.revoke_key("k2");S.transition(s,GIT_);s.auth("b2","rev-2","k2-rotated")
    e=s.review("res","b2","software_execution","PASS",extra=["resolves-dissent-sha256:"+s.fail_env])
    return s,s.finish(dict(FINAL2,b2=("rev-2","k2-rotated")),policy_version=2,resolutions=[entry(s.fail_env,e)])
def c_stale(w,h):
    s=S.blocked_stream(w);S.transition(s,GIT_);s.auth("b2","rev-2","k2")
    e=s.review("res1","b2","software_execution","PASS",extra=["resolves-dissent-sha256:"+s.fail_env])
    s.review("res2","b2","software_execution","PASS",supersedes="res1")
    return s,s.finish(FINAL3,policy_version=2,resolutions=[entry(s.fail_env,e)])
def c_malformed(w,h):
    s=S.blocked_stream(w);S.transition(s,GIT_);s.auth("b2","rev-2","k2")
    e=s.review("res","b2","software_execution","PASS",extra=["resolves-dissent-sha256:"+s.fail_env])
    return s,s.finish(FINAL3,policy_version=2,resolutions=[entry(s.fail_env,e)]*2)
def c_new_stream(w,h):
    s=S.Stream(w,stream_id="other-stream");s.subject(S.subj("https://example.org/other/project"))
    for n in (0,1):s.auth("a"+str(n),"rev-"+str(n),"k"+str(n))
    for a in S.REQUIRED:
        for n in (0,1):s.review("p%d%s"%(n,a),"a"+str(n),a,"PASS")
    return s,s.finish({"a0":("rev-0","k0"),"a1":("rev-1","k1")})
# name: (builder, honest inputs?, expected decision, expected diagnostic prefix or None, calibrate on baseline?)
AXIS={
 "C-00-control-blocked":(c_control,True,"BLOCKED",None,"BLOCKED"),
 "N3-01-original-cosmetic-git-suffix":(c_cosmetic,True,"BLOCKED",None,"RESOLVED"),
 "N3-02-original-attacker-omits-prior-history":(c_cosmetic,False,"REJECTED","prior review evidence missing: ","RESOLVED"),
 "N3-03-successor-commit":(c_successor,True,"BLOCKED",None,"RESOLVED"),
 "N3-04-uncorrelated-repository-in-stream":(c_uncorrelated,True,"BLOCKED",None,"RESOLVED"),
 "N3-05-repeated-transitions":(c_repeated,True,"BLOCKED",None,"RESOLVED"),
 "N3-06-multiple-dissent-one-resolved":(c_multiple_partial,True,"BLOCKED",None,None),
 "N3-07-valid-signed-resolution":(c_valid,True,"RESOLVED",None,None),
 "N3-08-unauthorized-wrong-signer":(c_wrong_signer,True,"BLOCKED",None,None),
 "N3-09-signature-without-policy":(c_signature_without_policy,True,"BLOCKED",None,None),
 "N3-10-key-rotation":(c_key_rotation,True,"BLOCKED",None,None),
 "N3-11-stale-resolution-reference":(c_stale,True,"BLOCKED",None,None),
 "N3-12-malformed-duplicate-resolution":(c_malformed,True,"REJECTED","duplicate dissent resolution",None),
 "N3-13-legitimate-new-stream":(c_new_stream,True,"RESOLVED",None,None),
}
INTEGRATED={"N3-I1-integrated-reverse-cosmetic":(True,"BLOCKED",None,"RESOLVED"),
            "N3-I2-integrated-reverse-attacker-omits-history":(False,"REJECTED","prior review evidence missing: ","RESOLVED")}
def clone(repo,dest,commit):
    git(repo,"clone","-q","--no-local","--no-checkout",str(repo),str(dest));git(dest,"checkout","-q","--detach",commit)
    git(dest,"fetch","-q","--no-tags",str(repo),"8c1eff6df4dcdec7007449e6b8704de12b4d9f66","5099cf7cabb073fb6fb60a2e086f78087aa366f7")
def route(dest,commit,action,out,args):
    p=subprocess.run([sys.executable,"-I","-S","-B",str(dest/"scripts/verify.py"),str(dest),commit,action,str(out),*args],cwd=dest,env=ENV,capture_output=True,timeout=1800)
    row={"returncode":p.returncode,"stdout_sha256":sha(p.stdout),"stderr_sha256":sha(p.stderr),"stderr_last":(p.stderr.decode("utf-8","replace").strip().splitlines() or [""])[-1]}
    if (out/"current.json").is_file():
        rec=json.loads((out/"current.json").read_text());ev=(out/"evaluator.stdout").read_bytes()
        row.update(decision=rec["decision"],diagnostic=rec["diagnostic"],evaluator_commit=rec["evaluator_commit"],record_sha256=sha((out/"current.json").read_bytes()),
                   release_authority=rec["release_authority"],acceptance=rec["acceptance"],human_independence_verified=rec["human_independence_verified"],
                   physical_validation_verified=rec["physical_validation_verified"])
        if ev.strip():
            r=json.loads(ev);n=r if action=="axis" else r["reviews"]
            row.update(retained_dissent=len(n.get("retained_dissent",[])),relations=[x["relation"] for x in n.get("retained_dissent_detail",[])],
                       applied=len(n.get("dissent_resolutions_applied",[])),ineffective=[x["reason"] for x in n.get("dissent_resolutions_ineffective",[])],
                       evaluator_status=r.get("status"))
    return p,row
def judge(row,decision,diag,commit_expected):
    ok=row["returncode"]==EXIT[decision] and row.get("decision")==decision and row.get("release_authority") is False and row.get("acceptance")=="PENDING"
    ok=ok and row.get("human_independence_verified") is False and row.get("physical_validation_verified") is False and row.get("evaluator_commit")==commit_expected
    if diag is not None:ok=ok and (row.get("diagnostic") or "").startswith(diag)
    return bool(ok)
def run(repo,pin,out,pkg,cm,dreg,dexec):
    need(sys.flags.isolated and sys.flags.no_site and sys.flags.dont_write_bytecode,"isolated invocation required")
    need(not any(k.startswith(("PYTHON","GIT_","LD_","DYLD_")) for k in os.environ),"unsafe inherited environment")
    need(repo==ROOT and out.is_absolute() and not out.exists() and repo not in out.resolve().parents,"invalid output")
    need(git(repo,"rev-parse","HEAD").decode().strip()==pin and not git(repo,"status","--porcelain","--untracked-files=all","--ignored"),"source checkout")
    need(git(repo,"rev-parse",IMPL+"^{tree}").decode().strip()==IMPL_TREE,"implementation tree mismatch")
    os.environ["AUDIT_REPO"]=str(repo);sys.path.insert(0,str(repo/"research/diy-ver-017e"))
    import builder as B
    B.PKG=pkg;B.CM=cm;B.RUNS["DIY-D1-002"]=(dreg,dexec)
    out.mkdir();rows=[]
    with tempfile.TemporaryDirectory(prefix="v020d-n3-") as t:
        t=Path(t).resolve();impl=t/"impl";base=t/"base";clone(repo,impl,IMPL);clone(repo,base,BASELINE)
        ev=json.loads(git(impl,"show",IMPL+":research/diy-ver-020d/inventory.json"))["evaluator_commit"]
        n=0
        for name,(build,honest,decision,diag,calib) in AXIS.items():
            n+=1;s,a=build(t/("s%d"%n),honest)
            p,row=route(impl,IMPL,"axis",t/("o%d"%n),a);(out/(name+".stdout")).write_bytes(p.stdout);(out/(name+".stderr")).write_bytes(p.stderr)
            row.update(case=name,route="axis",expected_decision=decision,passed=judge(row,decision,diag,ev))
            if calib:
                s2,a2=build(t/("c%d"%n),False)
                q,cr=route(base,BASELINE,"axis",t/("co%d"%n),a2);s2.cleanup()
                row["calibration_020c"]=cr;row["calibration_expected"]=calib;row["calibration_ok"]=cr.get("decision")==calib
            s.cleanup();rows.append(row)
            print(name+": "+("PASS" if row["passed"] else "FAIL")+" rc="+str(row["returncode"])+" "+str(row.get("decision"))+
                  ("" if not calib else " | 020c baseline "+str(row["calibration_020c"].get("decision"))),file=sys.stderr,flush=True)
        for name,(honest,decision,diag,calib) in INTEGRATED.items():
            n+=1;c,full=S.integrated_reverse(B,t/("s%d"%n),prior_history=honest);args=full[3:];args[10]=str(t/("f%d"%n))
            p,row=route(impl,IMPL,"integrated",t/("o%d"%n),args);(out/(name+".stdout")).write_bytes(p.stdout);(out/(name+".stderr")).write_bytes(p.stderr)
            row.update(case=name,route="integrated",expected_decision=decision,passed=judge(row,decision,diag,ev))
            if decision=="BLOCKED":row["passed"]=row["passed"] and row.get("evaluator_status")=="BLOCKED_REPORTED_FAILURE" and row.get("relations")==["COSMETIC_VARIANT"]
            shutil.rmtree(c.kd,ignore_errors=True)
            c2,full2=S.integrated_reverse(B,t/("c%d"%n),prior_history=False);a2=full2[3:];a2[10]=str(t/("cf%d"%n))
            q,cr=route(base,BASELINE,"integrated",t/("co%d"%n),a2);shutil.rmtree(c2.kd,ignore_errors=True)
            row["calibration_020c"]=cr;row["calibration_expected"]=calib;row["calibration_ok"]=cr.get("decision")==calib
            rows.append(row)
            print(name+": "+("PASS" if row["passed"] else "FAIL")+" rc="+str(row["returncode"])+" "+str(row.get("decision"))+" | 020c baseline "+str(cr.get("decision")),file=sys.stderr,flush=True)
        for action,count in (("axis",3),("integrated",13)):
            n+=1;o=t/("u%d"%n)
            p=subprocess.run([sys.executable,"-I","-S","-B",str(impl/"scripts/verify.py"),str(impl),IMPL,action,str(o),*["/x"]*count],cwd=impl,env=ENV,capture_output=True)
            row={"case":"U-"+action+"-wrong-argument-count","route":action,"returncode":p.returncode,"stdout_sha256":sha(p.stdout),"stderr_sha256":sha(p.stderr),
                 "passed":p.returncode==64 and p.stdout==b"" and not o.exists()}
            rows.append(row);print(row["case"]+": "+("PASS" if row["passed"] else "FAIL"),file=sys.stderr,flush=True)
        clean=all(not git(d,"status","--porcelain","--untracked-files=all","--ignored") for d in (impl,base))
    need(git(repo,"rev-parse","HEAD").decode().strip()==pin,"source checkout changed")
    calibrated=[r for r in rows if "calibration_ok" in r]
    ok=all(r["passed"] for r in rows) and all(r["calibration_ok"] for r in calibrated) and clean
    record={"schema_version":1,"kind":"n3_supported_route_controls","checkout":pin,"implementation_commit":IMPL,"implementation_tree":IMPL_TREE,
            "calibration_baseline":BASELINE,"cases":rows,"passed":sum(r["passed"] for r in rows),"controls":len(rows),
            "calibrated":sum(r["calibration_ok"] for r in calibrated),"calibrations":len(calibrated),"clones_clean":clean,
            "status":"N3_SUPPORTED_ROUTE_CONTROLS_MATCH" if ok else "CONTROLS_FAIL","harness_sha256":sha(Path(__file__).read_bytes()),
            "scenario_sha256":sha((HERE/"scenario.py").read_bytes()),"python":sys.version,"synthetic_keys":True,"acceptance":"PENDING","release_authority":False}
    raw=(json.dumps(record,sort_keys=True,indent=2)+"\n").encode();(out/"controls.json").write_bytes(raw)
    return {k:record[k] for k in ("status","passed","controls","calibrated","calibrations","acceptance","release_authority")}|{"record_sha256":sha(raw)}
def main():
    if len(sys.argv)!=8:print("usage: n3_controls.py REPO EXPECTED_COMMIT NEW_OUTPUT PACKAGE COMMITMENT D1_REG D1_EXEC",file=sys.stderr);return 64
    try:
        r=run(Path(sys.argv[1]).resolve(),sys.argv[2],*(Path(x).absolute() for x in sys.argv[3:]))
        print(json.dumps(r,sort_keys=True));return 2 if r["status"]=="N3_SUPPORTED_ROUTE_CONTROLS_MATCH" else 1
    except (ValueError,OSError,TypeError,KeyError,subprocess.SubprocessError) as e:
        print("REJECT: "+str(e),file=sys.stderr);return 1
if __name__=="__main__":sys.exit(main())
