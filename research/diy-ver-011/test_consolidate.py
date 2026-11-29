import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch
import consolidate as c
from consolidate import review,lifecycle,trust,profiles

class Checks(unittest.TestCase):
    def setUp(self):
        t=tempfile.TemporaryDirectory();self.addCleanup(t.cleanup)
        self.root=Path(t.name);self.inp=self.root/"inputs";self.inp.mkdir()
        self.subject={"repository":"synthetic","commit":"a"*40,"artifact_anchor_sha256":"b"*64}
        self.key=self.root/"key";self.pub=self.root/"pub"
        review.openssl(["genpkey","-algorithm","ED25519","-out",self.key])
        review.openssl(["pkey","-in",self.key,"-pubout","-out",self.pub])
        kh=review.digest(review.public_der(self.pub))
        self.q={"schema_version":1,"stream_id":"stream-A","subject":self.subject,
                "author_key_sha256":["c"*64],"reviewers":{"auth-A":{"reviewer_id":"reviewer-A",
                "key_sha256":kh,"scopes":sorted(lifecycle.SCOPES)}},"quorum":{s:1 for s in lifecycle.SCOPES}}
        self.app={"schema_version":1,"subject":self.subject,"category":"software",
                  "obligations":{a:{"classification":"REQUIRED" if a in profiles.MINIMUM["software"] else "INAPPLICABLE",
                                     "rationale":"Synthetic test","revisit_condition":None} for a in profiles.AXES}}
        self.evidence={}
        for s in lifecycle.SCOPES:
            raw=s.encode();h=review.digest(raw);self.evidence[s]=[h]
            (self.inp/(h+".evidence")).write_bytes(raw)
        self.events=[]
        self.add("SET_SUBJECT",self.subject)
        self.oldh=self.root/"old.json";self.oldc=self.root/"old-checkpoint.json"
        self.oldanchor=self.history(self.oldh,self.oldc)
        self.add("AUTHORIZE",{"authorization_id":"auth-A","reviewer_id":"reviewer-A",
                   "public_key_sha256":kh,"policy_sha256":review.digest(review.canonical(self.q)),
                   "scopes":sorted(lifecycle.SCOPES)})
        self.policy=self.root/"policy.json"
        self.addCleanup(patch.stopall)
        patch.object(c.reproduce,"source_check",return_value={"status":"PINNED_SOURCE_AND_INTEGRITY_MATCH"}).start()
        patch.object(c.profiles,"preflight",return_value={"status":"ENVIRONMENT_PREFLIGHT_PASS"}).start()

    def add(self,k,d):
        self.events.append({"sequence":len(self.events)+1,"previous_sha256":
            review.digest(lifecycle.canonical(self.events[-1])) if self.events else lifecycle.ZERO,
            "kind":k,"data":d})

    def history(self,h,cp):
        raw=lifecycle.canonical({"schema_version":1,"stream_id":"stream-A","events":self.events})
        h.write_bytes(raw);r=lifecycle.replay(raw)
        b=lifecycle.canonical({"schema_version":1,"stream_id":"stream-A","event_count":r["event_count"],
                "head_sha256":r["head_sha256"],"history_sha256":review.digest(raw)})
        cp.write_bytes(b);return review.digest(b)

    def reg(self,s,decision="PASS",stream="stream-A"):
        body={"schema_version":1,"stream_id":stream,"authorization_id":"auth-A",
              "review":{"schema_version":1,"review_id":s,"reviewer_id":"reviewer-A","subject":self.subject,
                        "scope":s,"decision":decision,"evidence_sha256":self.evidence[s],
                        "limitations":["Synthetic test"]}}
        bp=self.root/"body";bp.write_bytes(review.canonical(body))
        ep=self.inp/(s+".bound.json");trust.sign(bp,self.key,ep)
        (self.inp/(s+".public.pem")).write_bytes(self.pub.read_bytes())
        self.add("REGISTER_REVIEW",{"review_id":s,"authorization_id":"auth-A","scope":s,
                 "subject":self.subject,"envelope_sha256":review.digest(ep.read_bytes()),"supersedes":None})

    def anchor(self):
        new=self.history(self.inp/"history.json",self.inp/"checkpoint.json")
        ap=review.canonical(self.app);qp=review.canonical(self.q)
        (self.inp/"applicability.json").write_bytes(ap);(self.inp/"quorum.json").write_bytes(qp)
        p={"schema_version":1,"subject":self.subject,"stream_id":"stream-A","old_checkpoint_sha256":self.oldanchor,
           "new_checkpoint_sha256":new,"applicability_sha256":review.digest(ap),
           "quorum_policy_sha256":review.digest(qp),"evidence":self.evidence}
        raw=review.canonical(p);self.policy.write_bytes(raw);return review.digest(raw)

    def check(self,a=None):
        return c.consolidate(self.root,self.root,self.root,self.inp,self.policy,a or self.anchor(),
                             self.oldh,self.oldc,self.oldanchor)

    def reject(self):
        with self.assertRaises((ValueError,OSError)):self.check()

    def test_pending(self):
        self.assertEqual(self.check()["status"],"PENDING_UNSATISFIED_AXES")
    def test_all_reports_pass_no_approval(self):
        for s in lifecycle.SCOPES:self.reg(s)
        r=self.check();self.assertEqual(r["quorum"],"KEY_QUORUM_MATCH")
        self.assertEqual(r["axes"]["independent_review"],"PENDING")
        self.assertFalse(r["release_authority"])
    def test_resolved_axis(self):
        self.reg("software_execution")
        self.assertEqual(self.check()["axes"]["software_execution"],"REPORTED_PASS_RESOLVED")
    def test_failure_blocks(self):
        self.reg("software_execution","FAIL")
        self.assertEqual(self.check()["status"],"BLOCKED_REPORTED_FAILURE")
    def test_revocation(self):
        self.reg("software_execution");self.add("REVOKE_AUTHORIZATION",{"authorization_id":"auth-A"})
        self.reject()
    def test_wrong_stream_signature(self):
        self.reg("software_execution",stream="stream-B");self.reject()
    def test_changed_evidence(self):
        s="software_execution";self.reg(s)
        (self.inp/(self.evidence[s][0]+".evidence")).write_bytes(b"changed");self.reject()
    def test_missing_review(self):
        self.reg("software_execution");(self.inp/"software_execution.bound.json").unlink();self.reject()
    def test_policy_anchor(self):
        self.anchor()
        with self.assertRaises(ValueError):self.check("0"*64)
    def test_applicability_omission(self):
        del self.app["obligations"]["independent_review"];self.reject()
    def test_wrong_authorization_policy(self):
        self.events[1]["data"]["policy_sha256"]="f"*64
        self.reg("software_execution");self.reject()
    def test_source_failure_propagates(self):
        c.reproduce.source_check.side_effect=ValueError("source mismatch")
        self.reject()
    def test_environment_failure_propagates(self):
        c.profiles.preflight.side_effect=ValueError("missing tool")
        self.reject()
    def test_usage(self):
        self.assertEqual(c.main(["consolidate.py"]),64)

if __name__=="__main__":
    unittest.main()
