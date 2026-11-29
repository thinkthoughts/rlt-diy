import json
import tempfile
import unittest
from pathlib import Path
from review import canonical,digest,public_der,openssl,sign,verify,Rejected,main

class Checks(unittest.TestCase):
    def setUp(self):
        t=tempfile.TemporaryDirectory()
        self.addCleanup(t.cleanup)
        self.root=Path(t.name)
        self.private=self.root/"private.pem"; self.public=self.root/"public.pem"
        openssl(["genpkey","-algorithm","ED25519","-out",self.private])
        openssl(["pkey","-in",self.private,"-pubout","-out",self.public])
        self.r={"schema_version":1,"review_id":"synthetic-001","reviewer_id":"reviewer-B",
                "subject":{"repository":"synthetic","commit":"a"*40,"artifact_anchor_sha256":"b"*64},
                "scope":"software_execution","decision":"PASS","evidence_sha256":["c"*64],
                "limitations":["Synthetic test only."]}
        self.p={"schema_version":1,"reviewer_id":"reviewer-B",
                "public_key_sha256":digest(public_der(self.public)),"subject":self.r["subject"].copy(),
                "allowed_scopes":["software_execution"],"excluded_author_ids":["author-A"]}
        self.rp=self.root/"review.json"; self.pp=self.root/"policy.json"; self.ep=self.root/"envelope.json"
        self.rp.write_bytes(canonical(self.r)); self.write_policy()
        sign(self.rp,self.private,self.ep)

    def write_policy(self):
        self.pp.write_bytes(canonical(self.p)); self.anchor=digest(self.pp.read_bytes())

    def check(self):
        return verify(self.ep,self.public,self.pp,self.anchor)

    def reject(self):
        with self.assertRaises(Rejected):
            self.check()

    def mutate(self,fn):
        e=json.loads(self.ep.read_bytes()); fn(e); self.ep.write_bytes(canonical(e))

    def test_positive(self):
        r=self.check()
        self.assertTrue(r["signature_verified"])
        self.assertEqual(r["reported_decision"],"PASS")
        self.assertEqual(r["acceptance"],"PENDING")
        self.assertFalse(r["independence_verified"])

    def test_gate(self):
        self.assertEqual(main(["review.py","verify",str(self.ep),str(self.public),
                               str(self.pp),self.anchor]),2)

    def test_tampered_decision(self):
        self.mutate(lambda e:e["review"].update(decision="FAIL")); self.reject()

    def test_tampered_evidence(self):
        self.mutate(lambda e:e["review"].update(evidence_sha256=["d"*64])); self.reject()

    def test_tampered_signature(self):
        self.mutate(lambda e:e.update(signature_hex="0"*128)); self.reject()

    def test_wrong_policy_anchor(self):
        self.anchor="0"*64; self.reject()

    def test_joint_policy_tamper(self):
        self.p["allowed_scopes"].append("physical_validation")
        self.pp.write_bytes(canonical(self.p)); self.reject()

    def test_wrong_subject(self):
        self.p["subject"]["commit"]="d"*40; self.write_policy(); self.reject()

    def test_scope_denied(self):
        self.p["allowed_scopes"]=["statement_fidelity"]; self.write_policy(); self.reject()

    def test_reviewer_denied(self):
        self.p["reviewer_id"]="reviewer-C"; self.write_policy(); self.reject()

    def test_self_review(self):
        self.p["excluded_author_ids"].append("reviewer-B"); self.write_policy(); self.reject()

    def test_wrong_key(self):
        key=self.root/"other.pem"
        openssl(["genpkey","-algorithm","ED25519","-out",key])
        openssl(["pkey","-in",key,"-pubout","-out",self.public]); self.reject()

    def test_duplicate_key(self):
        self.ep.write_bytes(b'{"review":{},"review":{}}'); self.reject()

    def test_fabricated_release(self):
        self.mutate(lambda e:e["review"].update(decision="APPROVED")); self.reject()

    def test_no_overwrite(self):
        with self.assertRaises(FileExistsError):
            sign(self.rp,self.private,self.ep)

if __name__=="__main__":
    unittest.main()
