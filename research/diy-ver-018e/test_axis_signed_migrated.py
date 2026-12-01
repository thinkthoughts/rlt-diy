"""Signed review predicate controls; real signature roundtrip plus isolated backend negatives."""
import unittest
from unittest.mock import patch
from tempfile import TemporaryDirectory
from pathlib import Path
import axis017e as a
from axis017e import review

class Guards(unittest.TestCase):
    def setUp(self):
        t=TemporaryDirectory();self.addCleanup(t.cleanup)
        self.root=Path(t.name)
        self.body=dict(schema_version=1,stream_id="stream-A",authorization_id="auth-A",review_id="review-A",reviewer_id="reviewer-A",subject=dict(repository="synthetic",commit="a"*40,artifact_anchor_sha256="b"*64),axis="lean_check",decision="PASS",evidence_sha256=["c"*64],limitations=["Synthetic only"])
    def reject(self,msg,fn,*args):
        with self.assertRaisesRegex(ValueError,"^"+msg+"$"):fn(*args)
    def body_case(self,**kw):
        return a.body(review.canonical(dict(self.body,**kw)))
    def test_M051(self):
        self.reject("body version",a.body,review.canonical(dict(self.body,schema_version=True)))
    def test_M052(self):
        self.reject("identifiers",a.body,review.canonical(dict(self.body,review_id="")))
    def test_M053(self):
        self.reject("axis or decision",a.body,review.canonical(dict(self.body,decision="APPROVED")))
    def test_M054(self):
        self.reject("evidence inventory",a.body,review.canonical(dict(self.body,evidence_sha256=["c"*64,"c"*64])))
    def test_M055(self):
        self.reject("limitations",a.body,review.canonical(dict(self.body,limitations=[" "])))
    def test_M056(self):
        p=self.root/"body";p.write_bytes(review.canonical(self.body))
        def short_sig(args):
            Path(args[args.index("-out")+1]).write_bytes(b"x")
        with patch.object(review,"openssl",side_effect=short_sig):
            self.reject("signature length",a.sign,p,self.root/"key",self.root/"envelope")
    def test_M057(self):
        raw=review.canonical(dict(body=self.body,signature_hex="00"))
        with patch.object(review,"public_der",return_value=b"key"),patch.object(review,"openssl",return_value=None):
            self.reject("signature syntax",a.verify_signature,raw,b"key",review.digest(b"key"))
    def keypair(self):
        k=self.root/"key";p=self.root/"pub"
        review.openssl(["genpkey","-algorithm","ED25519","-out",k])
        review.openssl(["pkey","-in",k,"-pubout","-out",p])
        return k,p,review.digest(review.public_der(p))
    def signed(self):
        k,p,h=self.keypair()
        bp=self.root/"body";ep=self.root/"envelope"
        bp.write_bytes(review.canonical(self.body))
        a.sign(bp,k,ep)
        return ep.read_bytes(),p.read_bytes(),h
    def test_M058(self):
        raw,key,h=self.signed()
        self.reject("key mismatch",a.verify_signature,raw,key,"0"*64)
    def test_positive_body(self):
        self.assertEqual(self.body_case(),self.body)
    def test_positive_signature(self):
        self.assertEqual(a.verify_signature(*self.signed()),self.body)
