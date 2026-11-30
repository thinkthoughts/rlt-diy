import sys,unittest,json,hashlib
from pathlib import Path
def flatten(s):
    for t in s:
        if isinstance(t,unittest.TestSuite):yield from flatten(t)
        else:yield t
class Result(unittest.TextTestResult):
    def __init__(self,*a,**kw):
        super().__init__(*a,**kw);self.started=[];self.passed=[]
    def startTest(self,t):
        self.started.append(t.id());super().startTest(t)
    def addSuccess(self,t):
        self.passed.append(t.id());super().addSuccess(t)
def snapshot():
    out={}
    for n,m in list(sys.modules.items()):
        p=getattr(m,"__file__",None)
        if isinstance(p,str) and Path(p).is_file():
            f=Path(p).resolve();out[n]={"path":str(f),"sha256":hashlib.sha256(f.read_bytes()).hexdigest()}
    return out
sys.path.insert(0,str(Path.cwd()))
suite=unittest.defaultTestLoader.discover(".",pattern=sys.argv[1])
ids=[t.id() for t in flatten(suite)]
before=snapshot()
r=unittest.TextTestRunner(verbosity=2,resultclass=Result).run(suite)
print("PROVENANCE_RESULT "+json.dumps(dict(discovered=ids,started=r.started,passed=r.passed,run=r.testsRun,successful=r.wasSuccessful(),failures=len(r.failures),errors=len(r.errors),skipped=len(r.skipped),expected_failures=len(r.expectedFailures),unexpected_successes=len(r.unexpectedSuccesses),modules_before=before,modules_after=snapshot(),flags=repr(sys.flags),sys_path=sys.path),sort_keys=True))
sys.exit(0 if r.wasSuccessful() else 1)
