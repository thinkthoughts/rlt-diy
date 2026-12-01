import unittest
from unittest.mock import patch
import claim017b as c
from claim017b import review

class Checks(unittest.TestCase):
    def registration(self,name="DIY-D1-002"):
        with patch.object(c.reproduce.pack,"blob",return_value=b"pinned"):
            return c.expected_claim(None,name,"a"*64)
    def test_d1(self):
        r=self.registration();self.assertEqual(r["expected_test_count"],11)
        self.assertEqual(len(r["sources"]),6)
    def test_s1(self):
        r=self.registration("DIY-S1-002");self.assertEqual(r["expected_test_count"],12)
        self.assertEqual(len(r["sources"]),5)
    def test_unknown(self):
        try:
            with self.assertRaisesRegex(ValueError,"^unknown claim$"):self.registration("other")
        except KeyError as e:
            self.fail("unknown claim reached lookup: "+str(e))
    def test_registration_tamper(self):
        r=self.registration();r["subject"]["commit"]="f"*40;raw=review.canonical(r)
        with patch.object(c.reproduce.pack,"blob",return_value=b"pinned"), patch.object(c.reproduce,"source_check",side_effect=AssertionError("registration mismatch reached source check")):
            with self.assertRaisesRegex(ValueError,"^claim registration differs from pinned source profile$"):c.bind(None,None,None,"a"*64,"DIY-D1-002",raw,review.digest(raw))
    def test_anchor(self):
        raw=review.canonical(self.registration())
        with patch.object(c.reproduce.pack,"blob",side_effect=AssertionError("invalid registration anchor reached blob lookup")):
            with self.assertRaisesRegex(ValueError,"^registration anchor mismatch$"):c.bind(None,None,None,"a"*64,"DIY-D1-002",raw,"0"*64)
    def summary(self,n=11,**kw):
        d={"run":n,"failures":0,"errors":0,"skipped":0,"expected_failures":0,"unexpected_successes":0,"successful":True}
        d.update(kw);return b"DIY_TEST_RESULT "+review.canonical(d)+b"\n"
    def test_summary(self):
        self.assertEqual(c.validate_test_summary(self.summary(),11,0)["run"],11)
    def test_zero_tests(self):
        with self.assertRaises(ValueError):c.validate_test_summary(self.summary(0),11,0)
    def test_skips(self):
        with self.assertRaises(ValueError):c.validate_test_summary(self.summary(skipped=1),11,0)
    def test_failed_exit(self):
        with self.assertRaises(ValueError):c.validate_test_summary(self.summary(),11,1)
    def test_duplicate_summary(self):
        with self.assertRaises(ValueError):c.validate_test_summary(self.summary()*2,11,0)
    def gate(self):
        return {"status":"SYNTHETIC_MATCH","acceptance":"PENDING","rows":3,"outputs":2,
                "total_base_units":23,"chain_verified":False,"signature_verified":False}
    def test_gate(self):
        self.assertEqual(c.validate_gate(review.canonical(self.gate()),"DIY-D1-002",2)["total_base_units"],23)
    def test_gate_wrong_exit(self):
        with self.assertRaises(ValueError):c.validate_gate(review.canonical(self.gate()),"DIY-D1-002",0)
    def test_gate_wrong_result(self):
        d=self.gate();d["total_base_units"]=24
        with self.assertRaises(ValueError):c.validate_gate(review.canonical(d),"DIY-D1-002",2)
    def test_gate_no_approval(self):
        d=self.gate();d["acceptance"]="APPROVED"
        with self.assertRaises(ValueError):c.validate_gate(review.canonical(d),"DIY-D1-002",2)
    def test_usage(self):
        self.assertEqual(c.main(["claim.py"]),64)

if __name__=="__main__":unittest.main()
