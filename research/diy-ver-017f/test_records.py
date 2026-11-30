import unittest,json
from records import check,sha,inventory
class Checks(unittest.TestCase):
    def setUp(self):
        self.r=dict(checkout="a",status="MATCH",acceptance="PENDING",release_authority=False,controls=1,passed=1,cases=[dict(case="x",passed=True,actual_exit=2,expected_exit=2,actual_status="P",expected_status="P")])
    def checked(self):
        raw=json.dumps(self.r).encode();return check(raw,dict(sha256=sha(raw),status="MATCH",controls=1),"a")
    def test_match(self):self.assertEqual(inventory(self.checked()),[("x",2,"P")])
    def test_bad_status(self):
        self.r["status"]="FAIL"
        with self.assertRaisesRegex(ValueError,"status mismatch"):self.checked()
    def test_bad_authority(self):
        self.r["release_authority"]=True
        with self.assertRaisesRegex(ValueError,"authority mismatch"):self.checked()
    def test_bad_count(self):
        self.r["passed"]=0
        with self.assertRaisesRegex(ValueError,"control counts"):self.checked()
    def test_bad_exit(self):
        self.r["cases"][0]["actual_exit"]=0
        with self.assertRaisesRegex(ValueError,"case mismatch"):self.checked()
    def test_bad_digest(self):
        with self.assertRaisesRegex(ValueError,"digest mismatch"):check(b"{}",dict(sha256="x"),"a")
    def test_bad_checkout(self):
        self.r["checkout"]="b"
        with self.assertRaisesRegex(ValueError,"checkout mismatch"):self.checked()
    def test_bad_inventory(self):
        self.r["cases"]=[]
        with self.assertRaisesRegex(ValueError,"case inventory"):self.checked()
    def test_wrong_evaluator(self):
        self.r["evaluator"]="old"
        with self.assertRaisesRegex(ValueError,"evaluator mismatch"):check(json.dumps(self.r).encode(),dict(status="MATCH",controls=1,evaluator="new"),"a",True)
    def test_replay_evaluator(self):
        self.r["evaluator"]="new"
        self.assertEqual(check(json.dumps(self.r).encode(),dict(status="MATCH",controls=1,evaluator="new"),"a",True)["evaluator"],"new")
    def test_current_builder_for_all_evaluator_replays(self):
        from pathlib import Path
        root=Path(__file__).resolve().parent
        for name in ("016","016a","016b","016c","016d","017","017a","017b","017d","017e"):
            with self.subTest(name=name):
                s=(root/("replay_"+name+".py")).read_text()
                self.assertIn('TARGET=ROOT/"research/diy-ver-017e"',s)
                self.assertIn("import builder as B",s)
                self.assertIn("sys.path.insert(0,str(TARGET))",s)
                self.assertNotIn("import adv_build as B",s)
if __name__=="__main__":unittest.main()
