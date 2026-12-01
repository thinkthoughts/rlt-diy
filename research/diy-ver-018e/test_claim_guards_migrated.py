"""Targeted claim guard controls; mock external dependencies, not the predicates."""
import unittest
from unittest.mock import patch
from pathlib import Path
from tempfile import TemporaryDirectory
from types import SimpleNamespace
from contextlib import ExitStack
import sys
import claim017b as c
from claim017b import review

class Guards(unittest.TestCase):
    def setUp(self):
        t=TemporaryDirectory();self.addCleanup(t.cleanup)
        self.root=Path(t.name);self.repo=self.root/"repo";self.repo.mkdir()
        self.out=self.root/"out";self.anchor="a"*64
        with patch.object(c.reproduce.pack,"blob",return_value=b"pinned"):
            self.reg=c.expected_claim(self.repo,"DIY-D1-002",self.anchor)
        self.raw=review.canonical(self.reg)
    def test_M081(self):
        with patch.object(c.reproduce.pack,"blob",side_effect=AssertionError("invalid anchor reached blob lookup")):
            with self.assertRaisesRegex(ValueError,"^package anchor$"):
                c.expected_claim(self.repo,"DIY-D1-002","invalid")
    def test_M084(self):
        with patch.object(c.reproduce.pack,"blob",return_value=b"pinned"), patch.object(c.reproduce,"source_check",return_value={"status":"OTHER"}):
            with self.assertRaisesRegex(ValueError,"^source result$"):
                c.bind(self.repo,None,None,self.anchor,"DIY-D1-002",self.raw,review.digest(self.raw))
    def run_claim(self,out=None,dirty=False,changed=False,source_changed=False):
        # Valid synthetic downstream responses ensure bypasses reach an assertion, not an accidental crash.
        summary=review.canonical(dict(run=11,failures=0,errors=0,skipped=0,expected_failures=0,unexpected_successes=0,successful=True))
        gate=review.canonical(dict(status="SYNTHETIC_MATCH",acceptance="PENDING",rows=3,outputs=2,total_base_units=23,chain_verified=False,signature_verified=False))
        procs=[SimpleNamespace(stdout=b"DIY_TEST_RESULT "+summary+b"\n",stderr=b"",returncode=0),SimpleNamespace(stdout=gate,stderr=b"",returncode=2)]
        with ExitStack() as stack:
            stack.enter_context(patch.object(c,"bind",return_value=self.reg))
            stack.enter_context(patch.object(c.reproduce,"identity",side_effect=[{"commit":"a"},{"commit":"b" if changed else "a"}]))
            stack.enter_context(patch.object(c.reproduce,"git",side_effect=[b" M file" if dirty else b"",b""]))
            stack.enter_context(patch.object(c.reproduce.pack,"blob",return_value=b"changed" if source_changed else b"pinned"))
            stack.enter_context(patch.object(c.review.subprocess,"run",side_effect=procs))
            try:
                return c.run(self.repo,None,None,self.anchor,"DIY-D1-002",self.raw,review.digest(self.raw),out or self.out)
            except FileExistsError as e:
                self.fail("output guard bypassed: "+str(e))
    def test_M092(self):
        self.out.mkdir()
        with self.assertRaisesRegex(ValueError,"^output exists$"):self.run_claim()
    def test_M093(self):
        with self.assertRaisesRegex(ValueError,"^output inside repository$"):self.run_claim(out=self.repo/"out")
    def test_M094(self):
        with self.assertRaisesRegex(ValueError,"^dirty checkout$"):self.run_claim(dirty=True)
    def test_M095(self):
        with self.assertRaisesRegex(ValueError,"^source changed$"):self.run_claim(source_changed=True)
    def test_M096(self):
        with self.assertRaisesRegex(ValueError,"^checkout changed$"):self.run_claim(changed=True)
    def review_case(self,identity_bad=False,evidence_bad=False):
        e=review.canonical(dict(registration_sha256=review.digest(self.raw),claim_id="other" if identity_bad else self.reg["claim_id"],subject=self.reg["subject"]))
        b=dict(subject=self.reg["subject"],axis="software_execution",decision="PASS",evidence_sha256=[review.digest(e), "0"*64 if evidence_bad else review.digest(self.raw)])
        with patch.object(c.axis_review,"verify_signature",return_value=b):
            return c.bind_review(b"",b"","a"*64,e,self.raw)
    def test_M097(self):
        with self.assertRaisesRegex(ValueError,"^review/record identity mismatch$"):self.review_case(identity_bad=True)
    def test_M098(self):
        with self.assertRaisesRegex(ValueError,"^review evidence binding$"):self.review_case(evidence_bad=True)
    def test_positive_run(self):
        self.assertEqual(self.run_claim()["status"],"PINNED_CLAIM_EXECUTION_MATCH")
    def test_positive_review(self):
        self.assertEqual(self.review_case()["status"],"SIGNED_EXECUTION_REFERENCE_MATCH")
