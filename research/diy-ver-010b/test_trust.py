import tempfile
import unittest
from pathlib import Path
import trust as t
from trust import review,lifecycle

class Checks(unittest.TestCase):
    def setUp(self):
        tmp=tempfile.TemporaryDirectory(); self.addCleanup(tmp.cleanup)
        self.root=Path(tmp.name)
        self.subject={"repository":"synthetic","commit":"a"*40,"artifact_anchor_sha256":"b"*64}
        self.keys=[]
        for i in range(2):
            priv=self.root/("private"+str(i)); pub=self.root/("public"+str(i))
            review.openssl(["genpkey","-algorithm","ED25519","-out",priv])
            review.openssl(["pkey","-in",priv,"-pubout","-out",pub])
            self.keys.append((priv,pub,review.digest(review.public_der(pub))))
        self.p={"schema_version":1,"stream_id":"stream-A","subject":self.subject,
                "author_key_sha256":["c"*64],"reviewers":{},
                "quorum":{s:2 for s in lifecycle.SCOPES}}
        for i,(_,_,h) in enumerate(self.keys):
            self.p["reviewers"]["auth-"+str(i)]={"reviewer_id":"reviewer-"+str(i),
                                                  "key_sha256":h,"scopes":sorted(lifecycle.SCOPES)}
        self.pp=self.root/"policy.json"
        self.counter=0

    def policy(self):
        raw=review.canonical(self.p);self.pp.write_bytes(raw);return review.digest(raw)

    def vote(self,i,scope="software_execution",decision="PASS",stream="stream-A",aid=None,rid=None):
        self.counter+=1
        x={"schema_version":1,"stream_id":stream,"authorization_id":aid or "auth-"+str(i),
           "review":{"schema_version":1,"review_id":rid or "r-"+str(self.counter),
                     "reviewer_id":"reviewer-"+str(i),"subject":self.subject,"scope":scope,
                     "decision":decision,"evidence_sha256":["d"*64],"limitations":["Synthetic only."]}}
        body=self.root/("body"+str(self.counter));env=self.root/("env"+str(self.counter))
        body.write_bytes(review.canonical(x));t.sign(body,self.keys[i][0],env)
        return env,self.keys[i][1]

    def check(self,inputs=()):
        return t.evaluate(self.pp,self.policy(),inputs)

    def history(self,name,events,stream="stream-A"):
        rows=[];prev=lifecycle.ZERO
        for kind,data in events:
            e={"sequence":len(rows)+1,"previous_sha256":prev,"kind":kind,"data":data}
            rows.append(e);prev=review.digest(lifecycle.canonical(e))
        raw=lifecycle.canonical({"schema_version":1,"stream_id":stream,"events":rows})
        hp=self.root/(name+".history");hp.write_bytes(raw)
        cp=self.root/(name+".checkpoint")
        cr=lifecycle.canonical({"schema_version":1,"stream_id":stream,"event_count":len(rows),
                                "head_sha256":prev,"history_sha256":review.digest(raw)})
        cp.write_bytes(cr)
        return hp,cp,review.digest(cr)

    def test_extension(self):
        a=self.history("old",[("SET_SUBJECT",self.subject)])
        b=self.history("new",[("SET_SUBJECT",self.subject),("SET_SUBJECT",dict(self.subject,commit="e"*40))])
        self.assertEqual(t.extension(*a,*b)["new_count"],2)
    def test_equal_checkpoint(self):
        a=self.history("old",[("SET_SUBJECT",self.subject)])
        self.assertEqual(t.extension(*a,*a)["new_count"],1)
    def test_rollback(self):
        a=self.history("old",[("SET_SUBJECT",self.subject)])
        b=self.history("new",[])
        with self.assertRaises(ValueError):t.extension(*a,*b)
    def test_fork(self):
        a=self.history("old",[("SET_SUBJECT",self.subject)])
        b=self.history("new",[("SET_SUBJECT",dict(self.subject,commit="e"*40))])
        with self.assertRaises(ValueError):t.extension(*a,*b)
    def test_stream_switch(self):
        a=self.history("old",[]); b=self.history("new",[],"stream-B")
        with self.assertRaises(ValueError):t.extension(*a,*b)
    def test_pending(self):
        self.assertEqual(self.check([self.vote(0)])["status"],"PENDING_QUORUM")
    def test_quorum(self):
        inputs=[self.vote(i,s) for s in sorted(lifecycle.SCOPES) for i in range(2)]
        r=self.check(inputs);self.assertEqual(r["status"],"KEY_QUORUM_MATCH")
        self.assertFalse(r["human_independence_verified"]);self.assertFalse(r["release_authority"])
    def test_failure_blocks(self):
        self.assertEqual(self.check([self.vote(0,decision="FAIL")])["status"],"BLOCKED_REPORTED_FAILURE")
    def test_duplicate_vote(self):
        with self.assertRaises(ValueError):self.check([self.vote(0),self.vote(0)])
    def test_duplicate_review_id(self):
        with self.assertRaises(ValueError):self.check([self.vote(0,rid="same"),self.vote(1,rid="same")])
    def test_duplicate_key(self):
        self.p["reviewers"]["auth-1"]["key_sha256"]=self.keys[0][2]
        with self.assertRaises(ValueError):self.check()
    def test_author_key(self):
        self.p["author_key_sha256"]=[self.keys[0][2]]
        with self.assertRaises(ValueError):self.check()
    def test_duplicate_reviewer(self):
        self.p["reviewers"]["auth-1"]["reviewer_id"]="reviewer-0"
        with self.assertRaises(ValueError):self.check()
    def test_impossible_quorum(self):
        self.p["quorum"]["software_execution"]=3
        with self.assertRaises(ValueError):self.check()
    def test_wrong_stream(self):
        with self.assertRaises(ValueError):self.check([self.vote(0,stream="stream-B")])
    def test_wrong_authorization(self):
        with self.assertRaises(ValueError):self.check([self.vote(0,aid="auth-1")])
    def test_signature_stream_tamper(self):
        ep,k=self.vote(0,stream="stream-B")
        e=review.parse(ep.read_bytes());e["body"]["stream_id"]="stream-A"
        ep.write_bytes(review.canonical(e))
        with self.assertRaises(ValueError):self.check([(ep,k)])
    def test_wrong_policy_anchor(self):
        self.policy()
        with self.assertRaises(ValueError):t.evaluate(self.pp,"0"*64,[])
    def test_usage(self):
        self.assertEqual(t.main(["trust.py"]),64)

if __name__=="__main__":
    unittest.main()
