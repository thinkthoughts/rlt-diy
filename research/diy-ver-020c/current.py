"""DIY-VER-020c supported launcher for the current (017e) integrated and axis evaluators.

Supported only through scripts/verify.py, which checks this file, runner.py and inventory.json
against their pinned commit before running it. Usage:

    current.py REPO EXPECTED_CHECKOUT ACTION OUTPUT ARGS...
      integrated: PACKAGE COMMITMENT INPUTS POLICY ANCHOR OLD_HISTORY OLD_CHECKPOINT OLD_ANCHOR
                  NEW_HISTORY NEW_CHECKPOINT FRESH_OUTPUT TRUSTED_REFERENCE TRUSTED_SHA256 STREAM
      axis:       INPUTS POLICY ANCHOR OLD_HISTORY OLD_CHECKPOINT OLD_ANCHOR NEW_HISTORY
                  NEW_CHECKPOINT TRUSTED_REFERENCE TRUSTED_SHA256 STREAM

The evaluator never runs from the caller's checkout. The pinned commits named in inventory.json are
fetched into a new object store, the evaluator commit is checked out there, every inventory file is
compared with its pinned blob and SHA-256, and runner.py executes the evaluator with an import system
that admits only those verified bytes plus the standard library. The integrated evaluator receives
the materialized repository, never a caller-supplied one.

Exit 2: supported execution matched; the evaluator decision (REJECTED, PENDING, BLOCKED, RESOLVED)
is reported in the result and record. Exit 1: launcher rejection. Exit 64: usage.
A RESOLVED decision is a scoped key-quorum result: acceptance stays PENDING and release authority
false; human independence, semantic validity and physical validation stay unverified.
"""
import sys
if __name__=="__main__" and not (sys.flags.isolated and sys.flags.no_site and sys.flags.dont_write_bytecode):
    print("REJECT: invoke with python3 -I -S -B",file=sys.stderr);sys.exit(1)
import hashlib,json,os,re,subprocess,tempfile
from pathlib import Path

HERE=Path(__file__).resolve().parent
GIT="/usr/bin/git"
ENV={"PATH":"/usr/bin:/bin","LANG":"C.UTF-8","LC_ALL":"C.UTF-8","GIT_CONFIG_NOSYSTEM":"1",
     "GIT_CONFIG_GLOBAL":"/dev/null","GIT_NO_REPLACE_OBJECTS":"1","GIT_ATTR_NOSYSTEM":"1"}
CHILD_ENV={"PATH":"/usr/bin:/bin","LANG":"C.UTF-8","LC_ALL":"C.UTF-8"}
VIOLATION=70
CODES={"REQUIRED_KEY_QUORUMS_RESOLVED":0,"PENDING_REQUIRED_QUORUMS":2,"BLOCKED_REPORTED_FAILURE":3}
DECISIONS={0:"RESOLVED",2:"PENDING",3:"BLOCKED",1:"REJECTED"}
# Path-valued argument positions (after REPO/COMMIT/ACTION/OUTPUT) and the fresh-output position.
PATHS={"integrated":(0,1,2,3,5,6,8,9,10,11),"axis":(0,1,3,4,6,7,8)}
FRESH={"integrated":10}
MUST_BE_FALSE=("release_authority","human_independence_verified","semantic_validity_verified",
    "distinct_human_reviewers_verified","independent_judgment_verified","independent_acceptance_verified",
    "historical_execution_authenticity_verified","checkpoint_freshness_verified","semantic_status_verified",
    "operator_authenticated","physical_validation_verified","execution_authenticity_verified")

def need(ok,msg):
    if not ok:raise ValueError(msg)
def sha(b):return hashlib.sha256(b).hexdigest()
def hex40(s):return type(s) is str and re.fullmatch("[0-9a-f]{40}",s) is not None
def hex64(s):return type(s) is str and re.fullmatch("[0-9a-f]{64}",s) is not None
def git(repo,*args):
    return subprocess.run([GIT,"--no-replace-objects","-c","core.fsmonitor=false","-c","core.hooksPath=/dev/null",
        "-C",str(repo),*args],env=ENV,check=True,capture_output=True,timeout=300).stdout

def strict_json(raw):
    def pairs(xs):
        d={}
        for k,v in xs:
            need(k not in d,"duplicate JSON key");d[k]=v
        return d
    def const(x):raise ValueError("nonfinite JSON number")
    return json.loads(raw,object_pairs_hook=pairs,parse_constant=const)

def load_inventory(raw):
    inv=strict_json(raw)
    need(type(inv) is dict and set(inv)=={"schema_version","kind","evaluator_commit","evaluator_tree",
         "fetch_pins","modules","routes","derivation"},"inventory schema")
    need(inv["schema_version"]==1 and inv["kind"]=="current_evaluator_module_inventory","inventory version")
    need(hex40(inv["evaluator_commit"]) and hex40(inv["evaluator_tree"]),"inventory evaluator identity")
    pins=inv["fetch_pins"]
    need(type(pins) is list and pins and all(hex40(p) for p in pins) and len(set(pins))==len(pins)
         and inv["evaluator_commit"] in pins,"inventory pins")
    mods=inv["modules"];need(type(mods) is dict and mods,"inventory modules")
    paths=set()
    for n,m in mods.items():
        need(re.fullmatch("[A-Za-z_][A-Za-z0-9_]*",n) is not None,"inventory module name")
        need(type(m) is dict and set(m)=={"path","blob","sha256"} and hex40(m["blob"]) and hex64(m["sha256"]),"inventory module entry")
        p=m["path"]
        need(type(p) is str and p.startswith("research/") and p.endswith(".py") and
             all(x not in ("",".","..",".git") for x in p.split("/")) and p not in paths,"inventory module path")
        paths.add(p)
    routes=inv["routes"];need(type(routes) is dict and set(routes)=={"integrated","axis"},"inventory routes")
    for r,spec in routes.items():
        need(type(spec) is dict and set(spec)=={"main","arguments","modules"},"inventory route schema")
        need(spec["main"] in mods and type(spec["arguments"]) is int,"inventory route main")
        need(type(spec["modules"]) is list and len(set(spec["modules"]))==len(spec["modules"]) and
             all(n in mods and n!=spec["main"] for n in spec["modules"]),"inventory route modules")
    return inv

def check_source(repo,pin,inv):
    need(git(repo,"rev-parse","HEAD").decode().strip()==pin,"checkout pin mismatch")
    need(not git(repo,"status","--porcelain=v1","-z","--untracked-files=all","--ignored"),"dirty or ignored checkout")
    need(all(x.startswith(b"H ") for x in git(repo,"ls-files","-v","-z").split(b"\0") if x),"flagged index")
    ev=inv["evaluator_commit"]
    for p in inv["fetch_pins"]:need(git(repo,"cat-file","-t",p).strip()==b"commit","pinned object is not a commit: "+p)
    need(git(repo,"rev-parse",ev+"^{tree}").decode().strip()==inv["evaluator_tree"],"evaluator tree mismatch")
    for n,m in sorted(inv["modules"].items()):
        row=git(repo,"ls-tree",ev,"--",m["path"]).split()
        need(len(row)==4 and row[0]==b"100644" and row[1]==b"blob" and row[2].decode()==m["blob"],"pinned module blob mismatch: "+n)
        raw=git(repo,"cat-file","blob",m["blob"]);need(sha(raw)==m["sha256"],"pinned module digest mismatch: "+n)
        # The input checkout must carry the same approved bytes it claims to evaluate.
        p=repo/m["path"]
        need(p.is_file() and not p.is_symlink() and all(not q.is_symlink() for q in p.parents if q!=repo.parent),
             "checkout module missing or nonregular: "+n)
        need(p.read_bytes()==raw,"checkout module differs from pinned inventory: "+n)

def materialize(repo,dest,inv):
    # New object store; no source index, config, excludes, hooks, worktree or untracked files.
    dest.mkdir()
    git(dest,"init","-q")
    git(dest,"fetch","-q","--no-tags",str(repo),*inv["fetch_pins"])
    ev=inv["evaluator_commit"]
    need(git(dest,"rev-parse",ev+"^{tree}").decode().strip()==inv["evaluator_tree"],"materialized tree mismatch")
    git(dest,"checkout","-q","--detach",ev)
    return check_materialized(dest,inv)

def check_materialized(dest,inv):
    need(git(dest,"rev-parse","HEAD").decode().strip()==inv["evaluator_commit"],"materialized commit mismatch")
    need(not git(dest,"status","--porcelain=v1","-z","--untracked-files=all","--ignored"),"materialized checkout not clean")
    digests={}
    for n,m in sorted(inv["modules"].items()):
        p=dest/m["path"]
        need(p.is_file() and not p.is_symlink() and all(not q.is_symlink() for q in p.parents if q!=dest.parent),"materialized module nonregular: "+n)
        raw=p.read_bytes();need(sha(raw)==m["sha256"],"materialized module mismatch: "+n);digests[n]=sha(raw)
    return digests

def walk(x,path="$"):
    if type(x) is dict:
        for k,v in x.items():
            yield path,k,v
            yield from walk(v,path+"."+k)
    elif type(x) is list:
        for i,v in enumerate(x):yield from walk(v,path+"["+str(i)+"]")

def check_authority(r):
    """A decision is never acceptance, release, human independence or physical validation."""
    for where,k,v in walk(r):
        if k in MUST_BE_FALSE:need(v is False,"authority flag not false: "+where+"."+k)
        if k=="acceptance":need(v=="PENDING","acceptance not pending: "+where)
        if k=="reported_evidence_status":need(v in ("PENDING","REPORTED_PASS","FAIL"),"unscoped evidence status: "+where)
    need(r.get("acceptance")=="PENDING" and r.get("release_authority") is False,"decision authority")

def classify(action,rc,stdout,stderr,inv):
    """Map one evaluator execution to REJECTED, PENDING, BLOCKED or RESOLVED, or raise."""
    need(rc!=VIOLATION,"evaluator execution outside pinned module inventory")
    need(rc!=64,"evaluator usage")
    need(rc in DECISIONS,"unexpected evaluator exit: "+str(rc))
    if rc==1:
        need(stdout==b"","rejected evaluation wrote stdout")
        lines=stderr.decode("utf-8","replace").strip().splitlines()
        need(len(lines)==1 and lines[0].startswith("REJECT: ") and len(lines[0])>8,"rejection diagnostic")
        return "REJECTED",lines[0][8:],None
    rows=[x for x in stdout.splitlines() if x.strip()]
    need(len(rows)==1,"evaluator result inventory")
    r=strict_json(rows[0]);need(type(r) is dict,"evaluator result schema")
    check_authority(r)
    nested=r if action=="axis" else r.get("reviews")
    need(type(nested) is dict,"nested review result")
    check_authority(nested)
    status=nested.get("status");need(status in CODES and CODES[status]==rc,"decision exit mismatch")
    if action=="integrated":
        need(r.get("status")==("BLOCKED_REPORTED_FAILURE" if rc==3 else "INTEGRATED_RESEARCH_REPRODUCTION_MATCH"),"integrated status mismatch")
        fresh=r.get("fresh_execution");need(type(fresh) is dict,"fresh execution record")
        need(fresh.get("checkout")=={"commit":inv["evaluator_commit"],"tree":inv["evaluator_tree"]},"fresh execution checkout mismatch")
        need(fresh.get("runner_sha256")==inv["modules"]["claim017b"]["sha256"],"fresh execution runner mismatch")
    return DECISIONS[rc],None,r

def plan(action,args,repo,inv):
    need(action in inv["routes"],"unsupported action")
    need(len(args)==inv["routes"][action]["arguments"],"argument count")
    need(all(Path(args[i]).is_absolute() for i in PATHS[action]),"absolute input paths required")
    if action in FRESH:
        f=Path(args[FRESH[action]])
        need(not f.exists() and not f.is_symlink(),"fresh output exists")
        need(repo not in (f.resolve(),*f.resolve().parents),"fresh output inside repository")

def launch(repo,pin,action,out,args):
    need(sys.flags.isolated and sys.flags.no_site and sys.flags.dont_write_bytecode,"isolated launcher required")
    need(not any(k.startswith(("PYTHON","GIT_","LD_","DYLD_")) for k in os.environ),"unsafe inherited environment")
    need(hex40(pin),"full checkout commit required")
    need(out.is_absolute() and not out.exists() and not out.is_symlink(),"new absolute output required")
    need(repo not in (out.resolve(),*out.resolve().parents),"output inside repository")
    inv_raw=(HERE/"inventory.json").read_bytes();runner_raw=(HERE/"runner.py").read_bytes()
    inv=load_inventory(inv_raw)
    plan(action,args,repo,inv)
    check_source(repo,pin,inv)
    route=inv["routes"][action]
    with tempfile.TemporaryDirectory(prefix="diy-ver-020c-") as t:
        t=Path(t).resolve();dest=t/"evaluator";runtime=t/"runtime";runtime.mkdir()
        before=materialize(repo,dest,inv)
        def entry(n):return {"name":n,"path":str(dest/inv["modules"][n]["path"]),"sha256":inv["modules"][n]["sha256"]}
        manifest={"route":action,"main":entry(route["main"]),"modules":[entry(n) for n in route["modules"]]}
        (runtime/"runner.py").write_bytes(runner_raw)
        (runtime/"manifest.json").write_bytes((json.dumps(manifest,sort_keys=True,indent=2)+"\n").encode())
        evargs=["evaluate",str(dest),*args] if action=="integrated" else ["evaluate",*args]
        cmd=[sys.executable,"-I","-S","-B",str(runtime/"runner.py"),str(runtime/"manifest.json"),str(runtime/"modules.json"),"--",*evargs]
        p=subprocess.run(cmd,cwd=dest,env=CHILD_ENV,capture_output=True,timeout=1200)
        need(check_materialized(dest,inv)==before,"materialized evaluator changed")
        need(git(repo,"rev-parse","HEAD").decode().strip()==pin and
             not git(repo,"status","--porcelain=v1","-z","--untracked-files=all","--ignored"),"source checkout changed")
        need((runtime/"modules.json").is_file(),"missing module correspondence record:"+p.stderr.decode("utf-8","replace")[-300:])
        mraw=(runtime/"modules.json").read_bytes();mrec=strict_json(mraw)
        need(mrec.get("status")=="PINNED_MODULE_CORRESPONDENCE" and mrec.get("evaluator_exit")==p.returncode and
             mrec.get("outside_modules")==[] and mrec.get("refused_imports")==[] and mrec.get("error") is None,
             "evaluator execution outside pinned module inventory: "+json.dumps({k:mrec.get(k) for k in
             ("outside_modules","refused_imports","error")},sort_keys=True)[:600])
        loaded=mrec["loaded_modules"]
        need(set(loaded)-{"__main__"}<=set(route["modules"]),"loaded module outside route inventory")
        for n,m in loaded.items():
            name=m.get("name",n)
            need(m["path"]==str(dest/inv["modules"][name]["path"]) and m["sha256"]==inv["modules"][name]["sha256"],"loaded module identity: "+n)
        need(loaded.get("__main__",{}).get("name")==route["main"],"loaded main identity")
        decision,diagnostic,result=classify(action,p.returncode,p.stdout,p.stderr,inv)
        out.mkdir()
        for name,raw in (("evaluator.stdout",p.stdout),("evaluator.stderr",p.stderr),("modules.json",mraw),("manifest.json",(runtime/"manifest.json").read_bytes())):
            with (out/name).open("xb") as f:f.write(raw)
        record={"schema_version":1,"kind":"current_evaluator_supported_execution","action":action,
            "input_commit":pin,"evaluator_commit":inv["evaluator_commit"],"evaluator_tree":inv["evaluator_tree"],
            "fetch_pins":inv["fetch_pins"],"inventory_sha256":sha(inv_raw),"launcher_sha256":sha(Path(__file__).read_bytes()),
            "runner_sha256":sha(runner_raw),"interpreter":sys.executable,"python":sys.version,"flags":repr(sys.flags),
            "environment":CHILD_ENV,"evaluator_argv_tail":args,"evaluator_main":route["main"],
            "module_correspondence_sha256":sha(mraw),"loaded_modules":sorted(loaded),
            "evaluator_exit":p.returncode,"decision":decision,"diagnostic":diagnostic,
            "evaluator_status":None if result is None else result.get("status"),
            "stdout_sha256":sha(p.stdout),"stderr_sha256":sha(p.stderr),
            "resolution_scope":"REQUIRED_KEY_QUORUMS_ONLY" if decision=="RESOLVED" else None,
            "acceptance":"PENDING","release_authority":False,"human_independence_verified":False,
            "physical_validation_verified":False,"semantic_validity_verified":False,
            "operator_authenticated":False,"historical_execution_authenticity_verified":False}
        raw=(json.dumps(record,sort_keys=True,indent=2)+"\n").encode()
        with (out/"current.json").open("xb") as f:f.write(raw)
    return {"status":"CURRENT_EVALUATOR_EXECUTION_MATCH","action":action,"decision":decision,
            "evaluator_exit":p.returncode,"record_sha256":sha(raw),"acceptance":"PENDING","release_authority":False}

def main(argv):
    if len(argv)<5:
        print("usage: current.py REPO EXPECTED_CHECKOUT ACTION OUTPUT ARGS...",file=sys.stderr);return 64
    try:
        repo,pin,action,out,*args=argv[1:]
        print(json.dumps(launch(Path(repo).resolve(),pin,action,Path(out),args),sort_keys=True));return 2
    except (ValueError,OSError,TypeError,KeyError,subprocess.SubprocessError) as e:
        print("REJECT: "+str(e),file=sys.stderr);return 1

if __name__=="__main__":sys.exit(main(sys.argv))
