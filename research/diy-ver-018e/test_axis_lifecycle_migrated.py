"""Lifecycle and checkpoint predicate controls using real canonical histories."""
import unittest
import axis017e as a
from axis017e import review,old

class Guards(unittest.TestCase):
    def setUp(self):
        self.subject=dict(repository="synthetic",commit="a"*40,artifact_anchor_sha256="b"*64)
        self.auth=dict(authorization_id="auth-A",reviewer_id="reviewer-A",key_sha256="c"*64,axes=["lean_check"],policy_sha256="d"*64)
        self.reg=dict(review_id="review-A",authorization_id="auth-A",axis="lean_check",subject=self.subject,envelope_sha256="e"*64,supersedes=None)
        self.events=[]
    def add(self,kind,data):
        self.events.append(dict(sequence=len(self.events)+1,previous_sha256=review.digest(review.canonical(self.events[-1])) if self.events else old.ZERO,kind=kind,data=data))
    def start(self):
        self.add("SET_SUBJECT",self.subject);self.add("AUTHORIZE",self.auth)
    def raw(self,**kw):
        return review.canonical(dict(dict(schema_version=2,stream_id="stream-A",events=self.events),**kw))
    def reject(self,msg,fn,*args):
        with self.assertRaisesRegex(ValueError,"^"+msg+"$"):fn(*args)
    def test_M031(self):
        self.reject("axis inventory",a.axes,["lean_check","lean_check"])
    def test_M032(self):
        self.reject("history version",a.replay,self.raw(schema_version=True))
    def test_M033(self):
        self.reject("event limit",a.replay,self.raw(events={}))
    def test_M034(self):
        self.add("SET_SUBJECT",self.subject);self.events[0]["sequence"]=2
        self.reject("chain mismatch",a.replay,self.raw())
    def test_M035(self):
        self.add("SET_SUBJECT",self.subject);self.add("SET_SUBJECT",self.subject)
        self.reject("subject replay",a.replay,self.raw())
    def test_M036(self):
        self.add("AUTHORIZE",self.auth)
        self.reject("authorization identity",a.replay,self.raw())
    def test_M037(self):
        self.add("SET_SUBJECT",self.subject);self.add("AUTHORIZE",dict(self.auth,key_sha256="bad"))
        self.reject("key or policy",a.replay,self.raw())
    def test_M038(self):
        self.start();self.add("AUTHORIZE",dict(self.auth,authorization_id="auth-B"))
        self.reject("duplicate active identity/key",a.replay,self.raw())
    def test_M039(self):
        self.start();self.add("REGISTER_REVIEW",dict(self.reg,review_id=""))
        self.reject("review or authorization identity",a.replay,self.raw())
    def test_M040(self):
        self.start();self.add("REGISTER_REVIEW",dict(self.reg,subject=dict(self.subject,commit="0"*40)))
        self.reject("subject mismatch",a.replay,self.raw())
    def test_M041(self):
        self.start();self.add("REGISTER_REVIEW",dict(self.reg,axis="rlt_check"))
        self.reject("axis authorization",a.replay,self.raw())
    def test_M042(self):
        self.start();self.add("REGISTER_REVIEW",dict(self.reg,envelope_sha256="bad"))
        self.reject("envelope replay",a.replay,self.raw())
    def test_M044(self):
        self.start();self.add("REGISTER_REVIEW",self.reg)
        # Invalid identity is rejected before a lookup, even when present in records.
        self.add("WITHDRAW_REVIEW",dict(review_id="review-A"))
        self.add("WITHDRAW_REVIEW",dict(review_id="review-A"))
        try:self.reject("not current",a.replay,self.raw())
        except KeyError as e:self.fail("withdraw guard bypass reached retired slot: "+str(e))
    def test_M045(self):
        self.start();self.add("REVOKE_AUTHORIZATION",dict(authorization_id="auth-B"))
        try:self.reject("inactive authorization",a.replay,self.raw())
        except KeyError as e:self.fail("revocation guard bypass reached missing authorization: "+str(e))
    def test_M046(self):
        self.start();self.add("REVOKE_KEY",dict(key_sha256="bad"))
        self.reject("invalid or repeated revocation",a.replay,self.raw())
    def cp(self,raw,**kw):
        state=a.replay(raw)
        cp=dict(schema_version=2,stream_id=state["stream_id"],event_count=state["event_count"],head_sha256=state["head_sha256"],history_sha256=review.digest(raw))
        cp.update(kw);b=review.canonical(cp)
        return raw,b,review.digest(b)
    def test_M047(self):
        h,c,_=self.cp(self.raw())
        self.reject("checkpoint anchor",a.checkpoint,h,c,"0"*64)
    def test_M048(self):
        self.reject("checkpoint mismatch",a.checkpoint,*self.cp(self.raw(),event_count=1))
    def test_M049(self):
        self.reject("stream mismatch",a.extension,*self.cp(self.raw()),*self.cp(self.raw(stream_id="stream-B")))
    def test_positive_extension(self):
        before=self.cp(self.raw());self.start();after=self.cp(self.raw())
        self.assertEqual(a.extension(*before,*after)["event_count"],2)
