"""Exact audit-registered test IDs and bounded module snapshots."""
import sys
if __name__=="__main__" and not (sys.flags.isolated and sys.flags.no_site and sys.flags.dont_write_bytecode):
    print("REJECT: use -I -S -B",file=sys.stderr);sys.exit(1)
import json,os,re,subprocess,tempfile
from pathlib import Path
HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parent/"diy-ver-015b"))
import isolate as iso
AUDIT="48356e59e2a8128ed048608265ecf4cf612d096f"
def need(ok,msg):
    if not ok:raise ValueError(msg)
def validate_ids(row,expected):
    need(len(set(expected))==len(expected),"duplicate registered IDs")
    for k in ("discovered","started","passed"):
        need(type(row[k]) is list and sorted(row[k])==sorted(expected),"test identity mismatch: "+k)
    need(type(row["run"]) is int and row["run"]==len(expected) and row["successful"] is True,"test result")
    for k in ("failures","errors","skipped","expected_failures","unexpected_successes"):
        need(type(row[k]) is int and row[k]==0,"nonpassing tests: "+k)
def parse_result(raw):
    prefix=b"PROVENANCE_RESULT "
    lines=[line[len(prefix):] for line in raw.splitlines() if line.startswith(prefix)]
    need(len(lines)==1,"provenance result inventory")
    def pairs(items):
        obj={}
        for k,v in items:
            need(k not in obj,"duplicate result key")
            obj[k]=v
        return obj
    row=json.loads(lines[0],object_pairs_hook=pairs)
    need(type(row) is dict,"provenance result object")
    return row
def verify_modules(row,allowed,roots):
    observed={}
    for phase in ("modules_before","modules_after"):
        current={}
        for n,m in row[phase].items():
            p=Path(m["path"])
            if any(root in p.parents for root in roots):
                need(str(p) in allowed and m["sha256"]==allowed[str(p)],"module bytes mismatch: "+str(p))
                current[n]=m
        need(current,"empty research snapshot");observed[phase]=current
    return observed
def run(repo,pin,out):
    need(not any(k.startswith(("PYTHON","GIT_","LD_","DYLD_")) for k in os.environ),"unsafe inherited environment")
    before=iso.checkout(repo,pin)
    need(not out.exists() and not out.is_symlink() and repo not in (out.resolve(),*out.resolve().parents),"invalid output")
    inv=json.loads((HERE/"inventory.json").read_bytes())
    need(inv["origin_audit_commit"]==AUDIT and inv["implementation_commit"]==iso.PIN,"inventory pin")
    suites=inv["suites"]
    need(len(suites)==18 and len({s["name"] for s in suites})==18 and sum(len(s["ids"]) for s in suites)==262,"inventory size")
    for s in suites:
        raw=iso.git(repo,"show",AUDIT+":"+s["evidence"]).decode()
        ids=sorted(re.findall(r"^test_\w+ \(([^)]+)\) \.\.\. ",raw,re.M))
        need(ids==s["ids"],"audit inventory mismatch")
    out.mkdir();rows=[]
    with tempfile.TemporaryDirectory() as tmp:
        root=Path(tmp);dst=root/"frozen";iso.materialize(repo,dst);pkg=root/"package"
        p=subprocess.run([sys.executable,"-I","-S","-B",str(dst/"research/diy-ver-003/package.py"),"build",str(dst),str(pkg)],env=iso.ENV,capture_output=True,timeout=120)
        # package.build returns the pinned package verdict; its CLI exits 2.
        need(p.returncode==2 and json.loads(p.stdout)["status"]=="PINNED_PACKAGE_MATCH","package build")
        allowed={str(dst/n):iso.sha((dst/n).read_bytes()) for n in iso.inventory(dst,iso.PIN) if n.endswith(".py")}
        manifest=json.loads((pkg/"manifest.json").read_bytes())
        for n,m in manifest["files"].items():
            if n.endswith(".py"):
                raw=iso.git(dst,"show",m["commit"]+":"+m["source"])
                need(raw==(pkg/n).read_bytes(),"package source mismatch")
                allowed[str(pkg/n)]=iso.sha(raw)
        for s in suites:
            name=s["name"];cwd=pkg/name if name in ("d1","s1") else dst/"research"/("diy-"+name)
            cmd=[sys.executable,"-I","-S","-B",str(HERE/"driver.py"),s["pattern"]]
            p=subprocess.run(cmd,cwd=cwd,env=iso.ENV,capture_output=True,timeout=180)
            (out/(name+".stdout")).write_bytes(p.stdout);(out/(name+".stderr")).write_bytes(p.stderr)
            need(p.returncode==0,"suite failed: "+name)
            try:
                row=parse_result(p.stdout);validate_ids(row,s["ids"])
            except (ValueError,KeyError,TypeError) as e:
                raise ValueError(name+": "+str(e)) from e
            observed=verify_modules(row,allowed,(dst,pkg))
            need(any(Path(m["path"]).name==s["pattern"] for m in observed["modules_before"].values()),"test module absent")
            rows.append({"name":name,"test_ids":row["passed"],"research_modules":observed,"stdout_sha256":iso.sha(p.stdout),"stderr_sha256":iso.sha(p.stderr),"argv":cmd,"flags":row["flags"],"sys_path":row["sys_path"]})
            print(name+": PASS ("+str(len(s["ids"]))+" exact IDs)",file=sys.stderr,flush=True)
        iso.checkout(dst,iso.PIN)
        for path,h in allowed.items():need(iso.sha(Path(path).read_bytes())==h,"source changed")
    need(before==iso.checkout(repo,pin),"source checkout changed")
    record={"schema_version":1,"status":"EXACT_TEST_INVENTORY_MATCH","implementation_commit":iso.PIN,"implementation_tree":iso.TREE,"checkout":pin,"inventory_sha256":iso.sha((HERE/"inventory.json").read_bytes()),"driver_sha256":iso.sha((HERE/"driver.py").read_bytes()),"runner_sha256":iso.sha(Path(__file__).read_bytes()),"python":sys.version,"interpreter":sys.executable,"environment":iso.ENV,"suites":rows,"test_count":262,"acceptance":"PENDING","release_authority":False,"operator_authenticated":False}
    raw=(json.dumps(record,sort_keys=True,indent=2)+"\n").encode();(out/"provenance.json").write_bytes(raw)
    return {"status":record["status"],"tests":262,"suites":18,"record_sha256":iso.sha(raw),"acceptance":"PENDING","release_authority":False}
def main():
    if len(sys.argv)!=4:return 64
    try:
        print(json.dumps(run(Path(sys.argv[1]).resolve(),sys.argv[2],Path(sys.argv[3]).absolute()),sort_keys=True));return 2
    except (ValueError,OSError,KeyError,TypeError,subprocess.SubprocessError) as e:
        print("REJECT: "+str(e),file=sys.stderr);return 1
if __name__=="__main__":sys.exit(main())
