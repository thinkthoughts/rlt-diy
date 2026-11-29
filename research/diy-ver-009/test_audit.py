"""Adversarial characterization of pinned VER-008. Not a release gate."""
import sys
import unittest
from pathlib import Path
HERE=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(HERE/"diy-ver-008"))
import test_integrate as fixture
from integrate import review,offline,resolve,lifecycle,integrate

class Audit(unittest.TestCase):
    def setUp(self):
        self.f=fixture.Checks("test_pending")
        self.addCleanup(self.f.doCleanups)
        self.f.setUp()

    def all_pass(self):
        for scope in resolve.SCOPES:
            self.f.reg(scope)

    def rechain(self):
        prev=lifecycle.ZERO
        for e in self.f.h["events"]:
            e["previous_sha256"]=prev
            prev=review.digest(lifecycle.canonical(e))

    def reject(self, anchor=None):
        with self.assertRaises((ValueError,OSError)):
            self.f.check(anchor)

    def test_positive_control(self):
        self.all_pass()
        r=self.f.check()
        self.assertEqual(r["status"],"READY_FOR_SEPARATE_REVIEW")
        self.assertEqual(r["acceptance"],"PENDING")
        self.assertFalse(r["release_authority"])

    def test_authorization_key_mismatch(self):
        self.f.reg("software_execution")
        for e in self.f.h["events"]:
            if e["kind"]=="AUTHORIZE" and e["data"]["authorization_id"]=="software_execution":
                e["data"]["public_key_sha256"]="f"*64
        self.rechain()
        self.reject()

    def test_authorization_reviewer_mismatch(self):
        self.f.reg("software_execution")
        for e in self.f.h["events"]:
            if e["kind"]=="AUTHORIZE" and e["data"]["authorization_id"]=="software_execution":
                e["data"]["reviewer_id"]="different-reviewer"
        self.rechain()
        self.reject()

    def test_authorization_policy_mismatch(self):
        self.f.reg("software_execution")
        for e in self.f.h["events"]:
            if e["kind"]=="AUTHORIZE" and e["data"]["authorization_id"]=="software_execution":
                e["data"]["policy_sha256"]="f"*64
        self.rechain()
        self.reject()

    def test_valid_envelope_wrong_lifecycle_digest(self):
        self.f.reg("software_execution")
        self.f.h["events"][-1]["data"]["envelope_sha256"]="f"*64
        self.reject()

    def test_valid_envelope_wrong_review_id(self):
        self.f.reg("software_execution")
        self.f.h["events"][-1]["data"]["review_id"]="different-review"
        self.reject()

    def test_scope_policy_inventory_omission(self):
        self.all_pass()
        del self.f.rp["obligations"]["physical_validation"]
        self.reject()

    def test_wrong_package_even_with_valid_commitment(self):
        # A different internally valid package must not match old subject anchor.
        p=self.f.pkg/offline.NAMES[0]
        p.write_bytes(b"other bytes")
        m=offline.parse((self.f.pkg/"manifest.json").read_bytes())
        m["files"][offline.NAMES[0]]["bytes"]=len(p.read_bytes())
        m["files"][offline.NAMES[0]]["sha256"]=review.digest(p.read_bytes())
        (self.f.pkg/"manifest.json").write_bytes(offline.encode(m))
        self.f.commit.unlink()
        offline.issue(self.f.pkg,self.f.commit)
        self.reject()

    def test_signature_corruption_reanchored_history(self):
        self.f.reg("software_execution")
        ep=self.f.reviews/"software_execution.envelope.json"
        e=review.parse(ep.read_bytes()); e["signature_hex"]="0"*128
        ep.write_bytes(review.canonical(e))
        self.f.h["events"][-1]["data"]["envelope_sha256"]=review.digest(ep.read_bytes())
        self.reject()

    def test_revoked_key_current_files_rejected(self):
        self.f.reg("software_execution")
        self.f.add("REVOKE_KEY",{"public_key_sha256":self.f.keyhash})
        self.reject()

    def test_withdrawn_files_rejected(self):
        self.f.reg("software_execution")
        self.f.add("WITHDRAW_REVIEW",{"review_id":"software_execution"})
        self.reject()

    def test_rollback_against_new_external_anchor(self):
        self.all_pass()
        old=self.f.anchor()
        paths=(self.f.hp,self.f.cp,self.f.ip)
        saved=[p.read_bytes() for p in paths]
        self.f.add("REVOKE_KEY",{"public_key_sha256":self.f.keyhash})
        new=self.f.anchor()
        for p,raw in zip(paths,saved): p.write_bytes(raw)
        self.reject(new)
        # Characterization: old anchor cannot establish freshness.
        r=self.f.check(old)
        self.assertEqual(r["status"],"READY_FOR_SEPARATE_REVIEW")
        self.assertFalse(r["checkpoint_freshness_verified"])

    def test_characterize_one_key_all_scopes(self):
        self.all_pass()
        r=self.f.check()
        self.assertEqual(r["status"],"READY_FOR_SEPARATE_REVIEW")
        self.assertFalse(r["independence_verified"])

    def test_characterize_unrelated_evidence_and_source(self):
        # The existing fixture uses arbitrary text instead of real proofs,
        # executions, source files or physical observations.
        self.all_pass()
        r=self.f.check()
        self.assertEqual(r["status"],"READY_FOR_SEPARATE_REVIEW")
        self.assertFalse(r["source_provenance_verified"])
        self.assertFalse(r["scientific_validity_verified"])

    def test_characterize_cross_stream_reuse(self):
        self.all_pass()
        self.f.h["stream_id"]="other-stream"
        # Issue a newly trusted policy for the other stream; signed envelopes
        # themselves contain no stream identity.
        a=self.f.anchor()
        cp=review.parse(self.f.cp.read_bytes())
        cp["stream_id"]="other-stream"
        self.f.cp.write_bytes(lifecycle.canonical(cp))
        ip=review.parse(self.f.ip.read_bytes())
        ip["stream_id"]="other-stream"
        ip["checkpoint_sha256"]=review.digest(self.f.cp.read_bytes())
        self.f.ip.write_bytes(review.canonical(ip))
        r=self.f.check(review.digest(self.f.ip.read_bytes()))
        self.assertEqual(r["status"],"READY_FOR_SEPARATE_REVIEW")
        self.assertFalse(r["release_authority"])

    def test_characterize_exit_two_ambiguity(self):
        from integrate import main
        self.assertEqual(main(["integrate.py"]),2)
        a=self.f.anchor()
        self.assertEqual(main(["integrate.py",str(self.f.pkg),str(self.f.commit),
            str(self.f.reviews),str(self.f.hp),str(self.f.cp),str(self.f.ip),a]),2)

if __name__=="__main__":
    unittest.main()
