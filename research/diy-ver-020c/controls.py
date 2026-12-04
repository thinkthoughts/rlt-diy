"""DIY-VER-020c N1 CLI controls through the real scripts/verify.py of the implementation commit.

Each case prepares a disposable clone of IMPL (optionally with a new local commit), plants a module
or modification, and runs the supported route. Every planted module appends to a sentinel file when
executed. A case passes only when the supported route produces exactly the expected outcome and the
sentinel is empty. Calibration runs the historical evaluator directly (python3 -I -S -B
research/diy-ver-017e/<evaluator>.py) in the same prepared clone to show whether the plant is live
outside the supported boundary.

    controls.py REPO EXPECTED_COMMIT NEW_OUTPUT PACKAGE COMMITMENT D1_REGISTRATION D1_EXECUTION
"""
import sys
if __name__=="__main__" and not (sys.flags.isolated and sys.flags.no_site and sys.flags.dont_write_bytecode):
    print("REJECT: use -I -S -B",file=sys.stderr);sys.exit(1)
import hashlib,json,os,shutil,subprocess,tempfile
from pathlib import Path
HERE=Path(__file__).resolve().parent;ROOT=HERE.parents[1]
IMPL="aaf8439cccca509db9384189966ead816a1fa42c"
IMPL_TREE="e9071d7d6357cffa7d3978cb287c8421ce5e5be1"
PINS=("41caeb93c627b9fda8eb1660f1fe528e193961ec","fb8910a334b1d4ef7da0202683def9a5f93e8ad3","8c1eff6df4dcdec7007449e6b8704de12b4d9f66",
      "5099cf7cabb073fb6fb60a2e086f78087aa366f7","14541fdc1377c31982d96d7f226a101b1fa25ba9","87c66477c51d3e33adee74c03ebace8bb2a136ff",
      "f8b63c67fc369f7aa36b8d9d9dafbcdd916ac14e","c672e83d2141def453ee2bf10168ac13fe533cbe")
ENV={"PATH":"/usr/bin:/bin","LANG":"C.UTF-8","LC_ALL":"C.UTF-8","GIT_CONFIG_NOSYSTEM":"1","GIT_CONFIG_GLOBAL":"/dev/null","GIT_NO_REPLACE_OBJECTS":"1"}
CHILD_ENV={"PATH":"/usr/bin:/bin","LANG":"C.UTF-8","LC_ALL":"C.UTF-8"}
REJECT_DIAG="operator key absent from author keys"
# case: (route, setup, expected kind, expected value, calibration expected live)
#   kind "boundary": exit 1, empty stdout, exact final stderr line, no output directory
#   kind "decision": supported execution; exit and decision as pristine; diagnostic where REJECTED
CASES={
 "P-01-pristine-integrated":("integrated",None,"decision",("REJECTED",1,REJECT_DIAG),None),
 "P-02-pristine-axis":("axis",None,"decision",("RESOLVED",0,None),None),
 "N1-01-original-untracked-011a-separation":("integrated",("untracked","research/diy-ver-011a/separation.py","stub"),"boundary","dirty or ignored checkout",True),
 "N1-02-ignored-011a-separation":("integrated",("ignored","research/diy-ver-011a/separation.py","stub"),"boundary","dirty or ignored checkout",True),
 "N1-03-committed-011a-separation":("integrated",("commit","research/diy-ver-011a/separation.py","stub"),"decision",("REJECTED",1,REJECT_DIAG),True),
 "N1-04-committed-015b-separation":("integrated",("commit","research/diy-ver-015b/separation.py","stub"),"decision",("REJECTED",1,REJECT_DIAG),True),
 "N1-05-committed-010a-separation":("integrated",("commit","research/diy-ver-010a/separation.py","stub"),"decision",("REJECTED",1,REJECT_DIAG),True),
 "N1-06-committed-005-freshness":("integrated",("commit","research/diy-ver-005/freshness.py","copy:research/diy-ver-017e/freshness.py"),"decision",("REJECTED",1,REJECT_DIAG),True),
 "N1-07-committed-007-category":("integrated",("commit","research/diy-ver-007/category.py","copy:research/diy-ver-017e/category.py"),"decision",("REJECTED",1,REJECT_DIAG),True),
 "N1-08-axis-committed-pyc-017e-freshness":("axis",("commit-pyc","research/diy-ver-017e/freshness.py","prepend"),"decision",("RESOLVED",0,None),True),
 "N1-09-axis-untracked-pyc-017e-evidence017a":("axis",("untracked-pyc","research/diy-ver-017e/evidence017a.py","prepend"),"boundary","dirty or ignored checkout",True),
 "N1-10-committed-pyc-017e-separation":("integrated",("commit-pyc","research/diy-ver-017e/separation.py","stub"),"decision",("REJECTED",1,REJECT_DIAG),True),
 "S-01-modified-017e-separation":("integrated",("modify","research/diy-ver-017e/separation.py","stub"),"boundary","boundary execution rejected",True),
 "S-02-modified-005-review":("integrated",("modify","research/diy-ver-005/review.py","prepend"),"boundary","boundary execution rejected",True),
 "S-03-axis-modified-017e-decision":("axis",("modify","research/diy-ver-017e/decision.py","prepend"),"boundary","boundary execution rejected",True),
 "S-04-modified-020c-runner":("integrated",("modify","research/diy-ver-020c/runner.py","prepend"),"boundary","boundary bytes mismatch: research/diy-ver-020c/runner.py",False),
 "S-05-modified-020c-inventory":("integrated",("inventory",None,None),"boundary","boundary bytes mismatch: research/diy-ver-020c/inventory.json",False),
 "S-06-modified-020c-current":("axis",("modify","research/diy-ver-020c/current.py","prepend"),"boundary","boundary bytes mismatch: research/diy-ver-020c/current.py",False),
 "S-07-pythonpath-shadow":("integrated",("pythonpath","separation.py","stub"),"boundary","unsafe inherited environment",False),
 "B-01-axis-n2-info-attributes":("axis",("n2",None,None),"boundary","repository metadata: info/attributes",False),
}
# Launcher diagnostics expected (as a stderr line) for source-identity cases that reach current.py.
LAUNCHER={"S-01-modified-017e-separation":"REJECT: checkout module differs from pinned inventory: separation",
          "S-02-modified-005-review":"REJECT: checkout module differs from pinned inventory: review",
          "S-03-axis-modified-017e-decision":"REJECT: checkout module differs from pinned inventory: decision"}
def need(ok,msg):
    if not ok:raise ValueError(msg)
def sha(b):return hashlib.sha256(b).hexdigest()
def git(repo,*a):
    return subprocess.run(["/usr/bin/git","--no-replace-objects","-c","core.fsmonitor=false","-c","core.hooksPath=/dev/null","-C",str(repo),*a],
                          env=ENV,check=True,capture_output=True,timeout=300).stdout
def commit(dest,msg):
    git(dest,"add","-A");git(dest,"-c","user.name=Control","-c","user.email=control@example.invalid","-c","commit.gpgsign=false","commit","-qm",msg)
def clone(repo,dest):
    git(repo,"clone","-q","--no-local","--no-checkout",str(repo),str(dest))
    git(dest,"checkout","-q","--detach",IMPL)
    git(dest,"fetch","-q","--no-tags",str(repo),*PINS)
def body(dest,kind,sentinel,name):
    line=("open(%r,'a').write(%r)\n"%(str(sentinel),name+";")).encode()
    if kind=="stub":return line+b"def check(*a,**k):return None\n"
    if kind=="prepend":return line+(dest/name).read_bytes()
    if kind.startswith("copy:"):return line+(dest/kind[5:]).read_bytes()
    raise ValueError("body kind")
def setup(spec,dest,work,sentinel):
    env={}
    if spec is None:return env
    mode,path,kind=spec
    if mode=="untracked":(dest/path).write_bytes(body(dest,kind,sentinel,path))
    elif mode=="ignored":
        (dest/".gitignore").write_text(path+"\n");commit(dest,"control: ignore rule")
        (dest/path).write_bytes(body(dest,kind,sentinel,path))
    elif mode in ("commit","modify"):
        (dest/path).write_bytes(body(dest,kind,sentinel,path));commit(dest,"control: "+path)
    elif mode in ("commit-pyc","untracked-pyc"):
        # Unchecked-hash bytecode for a tracked source: the default import system uses it even under -B.
        import importlib.util,py_compile
        src=dest/path;planted=work/"planted.py";planted.write_bytes(body(dest,kind,sentinel,path))
        target=Path(importlib.util.cache_from_source(str(src)));target.parent.mkdir(exist_ok=True)
        py_compile.compile(str(planted),cfile=str(target),dfile=str(src),doraise=True,invalidation_mode=py_compile.PycInvalidationMode.UNCHECKED_HASH)
        if mode=="commit-pyc":git(dest,"add","-f",str(target.relative_to(dest)));commit(dest,"control: bytecode "+path)
    elif mode=="inventory":
        p=dest/"research/diy-ver-020c/inventory.json";x=json.loads(p.read_text())
        x["modules"]["separation"]["path"]="research/diy-ver-011a/separation.py";p.write_text(json.dumps(x,indent=2,sort_keys=True)+"\n")
        (dest/"research/diy-ver-011a/separation.py").write_bytes(body(dest,"stub",sentinel,"separation"));commit(dest,"control: inventory redirect")
    elif mode=="pythonpath":
        d=work/"pythonpath";d.mkdir();(d/path).write_bytes(body(dest,kind,sentinel,path));env["PYTHONPATH"]=str(d)
    elif mode=="n2":
        clean="sh -c 'printf x >> "+str(sentinel)+"; cat'"
        git(dest,"config","--file",str(dest/".git/config"),"filter.n2.clean",clean)
        (dest/".git/info/attributes").write_text("* filter=n2\n")
        for p in dest.rglob("*.py"):
            if ".git" not in p.relative_to(dest).parts:os.utime(p,None)
    else:raise ValueError("setup mode")
    return env
def scenario(B,out,action):
    req=sorted(B.profiles.MINIMUM["software"])
    c=B.build(out,reviews=[(n,a,"PASS") for a in req for n in (0,1)],operator_as_reviewer=0,author_keys="unrelated")
    ap=c.root/"axis-policy.json";cp=B.review.parse(c.new[1]);rp=c.out/"trusted-reference.json"
    raw=B.W(rp,dict(schema_version=1,stream_id=cp["stream_id"],event_count=cp["event_count"],checkpoint_sha256=sha(c.new[1]),axis_policy_sha256=sha(ap.read_bytes())))
    ref=[str(rp),sha(raw),cp["stream_id"]]
    if action=="integrated":
        full=c.argv();full[0]="integrate017e.py";full.extend(ref);return c,full[3:],full   # route args drop script,"evaluate",REPO
    args=[str(c.rv),str(ap),sha(ap.read_bytes()),str(c.out/"old-history.json"),str(c.out/"old-checkpoint.json"),c.old[2],
          str(c.out/"new-history.json"),str(c.out/"new-checkpoint.json"),*ref]
    return c,args,["axis017e.py","evaluate",*args]
def case_run(repo,B,out,name):
    action,spec,kind,expected,live=CASES[name]
    with tempfile.TemporaryDirectory(prefix="v020c-") as t:
        work=Path(t).resolve();dest=work/"repo";clone(repo,dest);sentinel=work/"sentinel"
        env=setup(spec,dest,work,sentinel)
        head=git(dest,"rev-parse","HEAD").decode().strip()
        c,args,direct=scenario(B,work/"scenario",action)
        if action=="integrated":args[10]=str(work/"fresh-route")
        output=work/"output"
        cmd=[sys.executable,"-I","-S","-B",str(dest/"scripts/verify.py"),str(dest),head,action,str(output),*args]
        p=subprocess.run(cmd,cwd=dest,env={**CHILD_ENV,**env},capture_output=True,timeout=1800)
        count=len(sentinel.read_bytes()) if sentinel.exists() else 0
        (out/(name+".stdout")).write_bytes(p.stdout);(out/(name+".stderr")).write_bytes(p.stderr)
        last=p.stderr.decode("utf-8","replace").strip().splitlines()[-1:] or [""]
        row={"case":name,"route":action,"input_commit":head,"returncode":p.returncode,"sentinel_executions":count,
             "stdout_sha256":sha(p.stdout),"stderr_sha256":sha(p.stderr),"stderr_last":last[0]}
        if kind=="boundary":
            ok=p.returncode==1 and p.stdout==b"" and last[0]=="REJECT: "+expected and not output.exists() and count==0
            if name in LAUNCHER:ok=ok and LAUNCHER[name] in p.stderr.decode("utf-8","replace").splitlines()
        else:
            d,code,diag=expected
            try:r=json.loads(p.stdout)
            except ValueError:r={}
            rec=json.loads((output/"current.json").read_text()) if (output/"current.json").is_file() else {}
            mods=json.loads((output/"modules.json").read_text()) if (output/"modules.json").is_file() else {}
            ok=(p.returncode==code and r.get("status")=="SUPPORTED_EXECUTION_MATCH" and r.get("decision")==d and
                r.get("release_authority") is False and r.get("acceptance")=="PENDING" and rec.get("decision")==d and
                rec.get("diagnostic")==diag and rec.get("input_commit")==head and rec.get("release_authority") is False and
                rec.get("human_independence_verified") is False and rec.get("physical_validation_verified") is False and
                mods.get("status")=="PINNED_MODULE_CORRESPONDENCE" and mods.get("outside_modules")==[] and count==0)
            if spec and spec[0]=="commit-pyc":
                stem=Path(spec[1]).stem;m=mods.get("loaded_modules",{}).get(stem,{})
                ok=ok and m.get("path","").endswith(spec[1]);row["planted_module_loaded_from"]=m.get("path","not loaded")
            if spec and spec[0]=="commit":
                planted=Path(spec[1]).stem
                ok=ok and all(not v["path"].endswith(spec[1]) for v in mods.get("loaded_modules",{}).values())
                row["planted_module_loaded_from"]=mods.get("loaded_modules",{}).get(planted,{}).get("path","not loaded")
            row.update(decision=r.get("decision"),diagnostic=rec.get("diagnostic"),record_sha256=r.get("record_sha256"))
        row["passed"]=bool(ok)
        # Calibration: the historical unsupported invocation in the same prepared clone.
        if live is not None and spec and spec[0] not in ("inventory","pythonpath","n2"):
            if sentinel.exists():sentinel.unlink()
            d=list(direct);d[0]=str(dest/"research/diy-ver-017e"/d[0])
            if action=="integrated":d[2]=str(dest);d[13]=str(work/"fresh-direct")
            q=subprocess.run([sys.executable,"-I","-S","-B",*d],cwd=dest,env=CHILD_ENV,capture_output=True,timeout=1800)
            n=len(sentinel.read_bytes()) if sentinel.exists() else 0
            try:sep=json.loads(q.stdout).get("operator_credential_separation_verified")
            except ValueError:sep=None
            row["calibration"]={"returncode":q.returncode,"sentinel_executions":n,"operator_credential_separation_verified":sep,
                                "stdout_sha256":sha(q.stdout),"stderr_sha256":sha(q.stderr)}
            (out/(name+".calibration.stdout")).write_bytes(q.stdout);(out/(name+".calibration.stderr")).write_bytes(q.stderr)
            row["calibration_live"]=n>0
        row["calibration_expected_live"]=live
        row["calibration_ok"]=(row.get("calibration_live") is True) if live else True
        shutil.rmtree(c.kd,ignore_errors=True)
        return row
def run(repo,pin,out,pkg,cm,dreg,dexec):
    need(sys.flags.isolated and sys.flags.no_site and sys.flags.dont_write_bytecode,"isolated invocation required")
    need(not any(k.startswith(("PYTHON","GIT_","LD_","DYLD_")) for k in os.environ),"unsafe inherited environment")
    need(out.is_absolute() and not out.exists() and not out.is_symlink() and repo not in out.resolve().parents,"invalid output")
    need(git(repo,"rev-parse","HEAD").decode().strip()==pin and not git(repo,"status","--porcelain","--untracked-files=all","--ignored"),"source checkout")
    need(git(repo,"rev-parse",IMPL+"^{tree}").decode().strip()==IMPL_TREE,"implementation tree mismatch")
    os.environ["AUDIT_REPO"]=str(repo);sys.path.insert(0,str(repo/"research/diy-ver-017e"))
    import builder as B
    B.PKG=pkg;B.CM=cm;B.RUNS["DIY-D1-002"]=(dreg,dexec)
    out.mkdir();rows=[]
    for name in CASES:
        r=case_run(repo,B,out,name);rows.append(r)
        print(name+": "+("PASS" if r["passed"] else "FAIL")+" rc="+str(r["returncode"])+" sentinel="+str(r["sentinel_executions"])+
              ("" if "calibration" not in r else " | calibration rc="+str(r["calibration"]["returncode"])+" sentinel="+str(r["calibration"]["sentinel_executions"])),file=sys.stderr,flush=True)
    need(git(repo,"rev-parse","HEAD").decode().strip()==pin and not git(repo,"status","--porcelain","--untracked-files=all","--ignored"),"source checkout changed")
    ok=all(r["passed"] and r["calibration_ok"] for r in rows)
    record={"schema_version":1,"kind":"n1_current_evaluator_boundary_controls","checkout":pin,"implementation_commit":IMPL,"implementation_tree":IMPL_TREE,
            "git":git(repo,"--version").decode().strip(),"python":sys.version,"interpreter":sys.executable,"cases":rows,
            "passed":sum(r["passed"] for r in rows),"controls":len(rows),"calibrated":sum(r["calibration_ok"] for r in rows),
            "status":"N1_BOUNDARY_CONTROLS_MATCH" if ok else "CONTROLS_FAIL","harness_sha256":sha(Path(__file__).read_bytes()),
            "synthetic_keys":True,"acceptance":"PENDING","release_authority":False,"operator_authenticated":False}
    raw=(json.dumps(record,sort_keys=True,indent=2)+"\n").encode();(out/"controls.json").write_bytes(raw)
    return {k:record[k] for k in ("status","passed","controls","calibrated","acceptance","release_authority")}|{"record_sha256":sha(raw)}
def main():
    if len(sys.argv)!=8:print("usage: controls.py REPO EXPECTED_COMMIT NEW_OUTPUT PACKAGE COMMITMENT D1_REG D1_EXEC",file=sys.stderr);return 64
    try:
        r=run(Path(sys.argv[1]).resolve(),sys.argv[2],*(Path(x).absolute() for x in sys.argv[3:]))
        print(json.dumps(r,sort_keys=True));return 2 if r["status"]=="N1_BOUNDARY_CONTROLS_MATCH" else 1
    except (ValueError,OSError,TypeError,KeyError,subprocess.SubprocessError) as e:
        print("REJECT: "+str(e),file=sys.stderr);return 1
if __name__=="__main__":sys.exit(main())
