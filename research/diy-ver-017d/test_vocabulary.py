import unittest,json
from pathlib import Path
import vocabulary017d as v
import axis017d as a
import decision
class Checks(unittest.TestCase):
    def setUp(self):
        self.rows={"a":dict(pass_=0,fail=0,pending=0,quorum=2)}
        self.rows["a"]["pass"]=self.rows["a"].pop("pass_")
        self.app=dict(required_axes=["a"],deferred_axes=[],inapplicable_axes=[])
    def result(self,d=()):return v.describe(self.rows,self.app,d)["a"]
    def test_pending(self):self.assertEqual(self.result()["reported_evidence_status"],"PENDING")
    def test_pass(self):
        self.rows["a"]["pass"]=1
        self.assertEqual(self.result()["reported_evidence_status"],"REPORTED_PASS")
        self.assertFalse(self.result()["key_quorum_met"])
    def test_quorum(self):
        self.rows["a"]["pass"]=2
        self.assertTrue(self.result()["key_quorum_met"])
        self.assertEqual(self.result()["reported_evidence_status"],"REPORTED_PASS")
        self.assertFalse(self.result()["semantic_status_verified"])
    def test_fail(self):
        self.rows["a"].update({"pass":2,"fail":1})
        self.assertEqual(self.result()["reported_evidence_status"],"FAIL")
    def test_retained(self):self.assertEqual(self.result([{"axis":"a"}])["reported_evidence_status"],"FAIL")
    def test_deferred(self):
        self.app.update(required_axes=[],deferred_axes=["a"])
        self.assertEqual(self.result()["reported_evidence_status"],"PENDING")
    def test_inapplicable(self):
        self.app.update(required_axes=[],inapplicable_axes=["a"])
        self.assertEqual(self.result()["reported_evidence_status"],"PENDING")
    def test_inventory(self):
        self.app["required_axes"]=[]
        with self.assertRaisesRegex(ValueError,"axis mismatch"):self.result()
    def test_duplicate(self):
        self.app["deferred_axes"]=["a"]
        with self.assertRaisesRegex(ValueError,"duplicate"):self.result()
    def test_registry(self):
        here=Path(__file__).resolve().parent
        x=json.loads((here/"vocabulary.json").read_text())
        schema=json.loads((here.parent/"diy-ver-001/register.schema.json").read_text())
        self.assertEqual(x["specification_statuses"],schema["$defs"]["axis"]["properties"]["status"]["enum"])
        self.assertEqual(tuple(x["specification_statuses"]),v.SPEC)
        self.assertEqual(tuple(x["review_decisions"]),v.REVIEW)
        self.assertEqual(tuple(x["applicability"]),v.CLASSIFICATIONS)
        self.assertEqual(x["decision_exits"],decision.CODES)
        self.assertEqual(x["review_to_reported_status"],dict(v.REPORTED))
        self.assertEqual(set(a.AXES),set(schema["properties"]["records"]["items"]["properties"]["axes"]["required"]))
if __name__=="__main__":unittest.main()
