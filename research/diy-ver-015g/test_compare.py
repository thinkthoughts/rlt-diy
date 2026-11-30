import unittest,tempfile,json
from pathlib import Path
import compare as c
class Checks(unittest.TestCase):
    def fixture(self):
        r=dict(run=2,failures=[],errors=[],skipped=0,expected_failures=0,unexpected_successes=0,successful=True)
        return dict(summary=r,returncode=0,status="SURVIVED")
    def test_pass(self):self.assertEqual(c.classify(self.fixture(),2),"SURVIVED")
    def test_failure(self):
        r=self.fixture();r["summary"].update(failures=["t"],successful=False);r["returncode"]=1
        self.assertEqual(c.classify(r,2),"DETECTED")
    def test_error(self):
        r=self.fixture();r["summary"].update(errors=["t"],successful=False);r["returncode"]=1
        self.assertEqual(c.classify(r,2),"TEST_ERROR")
    def test_count(self):self.assertEqual(c.classify(self.fixture(),3),"HARNESS_ERROR")
    def test_duplicate(self):
        with self.assertRaises(ValueError):c.parse(b'{"x":1,"x":2}')
    def test_strict_type(self):self.assertFalse(c.same(True,1))
    def logs(self,root):
        r=self.fixture()
        for s,raw in [("stdout",("MUTATION_RESULT "+json.dumps(r["summary"])+"\n").encode()),("stderr",b"fixture")]:
            (root/("test."+s)).write_bytes(raw);r[s+"_sha256"]=c.sha(raw)
        return r
    def test_logs(self):
        with tempfile.TemporaryDirectory() as t:
            root=Path(t);r=self.logs(root);self.assertEqual(c.check_run(r,2,root,"test"),"SURVIVED")
    def test_tampered_log(self):
        with tempfile.TemporaryDirectory() as t:
            root=Path(t);r=self.logs(root);(root/"test.stderr").write_bytes(b"changed")
            with self.assertRaisesRegex(ValueError,"log digest mismatch"):c.check_run(r,2,root,"test")
    def test_summary_mismatch(self):
        with tempfile.TemporaryDirectory() as t:
            root=Path(t);r=self.logs(root);r["summary"]["run"]=3
            with self.assertRaisesRegex(ValueError,"log summary mismatch"):c.check_run(r,3,root,"test")
    def test_verdict_mismatch(self):
        with tempfile.TemporaryDirectory() as t:
            root=Path(t);r=self.logs(root);r["status"]="DETECTED"
            with self.assertRaisesRegex(ValueError,"classification mismatch"):c.check_run(r,2,root,"test")
if __name__=="__main__":unittest.main()
