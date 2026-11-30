import unittest
from axis016a import retained_dissent
class Checks(unittest.TestCase):
    def setUp(self):
        self.s={"subject":1};self.a={"key":"k"};self.h="a"*64
        self.records={"f":dict(subject=self.s,axis="software_execution",state="WITHDRAWN",authorization=self.a,envelope_sha256=self.h,supersedes=None)}
        self.v={"f":{"decision":"FAIL","limitations":[]}}
    def result(self):return retained_dissent(self.records,self.v,self.s)
    def successor(self,decision="PASS",link=True):
        self.records["f"]["state"]="SUPERSEDED"
        self.records["p"]=dict(self.records["f"],state="CURRENT",supersedes="f",envelope_sha256="b"*64)
        self.v["p"]={"decision":decision,"limitations":["supersedes-sha256:"+self.h] if link else []}
    def test_withdrawal(self):self.assertEqual(len(self.result()),1)
    def test_revocation(self):
        self.records["f"]["state"]="AUTHORIZATION_REVOKED";self.assertEqual(len(self.result()),1)
    def test_key_revocation(self):
        self.records["f"]["state"]="KEY_REVOKED";self.assertEqual(len(self.result()),1)
    def test_signed_pass(self):self.successor();self.assertEqual(self.result(),[])
    def test_pending(self):self.successor("PENDING");self.assertEqual(len(self.result()),1)
    def test_unsigned_link(self):self.successor(link=False);self.assertEqual(len(self.result()),1)
    def test_other_key(self):
        self.successor();self.records["p"]["authorization"]={"key":"other"};self.assertEqual(len(self.result()),1)
    def test_other_axis(self):
        self.successor();self.records["p"]["axis"]="other";self.assertEqual(len(self.result()),1)
    def test_other_subject(self):
        self.records["f"]["subject"]={"subject":2};self.assertEqual(self.result(),[])
    def test_wrong_digest(self):
        self.successor();self.v["p"]["limitations"]=["supersedes-sha256:"+"b"*64];self.assertEqual(len(self.result()),1)
if __name__=="__main__":unittest.main()
