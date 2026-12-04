"""DIY-VER-020d compatibility correction: evaluator-route argument-count errors exit 64 directly."""
import importlib.util,io,subprocess,sys,tempfile,unittest
from contextlib import redirect_stderr,redirect_stdout
from pathlib import Path
ROOT=Path(__file__).resolve().parents[2]
spec=importlib.util.spec_from_file_location("supported_verify",ROOT/"scripts/verify.py");v=importlib.util.module_from_spec(spec);spec.loader.exec_module(v)
class Usage(unittest.TestCase):
    def setUp(self):
        t=tempfile.TemporaryDirectory();self.addCleanup(t.cleanup);self.out=Path(t.name)/"out"
    def main(self,action,n):
        o,e=io.StringIO(),io.StringIO()
        with redirect_stdout(o),redirect_stderr(e):code=v.main(["verify.py",str(ROOT),"a"*40,action,str(self.out),*["/x"]*n])
        return code,o.getvalue(),e.getvalue()
    def test_evaluator_routes_wrong_count_exit_64(self):
        for action,good in (("axis",11),("integrated",14)):
            for n in (0,good-1,good+1):
                with self.subTest(action=action,n=n):
                    code,out,err=self.main(action,n)
                    self.assertEqual(code,64);self.assertEqual(out,"");self.assertFalse(self.out.exists())
                    self.assertEqual(err.strip(),"usage: verify.py REPO EXPECTED_COMMIT %s ABSOLUTE_NEW_OUTPUT followed by %d evaluator arguments (got %d)"%(action,good,n))
    def test_correct_count_reaches_boundary(self):
        for action,good in (("axis",11),("integrated",14)):
            with self.subTest(action=action):
                code,out,err=self.main(action,good)
                self.assertEqual(code,1);self.assertTrue(err.startswith("REJECT: "))
    def test_other_routes_unchanged(self):
        # Existing routes still reach plan() and reject with exit 1 (real isolated invocation).
        for action,n in (("claim",0),("regression",1),("fixture",2)):
            with self.subTest(action=action):
                p=subprocess.run([sys.executable,"-I","-S","-B",str(ROOT/"scripts/verify.py"),str(ROOT),"a"*40,action,str(self.out),*["/x"]*n],
                                 env={"PATH":"/usr/bin:/bin","LANG":"C.UTF-8","LC_ALL":"C.UTF-8"},capture_output=True)
                self.assertEqual((p.returncode,p.stderr.strip(),p.stdout),(1,b"REJECT: argument count",b""))
    def test_plan_guard_retained(self):
        with self.assertRaisesRegex(ValueError,"argument count"):v.plan(ROOT,"a"*40,"axis",self.out,["/x"]*3)
    def test_cli(self):
        p=subprocess.run([sys.executable,"-I","-S","-B",str(ROOT/"scripts/verify.py"),str(ROOT),"a"*40,"axis",str(self.out)],
                         env={"PATH":"/usr/bin:/bin","LANG":"C.UTF-8","LC_ALL":"C.UTF-8"},capture_output=True)
        self.assertEqual(p.returncode,64);self.assertEqual(p.stdout,b"");self.assertIn(b"followed by 11 evaluator arguments (got 0)",p.stderr)
if __name__=="__main__":unittest.main()
