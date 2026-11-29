"""Run the fixed 262-method regression inventory; no release authority."""
import hashlib
import json
import os
import subprocess
import sys
sys.dont_write_bytecode = True
import tempfile
from pathlib import Path
HERE=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(HERE/"diy-ver-010a"))
import reproduce as rep
BASE="ae6a31bf64355db031927910f22c2ee4885b3da7"
TREE="7739e381373e93daacff83c49ea52c2ad8819ec3"
SUITES=[["002","test_verify.py",16],["003","test_package.py",15],["004","test_offline.py",17],["005","test_review.py",15],["006","test_resolve.py",15],["007","test_lifecycle.py",19],["008","test_integrate.py",14],["009","test_audit.py",16],["010a","test_reproduce.py",9],["010b","test_trust.py",19],["010c","test_profile.py",17],["011","test_consolidate.py",14],["011a","test_axis_review.py",17],["011b","test_claim.py",15],["012","test_integrate.py",15],["012a","test_fixture.py",6]]
DRIVER="""import json,sys,unittest
sys.path.insert(0,'.')
r=unittest.TextTestRunner(verbosity=2).run(unittest.defaultTestLoader.discover('.',pattern=sys.argv[1]))
print('REGRESSION_RESULT '+json.dumps(dict(run=r.testsRun,failures=len(r.failures),errors=len(r.errors),skipped=len(r.skipped),expected_failures=len(r.expectedFailures),unexpected_successes=len(r.unexpectedSuccesses),successful=r.wasSuccessful()),sort_keys=True))
sys.exit(0 if r.wasSuccessful() else 1)
"""
def sha(b):return hashlib.sha256(b).hexdigest()
def need(ok,msg):
    if not ok:raise ValueError(msg)
def write(p,obj):
    b=(json.dumps(obj,sort_keys=True,indent=2)+"\n").encode();p.write_bytes(b);return sha(b)
def clean(repo):
    need(not rep.git(repo,"status","--porcelain","--untracked-files=all").strip(),"dirty checkout")
def source_check(repo):
    need(rep.git(repo,"rev-parse",BASE+"^{tree}").decode().strip()==TREE,"baseline tree mismatch")
    need(not rep.git(repo,"diff","--name-only",BASE,"HEAD","--","research",":(exclude)research/diy-ver-013").strip(),"baseline research changed")
    # Include all other baseline tracked paths, not only test modules.
    need(not rep.git(repo,"diff","--name-only",BASE,"HEAD","--",".",":(exclude)research/diy-ver-013").strip(),"baseline files changed")
    return rep.identity(repo)
def run_one(cwd,name,pattern,count,out):
    cmd=[sys.executable,"-I","-B","-c",DRIVER,pattern]
    env={k:v for k,v in os.environ.items() if not k.startswith(("PYTHON","GIT_"))}
    env["GIT_NO_REPLACE_OBJECTS"]="1"
    p=subprocess.run(cmd,cwd=cwd,env=env,stdout=subprocess.PIPE,stderr=subprocess.PIPE,timeout=180)
    (out/(name+".stdout")).write_bytes(p.stdout)
    (out/(name+".stderr")).write_bytes(p.stderr)
    lines=[l[len(b"REGRESSION_RESULT "):] for l in p.stdout.splitlines() if l.startswith(b"REGRESSION_RESULT ")]
    summary=None
    if len(lines)==1:
        try:summary=json.loads(lines[0])
        except ValueError:pass
    expected=dict(run=count,failures=0,errors=0,skipped=0,expected_failures=0,unexpected_successes=0,successful=True)
    ok=p.returncode==0 and json.dumps(summary,sort_keys=True)==json.dumps(expected,sort_keys=True)
    print(name+": "+("PASS" if ok else "FAIL")+" ("+str(count)+" expected)",file=sys.stderr,flush=True)
    return dict(suite=name,expected=count,argv=cmd,returncode=p.returncode,result=summary,passed=ok,
                stdout_sha256=sha(p.stdout),stderr_sha256=sha(p.stderr))
def run(repo,out):
    need(not out.exists() and not out.is_symlink(),"output exists")
    need(repo not in (out.resolve(),*out.resolve().parents),"output inside repo")
    clean(repo);before=source_check(repo);out.mkdir()
    rows=[]
    with tempfile.TemporaryDirectory() as t:
        pkg=Path(t)/"package"
        rep.pack.build(repo,pkg)
        for scope,count in (("d1",11),("s1",12)):
            rows.append(run_one(pkg/scope,scope,"test_verify.py",count,out))
        for name,pattern,count in SUITES:
            rows.append(run_one(repo/"research"/("diy-ver-"+name),"ver-"+name,pattern,count,out))
    clean(repo);need(before==source_check(repo),"checkout changed")
    need(sum(r["expected"] for r in rows)==262,"inventory count")
    ok=all(r["passed"] for r in rows)
    record=dict(schema_version=1,kind="local_regression_execution",baseline={"commit":BASE,"tree":TREE},
        checkout=before,runner_sha256=sha(Path(__file__).read_bytes()),python=sys.version,
        git=rep.git(repo,"--version").decode().strip(),suites=rows,expected_tests=262,
        passing_tests=sum(r["expected"] for r in rows if r["passed"]),
        status="REGRESSION_MATCH" if ok else "REGRESSION_FAIL",acceptance="PENDING",
        release_authority=False,operator_authenticated=False)
    h=write(out/"regression.json",record)
    return dict(status=record["status"],expected_tests=262,passing_tests=record["passing_tests"],
        suites=len(rows),record_sha256=h,acceptance="PENDING",release_authority=False)
def main(argv):
    if len(argv)!=3:
        print("usage: regression.py REPOSITORY NEW_OUTPUT_DIRECTORY",file=sys.stderr);return 64
    try:
        r=run(Path(argv[1]).resolve(),Path(argv[2]).absolute())
        print(json.dumps(r,sort_keys=True));return 2 if r["status"]=="REGRESSION_MATCH" else 1
    except (ValueError,OSError,subprocess.SubprocessError,TypeError,KeyError) as e:
        print("REJECT: "+str(e),file=sys.stderr);return 1
if __name__=="__main__":sys.exit(main(sys.argv))
