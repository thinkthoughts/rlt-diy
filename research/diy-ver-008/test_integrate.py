import tempfile
import unittest
from pathlib import Path
from integrate import integrate,offline,review,resolve,lifecycle,main

class Checks(unittest.TestCase):
    def setUp(self):
        t=tempfile.TemporaryDirectory(); self.addCleanup(t.cleanup)
        self.root=Path(t.name)
        self.pkg=self.root/"pkg"; self.pkg.mkdir()
        files={}
        for n in offline.NAMES:
            if n=="manifest.json": continue
            p=self.pkg/n; p.parent.mkdir(parents=True,exist_ok=True)
            raw=n.encode(); p.write_bytes(raw)
            files[n]={"commit":"a"*40,"source":n,"bytes":len(raw),"sha256":review.digest(raw)}
        (self.pkg/"manifest.json").write_bytes(offline.encode({"schema_version":1,"profile":offline.PROFILE,"acceptance":"PENDING","files":files}))
        self.commit=self.root/"commitment.json"
        a=offline.issue(self.pkg,self.commit)["anchor_sha256"]
        self.subject={"repository":"synthetic","commit":"a"*40,"artifact_anchor_sha256":a}
        self.reviews=self.root/"reviews"; self.reviews.mkdir()
        self.key=self.root/"key.pem"; self.pub=self.root/"pub.pem"
        review.openssl(["genpkey","-algorithm","ED25519","-out",self.key])
        review.openssl(["pkey","-in",self.key,"-pubout","-out",self.pub])
        self.keyhash=review.digest(review.public_der(self.pub))
        self.h={"schema_version":1,"stream_id":"synthetic","events":[]}
        self.add("SET_SUBJECT",self.subject)
        self.rp={"schema_version":1,"subject":self.subject,"obligations":{}}
        self.policies={}
        for s in resolve.SCOPES:
            raw=s.encode(); h=review.digest(raw)
            (self.reviews/(h+".evidence")).write_bytes(raw)
            p={"schema_version":1,"reviewer_id":"reviewer-B","public_key_sha256":self.keyhash,
               "subject":self.subject,"allowed_scopes":[s],"excluded_author_ids":["author-A"]}
            pr=review.canonical(p); self.policies[s]=pr
            self.rp["obligations"][s]={"policy_sha256":review.digest(pr),"evidence_sha256":[h]}
            self.add("AUTHORIZE",{"authorization_id":s,"reviewer_id":"reviewer-B","public_key_sha256":self.keyhash,
                                  "policy_sha256":review.digest(pr),"scopes":[s]})
        self.hp=self.root/"history.json"; self.cp=self.root/"checkpoint.json"; self.ip=self.root/"integrated.json"
    def add(self,k,d):
        ev=self.h["events"]; ev.append({"sequence":len(ev)+1,"previous_sha256":review.digest(lifecycle.canonical(ev[-1])) if ev else lifecycle.ZERO,"kind":k,"data":d})
    def reg(self,s,decision="PASS"):
        r={"schema_version":1,"review_id":s,"reviewer_id":"reviewer-B","subject":self.subject,
           "scope":s,"decision":decision,"evidence_sha256":self.rp["obligations"][s]["evidence_sha256"],"limitations":["Synthetic only."]}
        rp=self.root/"review.tmp"; rp.write_bytes(review.canonical(r))
        ep=self.reviews/(s+".envelope.json"); review.sign(rp,self.key,ep)
        (self.reviews/(s+".public.pem")).write_bytes(self.pub.read_bytes())
        (self.reviews/(s+".policy.json")).write_bytes(self.policies[s])
        self.add("REGISTER_REVIEW",{"review_id":s,"authorization_id":s,"scope":s,"subject":self.subject,
                                    "envelope_sha256":review.digest(ep.read_bytes()),"supersedes":None})
    def anchor(self):
        raw=lifecycle.canonical(self.h); self.hp.write_bytes(raw); st=lifecycle.replay(raw)
        self.cp.write_bytes(lifecycle.canonical({"schema_version":1,"stream_id":"synthetic","event_count":st["event_count"],"head_sha256":st["head_sha256"],"history_sha256":review.digest(raw)}))
        rp=review.canonical(self.rp); (self.reviews/"acceptance.json").write_bytes(rp)
        self.ip.write_bytes(review.canonical({"schema_version":1,"subject":self.subject,"stream_id":"synthetic","checkpoint_sha256":review.digest(self.cp.read_bytes()),"resolution_policy_sha256":review.digest(rp)}))
        return review.digest(self.ip.read_bytes())
    def check(self,a=None):
        return integrate(self.pkg,self.commit,self.reviews,self.hp,self.cp,self.ip,a or self.anchor())
    def reject(self,a=None):
        with self.assertRaises((ValueError,OSError)): self.check(a)
    def test_pending(self):
        self.assertEqual(self.check()["status"],"PENDING_OBLIGATIONS")
    def test_partial(self):
        self.reg("statement_fidelity"); self.assertEqual(self.check()["status"],"PENDING_OBLIGATIONS")
    def test_failure(self):
        self.reg("software_execution","FAIL"); self.assertEqual(self.check()["status"],"BLOCKED_REPORTED_FAILURE")
    def test_all_pass(self):
        for s in resolve.SCOPES: self.reg(s)
        r=self.check(); self.assertEqual(r["status"],"READY_FOR_SEPARATE_REVIEW"); self.assertFalse(r["release_authority"])
    def test_revoked(self):
        self.reg("software_execution"); self.add("REVOKE_AUTHORIZATION",{"authorization_id":"software_execution"}); self.reject()
    def test_missing_current(self):
        self.reg("software_execution"); (self.reviews/"software_execution.envelope.json").unlink(); self.reject()
    def test_package_tamper(self):
        (self.pkg/offline.NAMES[0]).write_bytes(b"tampered"); self.reject()
    def test_evidence_tamper(self):
        s="software_execution"; self.reg(s)
        (self.reviews/(self.rp["obligations"][s]["evidence_sha256"][0]+".evidence")).write_bytes(b"tampered"); self.reject()
    def test_envelope_tamper(self):
        self.reg("software_execution"); p=self.reviews/"software_execution.envelope.json"; p.write_bytes(p.read_bytes()+b" "); self.reject()
    def test_wrong_anchor(self):
        self.anchor(); self.reject("0"*64)
    def test_checkpoint_tamper(self):
        a=self.anchor(); self.cp.write_bytes(self.cp.read_bytes()+b" "); self.reject(a)
    def test_policy_tamper(self):
        a=self.anchor(); p=self.reviews/"acceptance.json"; p.write_bytes(p.read_bytes()+b" "); self.reject(a)
    def test_subject_mismatch(self):
        self.add("SET_SUBJECT",dict(self.subject,commit="e"*40)); self.reject()
    def test_gate(self):
        a=self.anchor(); self.assertEqual(main(["integrate.py",str(self.pkg),str(self.commit),str(self.reviews),str(self.hp),str(self.cp),str(self.ip),a]),2)

if __name__=="__main__":
    unittest.main()
