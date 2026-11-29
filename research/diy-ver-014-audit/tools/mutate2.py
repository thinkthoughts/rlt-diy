import subprocess, sys, json, os
from pathlib import Path
repo = Path(sys.argv[1]); surv = [json.loads(l) for l in open(sys.argv[2])]
DRIVER = "import sys,unittest;sys.path.insert(0,'.');r=unittest.TextTestRunner(verbosity=0).run(unittest.defaultTestLoader.discover('.',pattern=sys.argv[1]));sys.exit(0 if r.wasSuccessful() else 1)"
deps = {"diy-ver-012/integrate.py":[("012","test_integrate.py"),("012a","test_fixture.py")],
        "diy-ver-011a/axis_review.py":[("011a","test_axis_review.py"),("011b","test_claim.py"),("012","test_integrate.py"),("012a","test_fixture.py")],
        "diy-ver-011b/claim.py":[("011b","test_claim.py"),("012","test_integrate.py"),("012a","test_fixture.py")]}
env = {k:v for k,v in os.environ.items() if not k.startswith(("PYTHON","GIT_"))}
killed=0; still=[]
for s in surv:
    p = repo/"research"/s["file"]; orig = p.read_text(); L = orig.splitlines(keepends=True)
    L[s["line"]-1] = L[s["line"]-1].replace("require(", "require(True or ", 1); p.write_text("".join(L))
    ok = all(subprocess.run([sys.executable,"-I","-B","-c",DRIVER,pat],cwd=repo/"research"/("diy-ver-"+d),env=env,capture_output=True,timeout=300).returncode==0 for d,pat in deps[s["file"]])
    p.write_text(orig)
    if ok: still.append(s)
    else: killed+=1
tot = {f: sum(1 for l in (repo/"research"/f).read_text().splitlines() if "require(" in l and not l.lstrip().startswith("def ")) for f in deps}
print(json.dumps({"total_guards":tot,"owning_suite_survivors":len(surv),"killed_by_dependents":killed,"survive_all_dependent_suites":len(still)}))
by={}
for s in still: by.setdefault(s["file"],[]).append(s["line"])
print(json.dumps(by))
