"""Run migrated component suites in separate isolated interpreters."""
import sys
if not (sys.flags.isolated and sys.flags.no_site and sys.flags.dont_write_bytecode):
    print("REJECT: use -I -S -B",file=sys.stderr);sys.exit(1)
import json,subprocess,os
from pathlib import Path
HERE=Path(__file__).resolve().parent
ROOT=HERE.parents[1]
sys.path.insert(0,str(ROOT/"research/diy-ver-015b"))
import isolate as iso
SUITES={"axis":17,"integrate":15,"claim":15}
DRIVER="""import sys,json,unittest,importlib
from pathlib import Path
target,tests,name,module=sys.argv[1:]
sys.path.insert(0,tests);sys.path.insert(0,target)
m=importlib.import_module(name)
suite=unittest.defaultTestLoader.loadTestsFromModule(m)
def ids(s):
    return [x for item in s for x in (ids(item) if isinstance(item,unittest.TestSuite) else [item.id()])]
inventory=ids(suite)
r=unittest.TextTestRunner(verbosity=2).run(suite)
loaded=sys.modules[module]
print(json.dumps(dict(tests=inventory,run=r.testsRun,failures=[t.id() for t,_ in r.failures],errors=[t.id() for t,_ in r.errors],skipped=len(r.skipped),expected_failures=len(r.expectedFailures),unexpected_successes=len(r.unexpectedSuccesses),module_path=loaded.__file__),sort_keys=True))
sys.exit(0 if r.wasSuccessful() else 1)
"""
MODULES={"axis":"axis017e","integrate":"integrate017e","claim":"claim017b"}
def execute(target,tests,suite,out):
    cmd=[sys.executable,"-I","-S","-B","-c",DRIVER,str(target),str(tests),"test_"+suite+"_migrated",MODULES[suite]]
    p=subprocess.run(cmd,cwd=ROOT,env=iso.ENV,capture_output=True,timeout=300)
    (out/(suite+".stdout")).write_bytes(p.stdout);(out/(suite+".stderr")).write_bytes(p.stderr)
    r=json.loads(p.stdout)
    iso.need(r["run"]==SUITES[suite] and len(set(r["tests"]))==SUITES[suite],"test inventory")
    iso.need(Path(r["module_path"]).resolve()==target/(MODULES[suite]+".py"),"wrong evaluator module")
    iso.need(not any(r[k] for k in ("skipped","expected_failures","unexpected_successes")),"unexpected test outcome")
    return dict(r,exit=p.returncode,stdout_sha256=iso.sha(p.stdout),stderr_sha256=iso.sha(p.stderr))
def main():
    if len(sys.argv)!=3:return 64
    try:
        pin=sys.argv[1];out=Path(sys.argv[2]).absolute()
        iso.need(not any(k.startswith(("PYTHON","GIT_","LD_","DYLD_")) for k in os.environ),"unsafe inherited environment")
        iso.need(not out.exists() and not out.is_symlink() and ROOT not in out.resolve().parents,"invalid output")
        before=iso.checkout(ROOT,pin);out.mkdir()
        rows={s:execute(ROOT/"research/diy-ver-017e",HERE,s,out) for s in SUITES}
        iso.need(before==iso.checkout(ROOT,pin),"checkout changed")
        ok=all(r["exit"]==0 and not r["failures"] and not r["errors"] for r in rows.values())
        result=dict(status="MIGRATED_COMPONENT_BASELINE_MATCH" if ok else "MIGRATED_COMPONENT_BASELINE_FAIL",checkout=pin,tests=sum(SUITES.values()),suites=rows,acceptance="PENDING",release_authority=False)
        raw=(json.dumps(result,sort_keys=True,indent=2)+"\n").encode();(out/"components.json").write_bytes(raw)
        print(json.dumps({k:result[k] for k in ("status","tests","acceptance","release_authority")}|{"record_sha256":iso.sha(raw)},sort_keys=True))
        return 2 if ok else 1
    except (ValueError,OSError,KeyError,TypeError,subprocess.SubprocessError) as e:
        print("REJECT: "+str(e),file=sys.stderr);return 1
if __name__=="__main__":sys.exit(main())
