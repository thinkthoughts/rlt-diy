import unittest
from independence017e import describe
class Checks(unittest.TestCase):
    def setUp(self):
        self.roles={"reviewers":{"a":{"reviewer_id":"r1","key_sha256":"k1"},"b":{"reviewer_id":"r2","key_sha256":"k2"}}}
        self.active={("x","a"):"v1",("x","b"):"v2"}
        self.verified={"v1":{"decision":"PASS"},"v2":{"decision":"PASS"}}
        self.rows={"x":{"required":True,"pass":2,"fail":0,"quorum":2}}
    def get(self,d=()):return describe(self.roles,self.active,self.verified,self.rows,d)
    def test_resolved(self):
        x=self.get();self.assertTrue(x["required_key_quorums_met"]);self.assertEqual(x["current_pass_credentials"],2)
    def test_no_human_inference(self):
        x=self.get()
        for k in ("distinct_human_reviewers_verified","human_independence_verified","independent_judgment_verified","independent_acceptance_verified"):self.assertIs(x[k],False)
    def test_pending(self):
        self.rows["x"]["pass"]=1;self.verified["v2"]["decision"]="PENDING"
        x=self.get();self.assertFalse(x["required_key_quorums_met"]);self.assertEqual(x["current_signing_credentials"],2);self.assertEqual(x["current_pass_credentials"],1)
    def test_no_votes(self):
        self.active={};self.verified={};self.rows["x"]["pass"]=0
        self.assertEqual(self.get()["current_signing_credentials"],0)
    def test_retired_not_counted(self):
        self.active.pop(("x","b"));self.rows["x"]["pass"]=1
        self.assertEqual(self.get()["current_pass_credentials"],1)
    def test_dissent(self):
        self.assertTrue(self.get([{"axis":"x"}])["reported_dissent_present"])
        self.assertTrue(self.get([{"axis":"x"}])["required_key_quorums_met"])
    def test_current_fail(self):
        self.rows["x"]["fail"]=1
        self.assertTrue(self.get()["reported_dissent_present"])
    def test_distinct_counts(self):
        x=self.get();self.assertEqual(x["registered_reviewer_ids"],2);self.assertEqual(x["registered_reviewer_keys"],2)
if __name__=="__main__":unittest.main()
