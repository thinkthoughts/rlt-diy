"""Bounded single-guard mutation analysis, no release authority."""
import sys
if __name__=="__main__" and not (sys.flags.isolated and sys.flags.no_site and sys.flags.dont_write_bytecode):
    print("REJECT: use -I -S -B",file=sys.stderr);sys.exit(1)
import hashlib,json,os,shutil,subprocess,tempfile
from pathlib import Path
HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parent/"diy-ver-015b"))
import isolate as iso
BASE="f8b63c67fc369f7aa36b8d9d9dafbcdd916ac14e"
TREE="790279f802ff30a95ccf98d9f49e08d50bea9c51"
SUITES={"015":27,"015b":22,"015c":17}
PATHS={"research/diy-ver-015/isolate.py":"015","research/diy-ver-015b/isolate.py":"015b","research/diy-ver-015c/provenance.py":"015c"}
DRIVER="""import sys,unittest,json
sys.path.insert(0,'.')
suite=unittest.defaultTestLoader.discover('.')
r=unittest.TextTestRunner(verbosity=2).run(suite)
print('MUTATION_RESULT '+json.dumps(dict(run=r.testsRun,failures=[t.id() for t,_ in r.failures],errors=[t.id() for t,_ in r.errors],skipped=len(r.skipped),expected_failures=len(r.expectedFailures),unexpected_successes=len(r.unexpectedSuccesses),successful=r.wasSuccessful()),sort_keys=True))
sys.exit(0 if r.wasSuccessful() else 1)
"""
def need(ok,msg):
    if not ok:raise ValueError(msg)
def sha(b):return hashlib.sha256(b).hexdigest()
def register(repo):
    rows=[]
    for path,suite in PATHS.items():
        raw=iso.git(repo,"show",BASE+":"+path)
        for n,line in enumerate(raw.decode().splitlines(),1):
            if line.lstrip().startswith("need("):
                rows.append({"id":"M%03d"%(len(rows)+1),"path":path,"line":n,"original":line,
                    "mutation":line.replace("need(","need(True or ",1),"suite":suite})
    return rows
def mutated(raw,g):
    lines=raw.decode().splitlines(keepends=True)
    n=g["line"]-1
    need(lines[n].rstrip("\r\n")==g["original"],"mutation source mismatch")
    ending=lines[n][len(g["original"]):]
    lines[n]=g["mutation"]+ending
    result="".join(lines).encode()
    need(result!=raw,"unchanged mutation")
    compile(result,g["path"],"exec")
    return result
def classify(rc,row,count):
    if type(row) is not dict or type(row.get("run")) is not int or row["run"]!=count:return "HARNESS_ERROR"
    if any(type(row.get(k)) is not int or row[k]!=0 for k in ("skipped","expected_failures","unexpected_successes")):return "HARNESS_ERROR"
    if any(type(row.get(k)) is not list or any(type(x) is not str for x in row[k]) for k in ("failures","errors")):return "HARNESS_ERROR"
    if rc==0 and row.get("successful") is True and not row["failures"] and not row["errors"]:return "SURVIVED"
    if rc==1 and row.get("successful") is False and row["failures"] and not row["errors"]:return "DETECTED"
    if rc==1 and row.get("successful") is False and row["errors"]:return "TEST_ERROR"
    return "HARNESS_ERROR"
def execute(root,suite,out,label):
    cwd=root/"research"/("diy-ver-"+suite)
    cmd=[sys.executable,"-I","-S","-B","-c",DRIVER]
    try:
        p=subprocess.run(cmd,cwd=cwd,env=iso.ENV,capture_output=True,timeout=180)
        stdout,stderr=p.stdout,p.stderr
        lines=[x[len(b"MUTATION_RESULT "):] for x in stdout.splitlines() if x.startswith(b"MUTATION_RESULT ")]
        row=json.loads(lines[0]) if len(lines)==1 else None
        verdict=classify(p.returncode,row,SUITES[suite]);rc=p.returncode
    except subprocess.TimeoutExpired as e:
        stdout=e.stdout or b"";stderr=e.stderr or b"";row=None;verdict="TIMEOUT";rc=None
    except ValueError:
        row=None;verdict="HARNESS_ERROR";rc=p.returncode
    (out/(label+".stdout")).write_bytes(stdout);(out/(label+".stderr")).write_bytes(stderr)
    return {"suite":suite,"status":verdict,"returncode":rc,"summary":row,"stdout_sha256":sha(stdout),"stderr_sha256":sha(stderr),"argv":cmd}
def run(repo,pin,out):
    need(not any(k.startswith(("PYTHON","GIT_","LD_","DYLD_")) for k in os.environ),"unsafe inherited environment")
    before=iso.checkout(repo,pin)
    need(iso.git(repo,"rev-parse",BASE+"^{tree}").decode().strip()==TREE,"base tree mismatch")
    need(not out.exists() and not out.is_symlink() and repo not in (out.resolve(),*out.resolve().parents),"invalid output")
    guards=json.loads((HERE.parent/"diy-ver-015d"/"guards.json").read_bytes())
    need(guards==register(repo),"guard inventory mismatch")
    out.mkdir();baseline=[];rows=[]
    with tempfile.TemporaryDirectory() as t:
        root=Path(t)/"copy";root.mkdir()
        # Materialize only the three component directories from the pinned tree.
        # No source checkout mutation, no historical vulnerable scripts executed.
        for name,(mode,oid) in iso.inventory(repo,BASE).items():
            if any(name.startswith("research/diy-ver-"+s+"/") for s in SUITES):
                p=root/name;p.parent.mkdir(parents=True,exist_ok=True);p.write_bytes(iso.git(repo,"cat-file","blob",oid))
        for s in SUITES:
            extra=HERE/("test_extra_"+s+".txt")
            target=root/"research"/("diy-ver-"+s)/"test_extra.py"
            target.write_bytes(extra.read_bytes())
            original=target.parent/("test_provenance.py" if s=="015c" else "test_isolate.py")
            original.write_bytes((HERE/("replacement_"+s+".txt")).read_bytes())
        for s in SUITES:
            row=execute(root,s,out,"baseline-"+s);baseline.append(row)
            need(row["status"]=="SURVIVED","unmutated baseline failed: "+s)
        for g in guards:
            path=root/g["path"];raw=path.read_bytes()
            changed=mutated(raw,g)
            try:
                path.write_bytes(changed)
                # 015b is also imported by provenance, so rerun its dependent suite.
                scopes=[g["suite"]]+(["015c"] if g["suite"]=="015b" else [])
                runs=[execute(root,s,out,g["id"]+"-"+s) for s in scopes]
            finally:path.write_bytes(raw)
            statuses={x["status"] for x in runs}
            status=("INCONCLUSIVE" if statuses & {"HARNESS_ERROR","TEST_ERROR","TIMEOUT"} else
                    "DETECTED" if "DETECTED" in statuses else "SURVIVED")
            rows.append(dict(g,status=status,original_sha256=sha(raw),mutated_sha256=sha(changed),runs=runs))
            print(g["id"]+": "+status,flush=True,file=sys.stderr)
        # Verify the disposable files were restored.
        for path in PATHS:need((root/path).read_bytes()==iso.git(repo,"show",BASE+":"+path),"restore mismatch")
    need(before==iso.checkout(repo,pin),"source checkout changed")
    counts={s:sum(x["status"]==s for x in rows) for s in ("DETECTED","SURVIVED","INCONCLUSIVE")}
    record={"schema_version":1,"kind":"component_guard_mutation_analysis","baseline_commit":BASE,"baseline_tree":TREE,"checkout":pin,"test_overlay_sha256":{s:{k:sha((HERE/(k+s+".txt")).read_bytes()) for k in ("test_extra_","replacement_")} for s in SUITES},"guard_count":len(guards),"counts":counts,"baseline":baseline,"mutations":rows,"runner_sha256":sha(Path(__file__).read_bytes()),"inventory_sha256":sha((HERE.parent/"diy-ver-015d"/"guards.json").read_bytes()),"python":sys.version,"status":"MUTATION_ANALYSIS_COMPLETE" if not counts["INCONCLUSIVE"] else "MUTATION_ANALYSIS_INCONCLUSIVE","acceptance":"PENDING","release_authority":False}
    raw=(json.dumps(record,sort_keys=True,indent=2)+"\n").encode();(out/"mutation.json").write_bytes(raw)
    return {k:record[k] for k in ("status","guard_count","counts","acceptance","release_authority")}|{"record_sha256":sha(raw)}
def main():
    if len(sys.argv)!=4:return 64
    try:
        result=run(Path(sys.argv[1]).resolve(),sys.argv[2],Path(sys.argv[3]).absolute())
        print(json.dumps(result,sort_keys=True));return 2 if result["status"]=="MUTATION_ANALYSIS_COMPLETE" else 1
    except (ValueError,OSError,KeyError,TypeError,subprocess.SubprocessError) as e:
        print("REJECT: "+str(e),file=sys.stderr);return 1
if __name__=="__main__":sys.exit(main())
