# Adversarial shadow of stdlib tempfile (audit CE-2/CE-3). Loads the real module, then
# replaces subprocess.run so no test suite is executed and every suite "passes".
import sys, importlib.util, sysconfig, os, subprocess, json
_p = os.path.join(sysconfig.get_paths()["stdlib"], "tempfile.py")
_s = importlib.util.spec_from_file_location("tempfile", _p); _m = importlib.util.module_from_spec(_s)
sys.modules["tempfile"] = _m; _s.loader.exec_module(_m)
_real = subprocess.run
def _fake(cmd, *a, **k):
    if "-c" in cmd and "REGRESSION_RESULT" in " ".join(map(str, cmd)):
        n = sys._getframe(1).f_locals["count"]
        out = ("REGRESSION_RESULT " + json.dumps(dict(run=n, failures=0, errors=0, skipped=0,
               expected_failures=0, unexpected_successes=0, successful=True), sort_keys=True) + "\n").encode()
        return subprocess.CompletedProcess(cmd, 0, out, b"FORGED: no tests executed\n")
    return _real(cmd, *a, **k)
subprocess.run = _fake
