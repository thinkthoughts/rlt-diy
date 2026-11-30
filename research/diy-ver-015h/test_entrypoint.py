import importlib.util,json,tempfile,unittest
from pathlib import Path
spec=importlib.util.spec_from_file_location("supported_verify",Path(__file__).resolve().parents[2]/"scripts/verify.py")
v=importlib.util.module_from_spec(spec);spec.loader.exec_module(v)
class Checks(unittest.TestCase):
    def setUp(self):
        t=tempfile.TemporaryDirectory();self.addCleanup(t.cleanup);self.root=Path(t.name);self.repo=self.root/"repo";self.repo.mkdir();self.out=self.root/"out";self.pin="a"*40
    def plan(self,a,args=()):return v.plan(self.repo,self.pin,a,self.out,list(args))
    def test_regression(self):self.assertEqual(self.plan("regression")[-2:],["regression",str(self.out)])
    def test_provenance(self):self.assertEqual(self.plan("provenance")[-2:],[self.pin,str(self.out)])
    def test_claim(self):self.assertEqual(self.plan("claim",["/pkg","/cm","a","D1","/reg","b"])[-6:],["/pkg","/cm","a","D1","/reg","b"])
    def test_fixture(self):self.assertEqual(self.plan("fixture",["/pkg","/cm","D1","/reg","/run"])[-5:],["/pkg","/cm","D1","/reg","/run"])
    def test_unknown(self):
        with self.assertRaisesRegex(ValueError,"unsupported action"):self.plan("legacy")
    def test_arity(self):
        with self.assertRaisesRegex(ValueError,"argument count"):self.plan("claim")
    def test_relative(self):
        with self.assertRaisesRegex(ValueError,"absolute input"):self.plan("claim",["pkg","/cm","a","D1","/reg","b"])
    def test_existing(self):
        self.out.mkdir()
        with self.assertRaisesRegex(ValueError,"new absolute"):self.plan("regression")
    def test_inside(self):
        self.out=self.repo/"out"
        with self.assertRaisesRegex(ValueError,"inside repository"):self.plan("regression")
    def test_pin(self):
        self.pin="main"
        with self.assertRaisesRegex(ValueError,"full checkout"):self.plan("regression")
    def result(self):
        self.out.mkdir();raw=b"fixture";(self.out/"provenance.json").write_bytes(raw)
        return dict(status="EXACT_TEST_INVENTORY_MATCH",acceptance="PENDING",release_authority=False,record_sha256=v.sha(raw))
    def test_result(self):
        r=self.result();self.assertEqual(v.validate_result("provenance",json.dumps(r).encode(),self.out),r["record_sha256"])
    def test_digest(self):
        r=self.result();r["record_sha256"]="wrong"
        with self.assertRaisesRegex(ValueError,"digest mismatch"):v.validate_result("provenance",json.dumps(r).encode(),self.out)
    def test_authority(self):
        r=self.result();r["release_authority"]=True
        with self.assertRaisesRegex(ValueError,"unexpected result"):v.validate_result("provenance",json.dumps(r).encode(),self.out)
    def test_duplicate(self):
        r=json.dumps(self.result()).encode()
        with self.assertRaisesRegex(ValueError,"result inventory"):v.validate_result("provenance",r+b"\n"+r,self.out)
if __name__=="__main__":unittest.main()
