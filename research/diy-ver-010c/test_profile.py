import unittest
from unittest.mock import patch
import profile_check as p
from profile_check import review

class Checks(unittest.TestCase):
    def setUp(self):
        self.p={"schema_version":1,"subject":{"repository":"synthetic","commit":"a"*40,
                 "artifact_anchor_sha256":"b"*64},"category":"mathematics","obligations":{}}
        self.reset("mathematics")
    def reset(self,category):
        self.p["category"]=category
        self.p["obligations"]={a:{"classification":"REQUIRED" if a in p.MINIMUM[category] else "INAPPLICABLE",
                                  "rationale":"Synthetic profile rationale.","revisit_condition":None}
                               for a in p.AXES}
    def check(self):
        raw=review.canonical(self.p);return p.applicability(raw,review.digest(raw))
    def reject(self):
        with self.assertRaises(ValueError):self.check()
    def test_mathematics(self):
        r=self.check();self.assertIn("physical_validation",r["inapplicable_axes"])
        self.assertEqual(r["acceptance"],"PENDING")
    def test_all_profiles(self):
        for c in p.MINIMUM:
            with self.subTest(category=c):
                self.reset(c);self.assertEqual(set(self.check()["required_axes"]),p.MINIMUM[c])
    def test_required_omission(self):
        del self.p["obligations"]["lean_check"];self.reject()
    def test_extra_axis(self):
        self.p["obligations"]["extra"]={};self.reject()
    def test_mandatory_inapplicable(self):
        self.p["obligations"]["analytical_proof"]["classification"]="INAPPLICABLE";self.reject()
    def test_mandatory_deferred(self):
        self.p["obligations"]["independent_review"].update(classification="DEFERRED",revisit_condition="later")
        self.reject()
    def test_sustainability_physical(self):
        self.reset("sustainability");self.p["obligations"]["physical_validation"]["classification"]="INAPPLICABLE"
        self.reject()
    def test_deferred(self):
        self.p["obligations"]["lean_check"].update(classification="DEFERRED",revisit_condition="Lean formalization registered")
        self.assertIn("lean_check",self.check()["deferred_axes"])
    def test_deferred_no_trigger(self):
        self.p["obligations"]["lean_check"]["classification"]="DEFERRED";self.reject()
    def test_missing_rationale(self):
        self.p["obligations"]["lean_check"]["rationale"]=" ";self.reject()
    def test_extra_required(self):
        self.p["obligations"]["lean_check"]["classification"]="REQUIRED"
        self.assertIn("lean_check",self.check()["required_axes"])
    def test_invalid_category(self):
        self.p["category"]="unknown";self.reject()
    def test_anchor(self):
        with self.assertRaises(ValueError):p.applicability(review.canonical(self.p),"0"*64)
    def test_no_approval(self):
        for r in self.p["obligations"].values():r["classification"]="REQUIRED"
        x=self.check();self.assertFalse(x["obligations_satisfied"]);self.assertFalse(x["release_authority"])
    def test_missing_tool(self):
        with patch.object(p.shutil,"which",return_value=None):
            with self.assertRaises(ValueError):p.tool("git")
    def test_preflight(self):
        r=p.preflight();self.assertTrue(r["ed25519_roundtrip"]);self.assertFalse(r["dependencies_fully_pinned"])
    def test_usage(self):
        self.assertEqual(p.main(["profile_check.py"]),64)

if __name__=="__main__":
    unittest.main()
