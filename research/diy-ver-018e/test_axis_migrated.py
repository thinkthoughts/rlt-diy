import tempfile
import unittest
from pathlib import Path
import axis017e as a
from axis017e import review,old,profiles

class Checks(unittest.TestCase):
    def setUp(self):
        t=tempfile.TemporaryDirectory();self.addCleanup(t.cleanup)
        self.root=Path(t.name);self.inp=self.root/"inputs";self.inp.mkdir()
        self.subject={"repository":"synthetic","commit":"a"*40,"artifact_anchor_sha256":"b"*64}
        self.roles={"schema_version":1,"stream_id":"stream-A","subject":self.subject,
                    "author_keys":["c"*64],"reviewers":{},"quorum":{x:2 for x in a.AXES}}
        self.keys={}
        for i in range(2):
            aid="auth"+str(i);k=self.root/(aid+".key");p=self.root/(aid+".pub")
            review.openssl(["genpkey","-algorithm","ED25519","-out",k])
            review.openssl(["pkey","-in",k,"-pubout","-out",p])
            self.keys[aid]=(k,p)
            self.roles["reviewers"][aid]={"reviewer_id":"reviewer"+str(i),
                "key_sha256":review.digest(review.public_der(p)),"axes":list(a.AXES)}
        self.app={"schema_version":1,"subject":self.subject,"category":"mathematics",
                  "obligations":{x:{"classification":"REQUIRED" if x in profiles.MINIMUM["mathematics"] else "INAPPLICABLE",
                                    "rationale":"Synthetic only","revisit_condition":None} for x in a.AXES}}
        self.evidence={}
        for x in a.AXES:
            b=x.encode();h=review.digest(b);self.evidence[x]=[h];(self.inp/(h+".evidence")).write_bytes(b)
        self.events=[];self.add("SET_SUBJECT",self.subject)
        self.oh,self.oc,self.oa=self.history()
        self.rolehash=review.digest(review.canonical(self.roles))
        for aid,r in self.roles["reviewers"].items():
            self.add("AUTHORIZE",dict(r,authorization_id=aid,policy_sha256=self.rolehash))
        self.counter=0

    def add(self,k,d):
        self.events.append({"sequence":len(self.events)+1,"previous_sha256":review.digest(review.canonical(self.events[-1])) if self.events else old.ZERO,"kind":k,"data":d})
    def history(self):
        raw=review.canonical({"schema_version":2,"stream_id":"stream-A","events":self.events})
        r=a.replay(raw)
        cp=review.canonical({"schema_version":2,"stream_id":"stream-A","event_count":r["event_count"],"head_sha256":r["head_sha256"],"history_sha256":review.digest(raw)})
        return raw,cp,review.digest(cp)
    def reg(self,axis,aid="auth0",decision="PASS",supersedes=None,stream="stream-A"):
        self.counter+=1;rid="r"+str(self.counter)
        b={"schema_version":1,"stream_id":stream,"authorization_id":aid,"review_id":rid,
           "reviewer_id":self.roles["reviewers"][aid]["reviewer_id"],"subject":self.subject,
           "axis":axis,"decision":decision,"evidence_sha256":self.evidence[axis],"limitations":["Synthetic only"]}
        bp=self.root/"body";bp.write_bytes(review.canonical(b))
        stem=axis+"--"+aid;ep=self.inp/(stem+".json")
        if ep.exists():
            self.archive(axis,aid,supersedes or self.events[-1]["data"]["review_id"])
        a.sign(bp,self.keys[aid][0],ep);(self.inp/(stem+".pem")).write_bytes(self.keys[aid][1].read_bytes())
        self.add("REGISTER_REVIEW",{"review_id":rid,"authorization_id":aid,"axis":axis,"subject":self.subject,
                                   "envelope_sha256":review.digest(ep.read_bytes()),"supersedes":supersedes})
        return rid
    def archive(self,axis,aid,rid):
        for suffix in (".json",".pem"):
            (self.inp/(axis+"--"+aid+suffix)).rename(self.inp/("history--"+rid+suffix))
    def remove(self,axis,aid):
        rid=next(e["data"]["review_id"] for e in reversed(self.events) if e["kind"]=="REGISTER_REVIEW" and e["data"]["axis"]==axis and e["data"]["authorization_id"]==aid)
        self.archive(axis,aid,rid)
    def check(self):
        nh,nc,na=self.history();ap=review.canonical(self.app);rp=review.canonical(self.roles)
        (self.inp/"applicability.json").write_bytes(ap);(self.inp/"roles.json").write_bytes(rp)
        p=review.canonical({"schema_version":1,"stream_id":"stream-A","subject":self.subject,
                            "old_checkpoint_sha256":self.oa,"new_checkpoint_sha256":na,
                            "applicability_sha256":review.digest(ap),"role_policy_sha256":review.digest(rp),"evidence":self.evidence})
        latest=dict(schema_version=1,stream_id="stream-A",event_count=review.parse(nc)["event_count"],checkpoint_sha256=na,axis_policy_sha256=review.digest(p))
        return a.evaluate(self.inp,p,review.digest(p),self.oh,self.oc,self.oa,nh,nc,latest=latest)
    def reject(self):
        with self.assertRaises((ValueError,OSError)):self.check()
    def test_pending(self):
        self.assertEqual(self.check()["status"],"PENDING_REQUIRED_QUORUMS")
    def test_two_current(self):
        self.reg("analytical_proof");self.reg("analytical_proof","auth1")
        self.assertEqual(self.check()["axes"]["analytical_proof"]["pass"],2)
    def test_all_ten(self):
        for x in a.AXES:
            for aid in self.keys:self.reg(x,aid)
        r=self.check();self.assertEqual(r["status"],"REQUIRED_KEY_QUORUMS_RESOLVED")
        self.assertEqual(len(r["axes"]),10);self.assertFalse(r["release_authority"])
    def test_supersede_one(self):
        r=self.reg("lean_check");self.reg("lean_check","auth1")
        self.reg("lean_check",supersedes=r,decision="FAIL")
        x=self.check();self.assertEqual(x["axes"]["lean_check"]["pass"],1)
        self.assertEqual(x["status"],"BLOCKED_REPORTED_FAILURE")
    def test_wrong_supersession(self):
        self.reg("lean_check");self.reg("lean_check");self.reject()
    def test_withdraw_one(self):
        r=self.reg("lean_check");self.reg("lean_check","auth1")
        self.add("WITHDRAW_REVIEW",{"review_id":r});self.remove("lean_check","auth0")
        self.assertEqual(self.check()["axes"]["lean_check"]["pass"],1)
    def test_revoke_one(self):
        self.reg("rlt_check");self.reg("rlt_check","auth1")
        self.add("REVOKE_AUTHORIZATION",{"authorization_id":"auth0"});self.remove("rlt_check","auth0")
        self.assertEqual(self.check()["axes"]["rlt_check"]["pass"],1)
    def test_revoked_file(self):
        self.reg("rlt_check");self.add("REVOKE_AUTHORIZATION",{"authorization_id":"auth0"});self.reject()
    def test_revoke_key(self):
        self.reg("external_observation");self.reg("external_observation","auth1")
        self.add("REVOKE_KEY",{"key_sha256":self.roles["reviewers"]["auth0"]["key_sha256"]})
        self.remove("external_observation","auth0")
        self.assertEqual(self.check()["axes"]["external_observation"]["pass"],1)
    def test_wrong_stream(self):
        self.reg("statement_identity",stream="stream-B");self.reject()
    def test_changed_evidence(self):
        self.reg("software_execution");(self.inp/(self.evidence["software_execution"][0]+".evidence")).write_bytes(b"bad");self.reject()
    def test_role_alias(self):
        self.roles["reviewers"]["auth1"]["key_sha256"]=self.roles["reviewers"]["auth0"]["key_sha256"];self.reject()
    def test_author_key(self):
        self.roles["author_keys"]=[self.roles["reviewers"]["auth0"]["key_sha256"]];self.reject()
    def test_missing_required_axis(self):
        del self.roles["quorum"]["analytical_proof"];self.reject()
    def test_source_scope_pending(self):
        self.reg("source_fidelity");self.assertEqual(self.check()["axes"]["source_fidelity"]["pass"],1)
    def test_rollback(self):
        nh,nc,na=self.history()
        with self.assertRaises(ValueError):a.extension(nh,nc,na,self.oh,self.oc,self.oa)
    def test_usage(self):
        self.assertEqual(a.main(["axis_review.py"]),64)

if __name__=="__main__":unittest.main()
