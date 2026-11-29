import tempfile
import unittest
from pathlib import Path
from lifecycle import canonical,digest,replay,verify,main,Rejected,ZERO

class Checks(unittest.TestCase):
    def setUp(self):
        t=tempfile.TemporaryDirectory(); self.addCleanup(t.cleanup)
        self.root=Path(t.name)
        self.hp=self.root/"history.json"; self.cp=self.root/"checkpoint.json"
        self.h={"schema_version":1,"stream_id":"synthetic-001","events":[]}
        self.s={"repository":"synthetic","commit":"a"*40,"artifact_anchor_sha256":"b"*64}
        self.key="c"*64
        self.add("SET_SUBJECT",self.s)
        self.auth("auth-1")
        self.reg("r1")
    def add(self,k,d):
        ev=self.h["events"]
        ev.append({"sequence":len(ev)+1,"previous_sha256":digest(canonical(ev[-1])) if ev else ZERO,
                   "kind":k,"data":d})
    def auth(self,aid,key=None):
        self.add("AUTHORIZE",{"authorization_id":aid,"reviewer_id":"reviewer-B",
                 "public_key_sha256":key or self.key,"policy_sha256":"d"*64,
                 "scopes":["software_execution"]})
    def reg(self,rid,aid="auth-1",old=None,s=None,eh=None):
        self.add("REGISTER_REVIEW",{"review_id":rid,"authorization_id":aid,
                 "scope":"software_execution","subject":s or self.s,
                 "envelope_sha256":eh or digest(rid.encode()),"supersedes":old})
    def checkpoint(self):
        raw=canonical(self.h); r=replay(raw)
        self.hp.write_bytes(raw)
        cp={"schema_version":1,"stream_id":r["stream_id"],"event_count":r["event_count"],
            "head_sha256":r["head_sha256"],"history_sha256":digest(raw)}
        self.cp.write_bytes(canonical(cp)); return digest(self.cp.read_bytes())
    def check(self):
        a=self.checkpoint(); return verify(self.hp,self.cp,a)
    def reject(self):
        with self.assertRaises(Rejected):
            replay(canonical(self.h))
    def test_positive(self):
        r=self.check()
        self.assertEqual(r["current_review_references"],{"software_execution":"r1"})
        self.assertFalse(r["release_authority"])
        self.assertFalse(r["review_signatures_verified"])
    def test_supersession(self):
        self.reg("r2",old="r1"); r=self.check()
        self.assertEqual(r["review_history"]["r1"]["state"],"SUPERSEDED")
        self.assertEqual(r["current_review_references"]["software_execution"],"r2")
    def test_wrong_supersession(self):
        self.reg("r2"); self.reject()
    def test_review_replay(self):
        self.reg("r1",old="r1"); self.reject()
    def test_envelope_replay(self):
        self.reg("r2",old="r1",eh=digest(b"r1")); self.reject()
    def test_withdrawal(self):
        self.add("WITHDRAW_REVIEW",{"review_id":"r1"})
        self.assertEqual(self.check()["current_review_references"],{})
    def test_withdrawn_replay(self):
        self.add("WITHDRAW_REVIEW",{"review_id":"r1"}); self.reg("r1"); self.reject()
    def test_revocation(self):
        self.add("REVOKE_AUTHORIZATION",{"authorization_id":"auth-1"})
        r=self.check()
        self.assertEqual(r["review_history"]["r1"]["state"],"AUTHORIZATION_REVOKED")
    def test_revoked_authorization_reuse(self):
        self.add("REVOKE_AUTHORIZATION",{"authorization_id":"auth-1"})
        self.auth("auth-1"); self.reject()
    def test_revoked_review(self):
        self.add("REVOKE_AUTHORIZATION",{"authorization_id":"auth-1"})
        self.reg("r2"); self.reject()
    def test_key_revocation(self):
        self.auth("auth-2")
        self.add("REVOKE_KEY",{"public_key_sha256":self.key})
        r=self.check(); self.assertEqual(r["active_authorizations"],[])
        self.assertEqual(r["review_history"]["r1"]["state"],"KEY_REVOKED")
    def test_revoked_key_reauthorization(self):
        self.add("REVOKE_KEY",{"public_key_sha256":self.key})
        self.auth("auth-2"); self.reject()
    def test_subject_change(self):
        self.add("SET_SUBJECT",dict(self.s,commit="e"*40))
        r=self.check(); self.assertEqual(r["review_history"]["r1"]["state"],"STALE_SUBJECT")
        self.assertEqual(r["current_review_references"],{})
    def test_stale_subject(self):
        self.add("SET_SUBJECT",dict(self.s,commit="e"*40)); self.reg("r2"); self.reject()
    def test_subject_replay(self):
        self.add("SET_SUBJECT",dict(self.s,commit="e"*40))
        self.add("SET_SUBJECT",self.s); self.reject()
    def test_broken_chain(self):
        self.h["events"][1]["previous_sha256"]=ZERO; self.reject()
    def test_rollback_against_current_anchor(self):
        old=self.checkpoint(); oldh=self.hp.read_bytes(); oldc=self.cp.read_bytes()
        self.reg("r2",old="r1"); current=self.checkpoint()
        self.hp.write_bytes(oldh); self.cp.write_bytes(oldc)
        with self.assertRaises(Rejected): verify(self.hp,self.cp,current)
        # Old trusted anchors still validate old histories: freshness is external.
        self.assertFalse(verify(self.hp,self.cp,old)["checkpoint_freshness_verified"])
    def test_history_tamper(self):
        a=self.checkpoint(); self.hp.write_bytes(self.hp.read_bytes()+b" ")
        with self.assertRaises(Rejected): verify(self.hp,self.cp,a)
    def test_gate(self):
        a=self.checkpoint(); self.assertEqual(main(["lifecycle.py",str(self.hp),str(self.cp),a]),2)

if __name__=="__main__":
    unittest.main()
