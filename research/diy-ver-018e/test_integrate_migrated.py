import tempfile
import unittest
from pathlib import Path
import integrate017e as i
from integrate017e import review

class Checks(unittest.TestCase):
    def setUp(self):
        t=tempfile.TemporaryDirectory();self.addCleanup(t.cleanup)
        self.root=Path(t.name)
        self.subject={"repository":"synthetic","commit":"a"*40,"artifact_anchor_sha256":"b"*64}
        self.body={"schema_version":1,"operator_id":"operator-A","run_id":"run-A",
                   "subject":self.subject,"claim_id":"DIY-D1-002",
                   "registration_sha256":"c"*64,"execution_sha256":"d"*64}
        self.key=self.root/"key";self.pub=self.root/"pub"
        review.openssl(["genpkey","-algorithm","ED25519","-out",self.key])
        review.openssl(["pkey","-in",self.key,"-pubout","-out",self.pub])
        self.kh=review.digest(review.public_der(self.pub))
        self.bp=self.root/"body";self.ep=self.root/"envelope"
    def signed(self):
        self.bp.write_bytes(review.canonical(self.body));i.sign_operator(self.bp,self.key,self.ep)
        return self.ep.read_bytes()
    def test_signature(self):
        self.assertEqual(i.verify_operator(self.signed(),self.pub.read_bytes(),self.kh,self.body),self.body)
    def test_wrong_key_digest(self):
        with self.assertRaises(ValueError):i.verify_operator(self.signed(),self.pub.read_bytes(),"0"*64,self.body)
    def test_wrong_run(self):
        with self.assertRaises(ValueError):i.verify_operator(self.signed(),self.pub.read_bytes(),self.kh,dict(self.body,run_id="run-B"))
    def test_wrong_record(self):
        with self.assertRaises(ValueError):i.verify_operator(self.signed(),self.pub.read_bytes(),self.kh,dict(self.body,execution_sha256="0"*64))
    def test_tampered_signature(self):
        e=review.parse(self.signed());s=e["signature_hex"];e["signature_hex"]=("1" if s[0]=="0" else "0")+s[1:]
        with self.assertRaises((ValueError,review.subprocess.SubprocessError)):
            i.verify_operator(review.canonical(e),self.pub.read_bytes(),self.kh,self.body)
    def test_unknown_claim(self):
        with self.assertRaises(ValueError):i.operator_body(review.canonical(dict(self.body,claim_id="unknown")))
    def test_boolean_version(self):
        with self.assertRaises(ValueError):i.operator_body(review.canonical(dict(self.body,schema_version=True)))
    def test_extra_field(self):
        with self.assertRaises(ValueError):i.operator_body(review.canonical(dict(self.body,extra=True)))
    def record(self):
        reg={"claim_id":"DIY-D1-002","subject":self.subject};rr=review.canonical(reg)
        ts={"run":11,"failures":0,"errors":0,"skipped":0,"expected_failures":0,"unexpected_successes":0,"successful":True}
        gs={"status":"SYNTHETIC_MATCH","acceptance":"PENDING","rows":3,"outputs":2,"total_base_units":23,"chain_verified":False,"signature_verified":False}
        rows=[]
        for stage,result,out,tail,rc in (("tests",ts,b"DIY_TEST_RESULT "+review.canonical(ts)+b"\n",["-I","-c",i.claim.TEST_DRIVER],0),
                  ("gate",gs,review.canonical(gs),["-I","verify.py","batch.json","fixture.json"],2)):
            (self.root/(stage+".stdout")).write_bytes(out);(self.root/(stage+".stderr")).write_bytes(b"")
            rows.append({"stage":stage,"argv":["/usr/bin/python3",*tail],"returncode":rc,
                         "stdout_sha256":review.digest(out),"stderr_sha256":review.digest(b""),"result":result})
        e={"schema_version":1,"kind":"local_claim_execution","registration_sha256":review.digest(rr),
           "claim_id":reg["claim_id"],"subject":self.subject,"checkout":{"commit":"e"*40,"tree":"f"*40},
           "python":"synthetic","runner_sha256":"a"*64,"executions":rows,"status":"PINNED_CLAIM_EXECUTION_MATCH",
           "acceptance":"PENDING","release_authority":False,"operator_authenticated":False,"semantic_validity_verified":False}
        return e,reg,rr
    def check(self,e,r,rr):return i.checked_record(review.canonical(e),r,rr,self.root)
    def test_record(self):
        e,r,rr=self.record();self.assertEqual(self.check(e,r,rr),e)
    def test_log_tamper(self):
        e,r,rr=self.record();(self.root/"tests.stdout").write_bytes(b"changed")
        with self.assertRaises(ValueError):self.check(e,r,rr)
    def test_record_result_tamper(self):
        e,r,rr=self.record();e["executions"][0]["result"]["run"]=0
        with self.assertRaises(ValueError):self.check(e,r,rr)
    def test_command_tamper(self):
        e,r,rr=self.record();e["executions"][1]["argv"].append("other")
        with self.assertRaises(ValueError):self.check(e,r,rr)
    def test_registration_tamper(self):
        e,r,rr=self.record();e["registration_sha256"]="0"*64
        with self.assertRaises(ValueError):self.check(e,r,rr)
    def test_no_release(self):
        e,r,rr=self.record();e["release_authority"]=True
        with self.assertRaises(ValueError):self.check(e,r,rr)
    def test_usage(self):self.assertEqual(i.main(["integrate.py"]),64)

if __name__=="__main__":unittest.main()
