import tempfile
import unittest
from pathlib import Path
from resolve import resolve, SCOPES, review, main

class Checks(unittest.TestCase):
    def setUp(self):
        t = tempfile.TemporaryDirectory()
        self.addCleanup(t.cleanup)
        self.root = Path(t.name)
        self.policy = self.root / "acceptance.json"
        self.private = self.root / "private.pem"
        self.public = self.root / "public.pem"
        review.openssl(["genpkey","-algorithm","ED25519","-out",self.private])
        review.openssl(["pkey","-in",self.private,"-pubout","-out",self.public])
        self.subject = {"repository":"synthetic", "commit":"a"*40,
                        "artifact_anchor_sha256":"b"*64}
        self.p = {"schema_version":1,"subject":self.subject,"obligations":{}}
        self.refs = {}
        for s in SCOPES:
            data = ("synthetic evidence " + s).encode()
            h = review.digest(data)
            (self.root / (h+".evidence")).write_bytes(data)
            self.refs[s] = h
            pol = {"schema_version":1,"reviewer_id":"reviewer-B",
                   "public_key_sha256":review.digest(review.public_der(self.public)),
                   "subject":self.subject,"allowed_scopes":[s],
                   "excluded_author_ids":["author-A"]}
            raw = review.canonical(pol)
            self.p["obligations"][s] = {"policy_sha256":review.digest(raw),
                                        "evidence_sha256":[h]}
            (self.root / (s+".policy.tmp")).write_bytes(raw)
        self.write_policy()

    def write_policy(self):
        self.policy.write_bytes(review.canonical(self.p))
        self.anchor = review.digest(self.policy.read_bytes())

    def add(self, s, decision="PASS", refs=None, rid=None):
        (self.root / (s+".policy.json")).write_bytes((self.root/(s+".policy.tmp")).read_bytes())
        (self.root / (s+".public.pem")).write_bytes(self.public.read_bytes())
        r = {"schema_version":1,"review_id":rid or s,"reviewer_id":"reviewer-B",
             "subject":self.subject,"scope":s,"decision":decision,
             "evidence_sha256":refs if refs is not None else [self.refs[s]],
             "limitations":["Synthetic scenario only."]}
        rp = self.root / "review.tmp"
        rp.write_bytes(review.canonical(r))
        review.sign(rp,self.private,self.root/(s+".envelope.json"))

    def check(self):
        return resolve(self.root,self.policy,self.anchor)

    def reject(self):
        with self.assertRaises((review.Rejected,OSError)):
            self.check()

    def test_no_reviews(self):
        self.assertEqual(self.check()["status"],"PENDING_OBLIGATIONS")

    def test_partial_pass(self):
        self.add("statement_fidelity")
        r=self.check()
        self.assertEqual(r["obligations"]["statement_fidelity"],"REPORTED_PASS_RESOLVED")
        self.assertEqual(r["status"],"PENDING_OBLIGATIONS")

    def test_dsc_like_mixed_result(self):
        self.add("statement_fidelity")
        self.add("software_execution","FAIL")
        self.assertEqual(self.check()["status"],"BLOCKED_REPORTED_FAILURE")

    def test_all_pass_not_approval(self):
        for s in SCOPES: self.add(s)
        r=self.check()
        self.assertEqual(r["status"],"ALL_SCOPED_REPORTS_RESOLVED")
        self.assertEqual(r["acceptance"],"PENDING")
        self.assertFalse(r["release_authority"])

    def test_reported_pending(self):
        self.add("software_execution","PENDING")
        self.assertEqual(self.check()["obligations"]["software_execution"],"REPORTED_PENDING_RESOLVED")

    def test_missing_evidence(self):
        s="software_execution"; self.add(s)
        (self.root/(self.refs[s]+".evidence")).unlink()
        self.reject()

    def test_changed_evidence(self):
        s="software_execution"; self.add(s)
        (self.root/(self.refs[s]+".evidence")).write_bytes(b"tampered")
        self.reject()

    def test_signed_wrong_evidence(self):
        self.add("software_execution",refs=[self.refs["statement_fidelity"]])
        self.reject()

    def test_incomplete_review(self):
        (self.root/"software_execution.envelope.json").write_bytes(b"{}")
        self.reject()

    def test_wrong_policy_anchor(self):
        self.anchor="0"*64
        self.reject()

    def test_removed_obligation(self):
        del self.p["obligations"]["physical_validation"]
        self.write_policy(); self.reject()

    def test_changed_scope_policy(self):
        s="software_execution"; self.add(s)
        (self.root/(s+".policy.json")).write_bytes(b"{}")
        self.reject()

    def test_duplicate_review_id(self):
        self.add("software_execution",rid="same")
        self.add("statement_fidelity",rid="same")
        self.reject()

    def test_symlink_evidence(self):
        s="software_execution"; self.add(s)
        f=self.root/(self.refs[s]+".evidence"); f.unlink()
        f.symlink_to(self.policy)
        self.reject()

    def test_gate(self):
        self.assertEqual(main(["resolve.py",str(self.root),str(self.policy),self.anchor]),2)

if __name__=="__main__":
    unittest.main()
