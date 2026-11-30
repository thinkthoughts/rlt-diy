"""Supported execution interface; historical entrypoints remain research artifacts."""
import sys
if __name__=="__main__" and not (sys.flags.isolated and sys.flags.no_site and sys.flags.dont_write_bytecode):
    print("REJECT: invoke with python3 -I -S -B",file=sys.stderr);sys.exit(1)
import json,os,hashlib,re,subprocess
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
PIN="f8b63c67fc369f7aa36b8d9d9dafbcdd916ac14e"
TREE="790279f802ff30a95ccf98d9f49e08d50bea9c51"
ENV={"PATH":"/usr/bin:/bin","LANG":"C.UTF-8","LC_ALL":"C.UTF-8","GIT_CONFIG_NOSYSTEM":"1","GIT_CONFIG_GLOBAL":"/dev/null","GIT_NO_REPLACE_OBJECTS":"1"}
CHILD_ENV={k:v for k,v in ENV.items() if not k.startswith("GIT_")}
ROUTES={"regression":("research/diy-ver-015b/isolate.py",0,"ISOLATED_EXECUTION_MATCH","isolation.json"),
"claim":("research/diy-ver-015b/isolate.py",6,"ISOLATED_EXECUTION_MATCH","isolation.json"),
"fixture":("research/diy-ver-015b/isolate.py",5,"ISOLATED_EXECUTION_MATCH","isolation.json"),
"provenance":("research/diy-ver-015c/provenance.py",0,"EXACT_TEST_INVENTORY_MATCH","provenance.json")}
DEPENDENCIES=("research/diy-ver-015b/isolate.py","research/diy-ver-015c/provenance.py","research/diy-ver-015c/driver.py","research/diy-ver-015c/inventory.json")
def need(ok,msg):
    if not ok:raise ValueError(msg)
def sha(b):return hashlib.sha256(b).hexdigest()
def git(repo,*args):
    return subprocess.run(["/usr/bin/git","--no-replace-objects","-c","core.fsmonitor=false","-c","core.hooksPath=/dev/null","-C",str(repo),*args],env=ENV,check=True,capture_output=True,timeout=120).stdout
def plan(repo,pin,action,out,args):
    need(re.fullmatch("[0-9a-f]{40}",pin) is not None,"full checkout commit required")
    need(action in ROUTES,"unsupported action")
    script,count,status,record=ROUTES[action]
    need(len(args)==count,"argument count")
    indices={"claim":(0,1,4),"fixture":(0,1,3,4)}.get(action,())
    need(all(Path(args[i]).is_absolute() for i in indices),"absolute input paths required")
    need(out.is_absolute() and not out.exists() and not out.is_symlink(),"new absolute output required")
    need(repo not in (out.resolve(),*out.resolve().parents),"output inside repository")
    cmd=[sys.executable,"-I","-S","-B",str(repo/script),str(repo),pin]
    if action!="provenance":cmd.append(action)
    return cmd+[str(out),*args]
def check_boundary(repo,pin):
    need(repo==ROOT,"invoke from intended checkout")
    need(git(repo,"cat-file","-t",pin).strip()==b"commit","checkout not commit")
    need(git(repo,"rev-parse","HEAD").decode().strip()==pin,"checkout pin mismatch")
    need(not git(repo,"status","--porcelain=v1","-z","--untracked-files=all","--ignored"),"dirty or ignored checkout")
    need(all(x.startswith(b"H ") for x in git(repo,"ls-files","-v","-z").split(b"\0") if x),"flagged index")
    need(git(repo,"rev-parse",PIN+"^{tree}").decode().strip()==TREE,"boundary tree mismatch")
    for n in DEPENDENCIES:
        p=repo/n
        need(p.is_file() and not p.is_symlink() and all(not q.is_symlink() for q in p.parents),"nonregular boundary file")
        need(p.read_bytes()==git(repo,"show",PIN+":"+n),"boundary bytes mismatch: "+n)
def validate_result(action,raw,out):
    script,count,status,record=ROUTES[action]
    rows=[json.loads(line) for line in raw.splitlines() if line.startswith(b"{")]
    need(rows and all(type(x) is dict for x in rows),"missing result")
    expected_count=1 if action=="provenance" else 2
    need(len(rows)==expected_count,"result inventory mismatch")
    result=rows[-1]
    need(result.get("status")==status and result.get("acceptance")=="PENDING" and result.get("release_authority") is False,"unexpected result")
    if action!="provenance":need(result.get("action")==action,"action mismatch")
    p=out/record
    need(p.is_file() and not p.is_symlink(),"missing boundary record")
    digest=sha(p.read_bytes())
    need(result.get("record_sha256")==digest,"boundary record digest mismatch")
    return digest
def run(repo,pin,action,out,args):
    need(sys.flags.isolated and sys.flags.no_site and sys.flags.dont_write_bytecode,"isolated invocation required")
    need(not any(k.startswith(("PYTHON","GIT_","LD_","DYLD_")) for k in os.environ),"unsafe inherited environment")
    cmd=plan(repo,pin,action,out,args)
    check_boundary(repo,pin)
    p=subprocess.run(cmd,cwd=repo,env=CHILD_ENV,capture_output=True,timeout=1200)
    sys.stderr.buffer.write(p.stderr)
    need(p.returncode==2,"boundary execution rejected")
    check_boundary(repo,pin)
    digest=validate_result(action,p.stdout,out)
    record={"schema_version":1,"status":"SUPPORTED_EXECUTION_MATCH","action":action,"checkout":pin,"boundary_commit":PIN,"boundary_tree":TREE,"boundary_record_sha256":digest,"stdout_sha256":sha(p.stdout),"stderr_sha256":sha(p.stderr),"entrypoint_sha256":sha(Path(__file__).read_bytes()),"acceptance":"PENDING","release_authority":False}
    raw=(json.dumps(record,sort_keys=True,indent=2)+"\n").encode()
    with (out/"entrypoint.json").open("xb") as f:f.write(raw)
    return dict(status=record["status"],action=action,record_sha256=sha(raw),acceptance="PENDING",release_authority=False)
def main(argv):
    if len(argv)<5:
        print("usage: verify.py REPO EXPECTED_COMMIT ACTION ABSOLUTE_NEW_OUTPUT [ARGS...]",file=sys.stderr);return 64
    try:
        repo,pin,action,out,*args=argv[1:]
        print(json.dumps(run(Path(repo).resolve(),pin,action,Path(out),args),sort_keys=True));return 2
    except (ValueError,OSError,TypeError,KeyError,subprocess.SubprocessError) as e:
        print("REJECT: "+str(e),file=sys.stderr);return 1
if __name__=="__main__":sys.exit(main(sys.argv))
