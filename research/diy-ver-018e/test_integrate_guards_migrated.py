"""Integrated guard controls with isolated synthetic dependencies."""
import unittest
from unittest.mock import patch
from contextlib import ExitStack
from tempfile import TemporaryDirectory
from pathlib import Path
import integrate017e as i
from integrate017e import review
import test_integrate_migrated as fixture

class Guards(unittest.TestCase):
    def setUp(self):
        t=TemporaryDirectory();self.addCleanup(t.cleanup)
        self.root=Path(t.name)
        self.subject={"repository":"synthetic","commit":"a"*40,"artifact_anchor_sha256":"b"*64}
        self.body=dict(schema_version=1,operator_id="operator-A",run_id="run-A",subject=self.subject,claim_id="DIY-D1-002",registration_sha256="c"*64,execution_sha256="d"*64)
    def reject(self,msg,fn,*args):
        with self.assertRaisesRegex(ValueError,"^"+msg+"$"):fn(*args)
    def test_M002(self):
        self.reject("operator identity",i.operator_body,review.canonical(dict(self.body,operator_id="")))
    def test_M004(self):
        self.reject("record digest",i.operator_body,review.canonical(dict(self.body,registration_sha256="bad")))
    def test_M005(self):
        p=self.root/"body";p.write_bytes(review.canonical(self.body))
        def short_sig(args):Path(args[args.index("-out")+1]).write_bytes(b"x")
        with patch.object(review,"openssl",side_effect=short_sig):
            self.reject("signature length",i.sign_operator,p,self.root/"key",self.root/"envelope")
    def test_M007(self):
        raw=review.canonical(dict(body=self.body,signature_hex="00"))
        with patch.object(review,"public_der",return_value=b"key"),patch.object(review,"openssl",return_value=None):
            self.reject("signature syntax",i.verify_operator,raw,b"key",review.digest(b"key"),self.body)
    def record_case(self,mut):
        e,r,rr=fixture.Checks.record(self)
        mut(e)
        return i.checked_record(review.canonical(e),r,rr,self.root)
    def test_M011(self):
        self.reject("checkout syntax",self.record_case,lambda e:e["checkout"].update(commit="bad"))
    def test_M012(self):
        self.reject("runtime record",self.record_case,lambda e:e.update(python=""))
    def test_M013(self):
        self.reject("execution inventory",self.record_case,lambda e:e["executions"].pop())
    def test_M014(self):
        self.reject("stage order",self.record_case,lambda e:e["executions"][0].update(stage="gate"))
    def test_M015(self):
        self.reject("argv syntax",self.record_case,lambda e:e["executions"][0]["argv"].__setitem__(0,"python"))
    def test_M017(self):
        self.reject("log digest mismatch",self.record_case,lambda e:e["executions"][0].update(stdout_sha256="0"*64))
    def evaluate_case(self,bad=None):
        root=self.root/"inputs";root.mkdir()
        rr=review.canonical(dict(subject=self.subject,claim_id="DIY-D1-002"))
        er=b"execution";op=b"operator"
        ap=dict(subject=self.subject,evidence={"software_execution":[i.digest(x) for x in (rr,er,op)]})
        if bad=="M027":ap["subject"]=dict(self.subject,commit="0"*40)
        if bad=="M028":ap["evidence"]["software_execution"]=["0"*64]
        ar=review.canonical(ap)
        files={"registration.json":rr,"execution.json":er,"operator.json":op,"operator.pem":b"key","axis-policy.json":ar}
        for n,v in files.items():(root/n).write_bytes(v)
        p=dict(schema_version=1,claim_id="DIY-D1-002",package_anchor="a"*64,registration_sha256=i.digest(rr),execution_sha256=i.digest(er),operator_id="operator-A",operator_key_sha256="b"*64,run_id="run-A",operator_envelope_sha256=i.digest(op),axis_policy_sha256=i.digest(ar),checker_commit="e"*40)
        if bad=="M020":p["schema_version"]=2
        if bad=="M021":p["package_anchor"]="bad"
        if bad=="M023":p["execution_sha256"]="0"*64
        if bad=="M025":p["operator_envelope_sha256"]="0"*64
        if bad=="M026":p["axis_policy_sha256"]="0"*64
        raw=review.canonical(p)
        anchor="0"*64 if bad=="M019" else i.digest(raw)
        if bad=="M022":
            alias=self.root/"alias";alias.symlink_to(root,target_is_directory=True);root=alias
        e=dict(checkout=dict(commit="e"*40,tree="f"*40),runner_sha256=i.digest(b"runner"))
        axis=dict(subject=dict(self.subject,commit="0"*40) if bad=="M030" else self.subject,status="PENDING_REQUIRED_QUORUMS",claim_category_binding_verified=True,category="software",operator_credential_separation_verified=True,reviewer_credential_assessment={},vocabulary_version=1,axis_vocabulary={},policy_evidence_integrity_verified=True,policy_evidence_inventory={},trusted_current_reference_match=True,trusted_current_reference={})
        with ExitStack() as s:
            # Read from controlled inventory even for the symlink-root negative case.
            s.enter_context(patch.object(i,"read",side_effect=lambda path:files[Path(path).name]))
            s.enter_context(patch.object(i.claim,"bind",return_value=review.parse(rr)))
            s.enter_context(patch.object(i,"checked_record",return_value=e))
            s.enter_context(patch.object(i.provenance017,"check",return_value=None))
            s.enter_context(patch.object(i.claim.reproduce.pack,"blob",return_value=b"wrong" if bad=="M024" else b"runner"))
            s.enter_context(patch.object(i.claim.reproduce,"git",return_value=b"f"*40))
            s.enter_context(patch.object(i,"verify_operator",return_value=self.body))
            s.enter_context(patch.object(i.profiles,"preflight",return_value={}))
            s.enter_context(patch.object(i.candidate_claim,"run",return_value={"status":"OTHER" if bad=="M029" else "PINNED_CLAIM_EXECUTION_MATCH"}))
            s.enter_context(patch.object(i.axis_review,"evaluate",return_value=axis))
            return i.evaluate(self.root,None,None,root,raw,anchor,b"",b"","",b"",b"",self.root/"fresh",{})
    def test_M019(self):
        self.reject("integration policy anchor",self.evaluate_case,"M019")
    def test_M020(self):
        self.reject("integration version",self.evaluate_case,"M020")
    def test_M021(self):
        self.reject("policy digests",self.evaluate_case,"M021")
    def test_M022(self):
        self.reject("input root",self.evaluate_case,"M022")
    def test_M023(self):
        self.reject("execution anchor",self.evaluate_case,"M023")
    def test_M024(self):
        self.reject("recorded checker identity",self.evaluate_case,"M024")
    def test_M025(self):
        self.reject("operator envelope anchor",self.evaluate_case,"M025")
    def test_M026(self):
        self.reject("axis policy anchor",self.evaluate_case,"M026")
    def test_M027(self):
        self.reject("axis subject mismatch",self.evaluate_case,"M027")
    def test_M028(self):
        self.reject("software execution evidence must bind registration, record and attestation",self.evaluate_case,"M028")
    def test_M029(self):
        self.reject("fresh run mismatch",self.evaluate_case,"M029")
    def test_M030(self):
        self.reject("review result subject",self.evaluate_case,"M030")
    def test_positive_evaluate(self):
        self.assertEqual(self.evaluate_case()["status"],"INTEGRATED_RESEARCH_REPRODUCTION_MATCH")
