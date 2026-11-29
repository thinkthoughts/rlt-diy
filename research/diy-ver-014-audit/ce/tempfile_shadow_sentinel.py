# Benign shadow of stdlib tempfile (audit CE-4): loads the real module and leaves a sentinel.
import sys, importlib.util, sysconfig, os
_s = importlib.util.spec_from_file_location("tempfile", os.path.join(sysconfig.get_paths()["stdlib"], "tempfile.py"))
_m = importlib.util.module_from_spec(_s); sys.modules["tempfile"] = _m; _s.loader.exec_module(_m)
open(os.environ.get("CE4_SENTINEL", "/tmp/CE4_SENTINEL"), "w").write("untracked shadow executed inside claim.py\n")
