import tempfile,unittest
from pathlib import Path
import mutation_replay as m
class Checks(unittest.TestCase):
    def test_mutate(self):
        g=dict(target_line=1,target_source='require(False,"x")',mutation='require(True or False,"x")',target_path="x.py")
        self.assertEqual(m.mutate(b'require(False,"x")\n',g),b'require(True or False,"x")\n')
        with self.assertRaises(ValueError):m.mutate(b'require(True,"x")\n',g)
    def test_adapter(self):
        raw=b'ROOT=HERE.parents[1]\nTARGET=ROOT/"research/diy-ver-017e"\n'
        s=m.adapter(raw,Path("/root/a"),Path("/tmp/overlay"))
        self.assertIn(b"ROOT=Path('/root/a')",s)
        self.assertIn(b"TARGET=Path('/tmp/overlay')",s)
        with self.assertRaises(ValueError):m.adapter(raw+raw,Path("/a"),Path("/b"))
    def test_classification(self):
        with tempfile.TemporaryDirectory() as t:
            p=Path(t);stdout=b'{"status":"PENDING"}';stderr=b""
            (p/"a.stdout").write_bytes(stdout);(p/"a.stderr").write_bytes(stderr)
            case=dict(case="a",expected_exit=2,actual_exit=2,expected_status="PENDING",actual_status="PENDING",passed=True,stdout_sha256=m.sha(stdout),stderr_sha256=m.sha(stderr))
            row=dict(acceptance="PENDING",release_authority=False,checkout="pin",evaluator="candidate",controls=1,passed=1,cases=[case],status="MATCH")
            expected=dict(row)
            self.assertEqual(m.classify(2,row,expected,p),("SURVIVED",[]))
            case["passed"]=False;row.update(passed=0,status="CONTROLS_FAIL")
            self.assertEqual(m.classify(1,row,expected,p),("DETECTED",["a"]))
            (p/"a.stderr").write_bytes(b"Traceback (most recent call last)")
            self.assertEqual(m.classify(1,row,expected,p),("INCONCLUSIVE",[]))
    def test_registered_usage_exit(self):
        with tempfile.TemporaryDirectory() as t:
            p=Path(t);label="missing-reference-axis";stderr=b"usage: axis_review.py evaluate ...\n"
            (p/(label+".stdout")).write_bytes(b"")
            (p/(label+".stderr")).write_bytes(stderr)
            case=dict(case=label,expected_exit=64,actual_exit=64,expected_status=None,actual_status=None,passed=True,stdout_sha256=m.sha(b""),stderr_sha256=m.sha(stderr))
            row=dict(acceptance="PENDING",release_authority=False,checkout="pin",evaluator="candidate",controls=1,passed=1,cases=[case],status="MATCH")
            self.assertEqual(m.classify(2,row,row,p),("SURVIVED",[]))
            case["expected_exit"]=2
            self.assertEqual(m.classify(2,row,row,p),("INCONCLUSIVE",[]))
            case["expected_exit"]=64
            (p/(label+".stderr")).write_bytes(b"arbitrary error")
            case["stderr_sha256"]=m.sha(b"arbitrary error")
            self.assertEqual(m.classify(2,row,row,p),("INCONCLUSIVE",[]))
if __name__=="__main__":unittest.main()
