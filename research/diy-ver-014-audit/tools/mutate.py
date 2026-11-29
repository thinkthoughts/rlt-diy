# Mutation sweep: neutralize each require(...) guard, rerun the owning suite.
import subprocess, sys, json, re, os
from pathlib import Path
repo = Path(sys.argv[1]); targets = sys.argv[2:]
DRIVER = "import sys,unittest;sys.path.insert(0,'.');r=unittest.TextTestRunner(verbosity=0).run(unittest.defaultTestLoader.discover('.',pattern=sys.argv[1]));sys.exit(0 if r.wasSuccessful() else 1)"
suites = {"diy-ver-012/integrate.py":("diy-ver-012","test_integrate.py"),
          "diy-ver-011a/axis_review.py":("diy-ver-011a","test_axis_review.py"),
          "diy-ver-011b/claim.py":("diy-ver-011b","test_claim.py"),
          "diy-ver-010c/profile_check.py":("diy-ver-010c","test_profile.py"),
          "diy-ver-005/review.py":("diy-ver-005","test_review.py")}
env = {k:v for k,v in os.environ.items() if not k.startswith(("PYTHON","GIT_"))}
for t in targets:
    p = repo/"research"/t; orig = p.read_text(); lines = orig.splitlines(keepends=True)
    d, pat = suites[t]
    for i, l in enumerate(lines):
        if "require(" not in l or l.lstrip().startswith("def "): continue
        m = lines[:]; m[i] = l.replace("require(", "require(True or ", 1)
        p.write_text("".join(m))
        r = subprocess.run([sys.executable, "-I", "-B", "-c", DRIVER, pat], cwd=repo/"research"/d,
                           env=env, capture_output=True, timeout=300)
        if r.returncode == 0:
            print(json.dumps({"file": t, "line": i+1, "survived": True, "code": l.strip()[:150]}))
    p.write_text(orig)
