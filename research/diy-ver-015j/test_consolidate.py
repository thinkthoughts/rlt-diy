import json,tempfile,unittest
from pathlib import Path
import consolidate as c
class Checks(unittest.TestCase):
    def setUp(self):
        t=tempfile.TemporaryDirectory();self.addCleanup(t.cleanup);self.root=Path(t.name)
        self.stage={"commit":"a"*40};self.rec={"status":"MATCH","checkout":"a"*40,"acceptance":"PENDING","release_authority":False}
    def row(self):
        raw=json.dumps(self.rec).encode();(self.root/"record.json").write_bytes(raw)
        return {"id":"case","path":"record.json","sha256":c.sha(raw),"verdict":"MATCH"}
    def test_match(self):self.assertEqual(c.check_record(self.root,self.row(),self.stage)["verdict"],"MATCH")
    def test_digest(self):
        r=self.row();r["sha256"]="wrong"
        with self.assertRaisesRegex(ValueError,"digest mismatch"):c.check_record(self.root,r,self.stage)
    def test_verdict(self):
        r=self.row();r["verdict"]="other"
        with self.assertRaisesRegex(ValueError,"verdict mismatch"):c.check_record(self.root,r,self.stage)
    def test_authority(self):
        self.rec["release_authority"]=True
        with self.assertRaisesRegex(ValueError,"authority mismatch"):c.check_record(self.root,self.row(),self.stage)
    def test_checkout(self):
        self.rec["checkout"]="b"*40
        with self.assertRaisesRegex(ValueError,"checkout mismatch"):c.check_record(self.root,self.row(),self.stage)
    def test_duplicate(self):
        with self.assertRaisesRegex(ValueError,"duplicate key"):c.parse(b'{"x":1,"x":2}')
    def test_missing(self):
        r=self.row();(self.root/"record.json").unlink()
        with self.assertRaisesRegex(ValueError,"missing or unsafe"):c.check_record(self.root,r,self.stage)
    def test_register(self):
        reg=c.parse((c.HERE/"register.json").read_bytes());self.assertEqual(len(c.validate(reg)),11)
    def test_duplicate_inventory(self):
        reg=c.parse((c.HERE/"register.json").read_bytes());reg["records"][1]=reg["records"][0]
        with self.assertRaisesRegex(ValueError,"record inventory"):c.validate(reg)
    def test_finding(self):
        reg=c.parse((c.HERE/"register.json").read_bytes());reg["findings"]["F1"]="CLOSED"
        with self.assertRaisesRegex(ValueError,"finding status"):c.validate(reg)
if __name__=="__main__":unittest.main()
