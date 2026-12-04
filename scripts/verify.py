"""Supported execution interface; historical entrypoints remain research artifacts."""
import sys
if __name__=="__main__" and not (sys.flags.isolated and sys.flags.no_site and sys.flags.dont_write_bytecode):
    print("REJECT: invoke with python3 -I -S -B",file=sys.stderr);sys.exit(1)
import json,os,hashlib,re,subprocess
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
PIN="f8b63c67fc369f7aa36b8d9d9dafbcdd916ac14e"
TREE="790279f802ff30a95ccf98d9f49e08d50bea9c51"
ENV={"PATH":"/usr/bin:/bin","LANG":"C.UTF-8","LC_ALL":"C.UTF-8","GIT_CONFIG_NOSYSTEM":"1","GIT_CONFIG_GLOBAL":"/dev/null","GIT_NO_REPLACE_OBJECTS":"1","GIT_ATTR_NOSYSTEM":"1"}
CHILD_ENV={k:v for k,v in ENV.items() if not k.startswith("GIT_")}
ROUTES={"regression":("research/diy-ver-015b/isolate.py",0,"ISOLATED_EXECUTION_MATCH","isolation.json"),
"claim":("research/diy-ver-015b/isolate.py",6,"ISOLATED_EXECUTION_MATCH","isolation.json"),
"fixture":("research/diy-ver-015b/isolate.py",5,"ISOLATED_EXECUTION_MATCH","isolation.json"),
"provenance":("research/diy-ver-015c/provenance.py",0,"EXACT_TEST_INVENTORY_MATCH","provenance.json"),
"integrated":("research/diy-ver-020d/current.py",14,"CURRENT_EVALUATOR_EXECUTION_MATCH","current.json"),
"axis":("research/diy-ver-020d/current.py",11,"CURRENT_EVALUATOR_EXECUTION_MATCH","current.json")}
DEPENDENCIES=("research/diy-ver-015b/isolate.py","research/diy-ver-015c/provenance.py","research/diy-ver-015c/driver.py","research/diy-ver-015c/inventory.json")
# DIY-VER-020c (N1): current-evaluator launcher, runner and module inventory, pinned separately so the
# VER-020b boundary pin above is unchanged.
# DIY-VER-020d (N3): registered successor pins. The launcher/runner bytes equal VER-020c's; the 020d
# inventory pins the successor evaluator commit (axis020d, integrate020d). VER-020c's own pins were
# c672e83d2141def453ee2bf10168ac13fe533cbe (tree 3195beb955e83e06c7a71e6b9b7330b91cdc5883) with evaluator
# 41caeb93c627b9fda8eb1660f1fe528e193961ec (tree c59c7f94bb602766d7453916e737b9d2f9bc31b9); both unchanged.
CURRENT_PIN="1aa2991e81623eb4b81a2c7f26a0700491de519f"
CURRENT_TREE="5f8f44613003587628438aebf78dbb60bb93ea28"
CURRENT_DEPENDENCIES=("research/diy-ver-020d/current.py","research/diy-ver-020d/runner.py","research/diy-ver-020d/inventory.json")
EVALUATOR="a7f59bb5952ed9bc0df432758e4f095de19f38cf"
EVALUATOR_TREE="1f3be12176b583d008ed8215bd1970600503d515"
EVALUATOR_ROUTES=("integrated","axis")
EVALUATOR_PATHS={"integrated":(0,1,2,3,5,6,8,9,10,11),"axis":(0,1,3,4,6,7,8)}
# Supported-route exit for each evaluator decision. Exit 0 is a scoped key-quorum resolution, never release.
DECISION_EXIT={"RESOLVED":0,"PENDING":2,"BLOCKED":3,"REJECTED":1}
EVALUATOR_EXIT={"RESOLVED":0,"PENDING":2,"BLOCKED":3,"REJECTED":1}
FALSE_FLAGS=("release_authority","human_independence_verified","physical_validation_verified","semantic_validity_verified","operator_authenticated","historical_execution_authenticity_verified")
def need(ok,msg):
    if not ok:raise ValueError(msg)
def sha(b):return hashlib.sha256(b).hexdigest()
def git(repo,*args):
    return subprocess.run(["/usr/bin/git","--no-replace-objects","-c","core.fsmonitor=false","-c","core.hooksPath=/dev/null","-C",str(repo),*args],env=ENV,check=True,capture_output=True,timeout=120).stdout
# DIY-VER-020b: repository-local metadata preflight. Runs before any Git command touches the
# checkout, because status and the pinned boundary children can execute repository-configured commands.
CONFIG_KEYS=re.compile(r"core\.(repositoryformatversion|filemode|bare|logallrefupdates|ignorecase|precomposeunicode|symlinks)|remote\..+\.(url|fetch)|branch\..+\.(remote|merge)|user\.(name|email)")
FORBIDDEN_METADATA=("commondir","gitdir","config.worktree","shallow","modules","info/grafts","objects/info/alternates","objects/info/http-alternates")
def regular(p,name):need(p.is_file() and not p.is_symlink(),"repository metadata: nonregular "+name)
def preflight(repo):
    g=repo/".git"
    need(g.is_dir() and not g.is_symlink(),"repository metadata: .git must be a directory")
    for n in ("","info","objects","objects/info"):
        d=g/n if n else g
        if d.exists() or d.is_symlink():
            need(d.is_dir() and not d.is_symlink(),"repository metadata: nonregular "+(n or ".git"))
            need(not any(x.is_symlink() for x in d.iterdir()),"repository metadata: symlink in "+(n or ".git"))
    for n in FORBIDDEN_METADATA:need(not os.path.lexists(g/n),"repository metadata: "+n)
    regular(g/"config","config");fingerprint={"config":sha((g/"config").read_bytes()),"info/attributes":None}
    a=g/"info"/"attributes"
    if os.path.lexists(a):
        regular(a,"info/attributes");raw=a.read_bytes()
        need(all(not x.strip() or x.lstrip().startswith(b"#") for x in raw.splitlines()),"repository metadata: info/attributes")
        fingerprint["info/attributes"]=sha(raw)
    listing=subprocess.run(["/usr/bin/git","config","--file",str(g/"config"),"--no-includes","--null","--list"],cwd="/",env=ENV,check=True,capture_output=True,timeout=120).stdout
    values={}
    for item in listing.split(b"\0"):
        if not item:continue
        key,_,value=item.partition(b"\n");key=key.decode("utf-8")
        need(CONFIG_KEYS.fullmatch(key) is not None,"repository config key: "+key)
        values.setdefault(key,[]).append(value)
    need(values.get("core.repositoryformatversion",[b"0"])[-1] in (b"0",b"1"),"repository config value: core.repositoryformatversion")
    need(all(v.lower() in (b"false",b"no",b"off",b"0") for v in values.get("core.bare",[])),"repository config value: core.bare")
    need(git(repo,"rev-parse","--absolute-git-dir").decode().strip()==str(g),"git directory redirected")
    need(git(repo,"rev-parse","--show-toplevel").decode().strip()==str(repo),"worktree redirected")
    for row in git(repo,"ls-files","-s","-z").split(b"\0"):
        if row:
            mode,_,stage=row.split(b"\t",1)[0].split()
            need(mode!=b"160000" and stage==b"0","index gitlink or unmerged entry")
    return fingerprint
def plan(repo,pin,action,out,args):
    need(re.fullmatch("[0-9a-f]{40}",pin) is not None,"full checkout commit required")
    need(action in ROUTES,"unsupported action")
    script,count,status,record=ROUTES[action]
    need(len(args)==count,"argument count")
    indices={"claim":(0,1,4),"fixture":(0,1,3,4),**EVALUATOR_PATHS}.get(action,())
    need(all(Path(args[i]).is_absolute() for i in indices),"absolute input paths required")
    need(out.is_absolute() and not out.exists() and not out.is_symlink(),"new absolute output required")
    need(repo not in (out.resolve(),*out.resolve().parents),"output inside repository")
    cmd=[sys.executable,"-I","-S","-B",str(repo/script),str(repo),pin]
    if action!="provenance":cmd.append(action)
    return cmd+[str(out),*args]
def check_boundary(repo,pin):
    need(repo==ROOT,"invoke from intended checkout")
    fingerprint=preflight(repo)
    need(git(repo,"cat-file","-t",pin).strip()==b"commit","checkout not commit")
    need(git(repo,"rev-parse","HEAD").decode().strip()==pin,"checkout pin mismatch")
    need(not git(repo,"status","--porcelain=v1","-z","--untracked-files=all","--ignored"),"dirty or ignored checkout")
    need(all(x.startswith(b"H ") for x in git(repo,"ls-files","-v","-z").split(b"\0") if x),"flagged index")
    need(git(repo,"rev-parse",PIN+"^{tree}").decode().strip()==TREE,"boundary tree mismatch")
    for n in DEPENDENCIES:
        p=repo/n
        need(p.is_file() and not p.is_symlink() and all(not q.is_symlink() for q in p.parents),"nonregular boundary file")
        need(p.read_bytes()==git(repo,"show",PIN+":"+n),"boundary bytes mismatch: "+n)
    need(git(repo,"cat-file","-t",CURRENT_PIN).strip()==b"commit","current boundary pin not commit")
    need(git(repo,"rev-parse",CURRENT_PIN+"^{tree}").decode().strip()==CURRENT_TREE,"current boundary tree mismatch")
    for n in CURRENT_DEPENDENCIES:
        p=repo/n
        need(p.is_file() and not p.is_symlink() and all(not q.is_symlink() for q in p.parents),"nonregular boundary file")
        need(p.read_bytes()==git(repo,"show",CURRENT_PIN+":"+n),"boundary bytes mismatch: "+n)
    return fingerprint
def validate_result(action,raw,out):
    script,count,status,record=ROUTES[action]
    rows=[json.loads(line) for line in raw.splitlines() if line.startswith(b"{")]
    need(rows and all(type(x) is dict for x in rows),"missing result")
    expected_count=1 if action in ("provenance",*EVALUATOR_ROUTES) else 2
    need(len(rows)==expected_count,"result inventory mismatch")
    result=rows[-1]
    need(result.get("status")==status and result.get("acceptance")=="PENDING" and result.get("release_authority") is False,"unexpected result")
    if action!="provenance":need(result.get("action")==action,"action mismatch")
    p=out/record
    need(p.is_file() and not p.is_symlink(),"missing boundary record")
    digest=sha(p.read_bytes())
    need(result.get("record_sha256")==digest,"boundary record digest mismatch")
    if action in EVALUATOR_ROUTES:validate_evaluation(action,result,p.read_bytes())
    return digest
def validate_evaluation(action,result,raw):
    """Decision vocabulary and authority of a current-evaluator record; never release authority."""
    rec=json.loads(raw)
    need(type(rec) is dict and rec.get("kind")=="current_evaluator_supported_execution","evaluation record kind")
    d=result.get("decision")
    need(d in DECISION_EXIT and rec.get("decision")==d,"evaluation decision mismatch")
    need(result.get("evaluator_exit")==EVALUATOR_EXIT[d]==rec.get("evaluator_exit"),"evaluation exit mismatch")
    need(rec.get("action")==action and rec.get("evaluator_commit")==EVALUATOR and rec.get("evaluator_tree")==EVALUATOR_TREE,"evaluation identity mismatch")
    need(rec.get("acceptance")=="PENDING" and all(rec.get(k) is False for k in FALSE_FLAGS),"evaluation authority")
    need(rec.get("resolution_scope")==("REQUIRED_KEY_QUORUMS_ONLY" if d=="RESOLVED" else None),"resolution scope")
def run(repo,pin,action,out,args):
    need(sys.flags.isolated and sys.flags.no_site and sys.flags.dont_write_bytecode,"isolated invocation required")
    need(not any(k.startswith(("PYTHON","GIT_","LD_","DYLD_")) for k in os.environ),"unsafe inherited environment")
    cmd=plan(repo,pin,action,out,args)
    fingerprint=check_boundary(repo,pin)
    p=subprocess.run(cmd,cwd=repo,env=CHILD_ENV,capture_output=True,timeout=1200)
    sys.stderr.buffer.write(p.stderr)
    need(p.returncode==2,"boundary execution rejected")
    need(check_boundary(repo,pin)==fingerprint,"repository metadata changed")
    digest=validate_result(action,p.stdout,out)
    record={"schema_version":1,"status":"SUPPORTED_EXECUTION_MATCH","action":action,"checkout":pin,"boundary_commit":PIN,"boundary_tree":TREE,"boundary_record_sha256":digest,"stdout_sha256":sha(p.stdout),"stderr_sha256":sha(p.stderr),"entrypoint_sha256":sha(Path(__file__).read_bytes()),"acceptance":"PENDING","release_authority":False}
    extra={}
    if action in EVALUATOR_ROUTES:
        result=json.loads([x for x in p.stdout.splitlines() if x.startswith(b"{")][-1])
        extra=dict(decision=result["decision"],evaluator_exit=result["evaluator_exit"])
        record.update(extra,current_boundary_commit=CURRENT_PIN,current_boundary_tree=CURRENT_TREE,evaluator_commit=EVALUATOR,evaluator_tree=EVALUATOR_TREE,
                      human_independence_verified=False,physical_validation_verified=False,semantic_validity_verified=False)
    raw=(json.dumps(record,sort_keys=True,indent=2)+"\n").encode()
    with (out/"entrypoint.json").open("xb") as f:f.write(raw)
    return dict(status=record["status"],action=action,record_sha256=sha(raw),acceptance="PENDING",release_authority=False,**extra)
def main(argv):
    if len(argv)<5:
        print("usage: verify.py REPO EXPECTED_COMMIT ACTION ABSOLUTE_NEW_OUTPUT [ARGS...]",file=sys.stderr);return 64
    try:
        repo,pin,action,out,*args=argv[1:]
        # DIY-VER-020d: an incorrect argument count on an evaluator route is a usage error (64), reported
        # before any boundary work, matching the evaluators' own usage contract. Other routes are unchanged.
        if action in EVALUATOR_ROUTES and len(args)!=ROUTES[action][1]:
            print("usage: verify.py REPO EXPECTED_COMMIT "+action+" ABSOLUTE_NEW_OUTPUT followed by "+str(ROUTES[action][1])+" evaluator arguments (got "+str(len(args))+")",file=sys.stderr)
            return 64
        r=run(Path(repo).resolve(),pin,action,Path(out),args)
        print(json.dumps(r,sort_keys=True))
        return DECISION_EXIT[r["decision"]] if action in EVALUATOR_ROUTES else 2
    except (ValueError,OSError,TypeError,KeyError,subprocess.SubprocessError) as e:
        print("REJECT: "+str(e),file=sys.stderr);return 1
if __name__=="__main__":sys.exit(main(sys.argv))
