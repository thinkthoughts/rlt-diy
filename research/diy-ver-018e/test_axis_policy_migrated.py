"""Policy and evidence guard controls; isolate dependencies, retain actual policy parsing."""
import unittest
from unittest.mock import patch
from contextlib import ExitStack
from tempfile import TemporaryDirectory
from pathlib import Path
import axis017e as a
from axis017e import review,profiles

class Guards(unittest.TestCase):
    def setUp(self):
        t=TemporaryDirectory();self.addCleanup(t.cleanup)
        self.root=Path(t.name);self.inp=self.root/"inputs";self.inp.mkdir()
        self.subject=dict(repository="synthetic",commit="a"*40,artifact_anchor_sha256="b"*64)
    def evaluate_case(self,bad=None):
        subject=self.subject
        axis="software_execution";aid="auth-A";rid="review-A"
        role=dict(reviewer_id="reviewer-A",key_sha256="c"*64,axes=list(a.AXES))
        roles=dict(schema_version=1,stream_id="stream-A",subject=subject,author_keys=["d"*64],reviewers={aid:role.copy()},quorum={x:1 for x in a.AXES})
        evidence={x:[review.digest(x.encode())] for x in a.AXES}
        for x,refs in evidence.items():(self.inp/(refs[0]+".evidence")).write_bytes(x.encode())
        if bad=="M066":roles["schema_version"]=2
        if bad=="M067":roles["author_keys"]=[]
        if bad=="M068":
            # More than 100 otherwise valid unique reviewers; preserve quorum.
            for j in range(100):
                roles["reviewers"]["extra-"+str(j)]=dict(reviewer_id="extra-"+str(j),key_sha256=("%064x"%(j+1)),axes=list(a.AXES))
        if bad=="M069":roles["reviewers"][""]=roles["reviewers"].pop(aid)
        if bad=="M071":roles["quorum"][axis]=0
        if bad=="M072":evidence[axis]=[]
        rp=review.canonical(roles);rh=review.digest(rp)
        app=dict(subject=dict(subject,commit="0"*40) if bad=="M064" else subject,category="mathematics",required_axes=list(a.AXES),deferred_axes=[],inapplicable_axes=[])
        ap=b"applicability"
        oa="1"*64;na="2"*64
        policy=dict(schema_version=1,stream_id="stream-A",subject=subject,old_checkpoint_sha256=oa,new_checkpoint_sha256=na,applicability_sha256=review.digest(ap),role_policy_sha256=rh,evidence=evidence)
        if bad=="M060":policy["schema_version"]=2
        if bad=="M061":policy["stream_id"]=""
        if bad=="M065":policy["role_policy_sha256"]="0"*64
        raw=review.canonical(policy);anchor="0"*64 if bad=="M059" else review.digest(raw)
        state=dict(subject=dict(subject,commit="0"*40) if bad=="M063" else subject,stream_id=policy["stream_id"],event_count=3,active={},authorizations={},records={})
        envelope=b"synthetic envelope"
        b=dict(review_id=rid,authorization_id=aid,axis=axis,reviewer_id=role["reviewer_id"],subject=subject,stream_id="stream-A",evidence_sha256=evidence[axis],decision="PASS",limitations=["Synthetic only"])
        if bad in ("M073","M074","M075","M077"):
            state["active"][(axis,aid)]=rid
            state["authorizations"][aid]=dict(role,policy_sha256=rh)
            state["records"][rid]=dict(state="CURRENT",subject=subject,envelope_sha256=review.digest(envelope),supersedes=None,axis=axis,authorization_id=aid)
            (self.inp/(axis+"--"+aid+".json")).write_bytes(envelope)
            (self.inp/(axis+"--"+aid+".pem")).write_bytes(b"key")
        if bad=="M073":
            # Omit active authorization from role policy, but retain another valid role.
            roles["reviewers"]={"auth-B":dict(role,reviewer_id="reviewer-B",key_sha256="e"*64)}
            rp=review.canonical(roles);rh=review.digest(rp);policy["role_policy_sha256"]=rh
            raw=review.canonical(policy);anchor=review.digest(raw)
        if bad=="M074":state["authorizations"][aid]["policy_sha256"]="0"*64
        if bad=="M075":state["records"][rid]["envelope_sha256"]="0"*64
        if bad=="M077":b["evidence_sha256"]=["0"*64]
        if bad=="M079":(self.inp/"extra.pem").write_bytes(b"extra")
        (self.inp/"roles.json").write_bytes(rp);(self.inp/"applicability.json").write_bytes(ap)
        root=self.inp
        if bad=="M062":
            root=self.root/"alias";root.symlink_to(self.inp,target_is_directory=True)
        latest=dict(stream_id=state["stream_id"],event_count=3,checkpoint_sha256=na,axis_policy_sha256=review.digest(raw))
        with ExitStack() as s:
            s.enter_context(patch.object(a,"extension",return_value=state))
            s.enter_context(patch.object(profiles,"applicability",return_value=app))
            s.enter_context(patch.object(a,"verify_signature",return_value=b))
            # Keep reads real except for the symlink root control, where the
            # downstream read is directed to the same actual fixture bytes.
            if bad=="M062":s.enter_context(patch.object(a.old,"read",side_effect=lambda p: (self.inp/Path(p).name).read_bytes()))
            try:return a.evaluate(root,raw,anchor,b"",b"",oa,b"",b"",latest=latest)
            except KeyError as e:
                if bad=="M073" and e.args==(aid,):self.fail("missing-role guard bypass reached role lookup")
                raise
    def reject(self,msg,bad):
        with self.assertRaisesRegex(ValueError,"^"+msg+"$"):self.evaluate_case(bad)
    def test_M059(self):
        self.reject("policy anchor","M059")
    def test_M060(self):
        self.reject("policy version or old anchor","M060")
    def test_M061(self):
        self.reject("stream identity","M061")
    def test_M062(self):
        self.reject("input root","M062")
    def test_M063(self):
        self.reject("state identity","M063")
    def test_M064(self):
        self.reject("applicability identity","M064")
    def test_M065(self):
        self.reject("role anchor","M065")
    def test_M066(self):
        self.reject("role policy identity","M066")
    def test_M067(self):
        self.reject("author inventory","M067")
    def test_M068(self):
        self.reject("reviewer inventory","M068")
    def test_M069(self):
        self.reject("authorization ID","M069")
    def test_M071(self):
        self.reject("quorum","M071")
    def test_M072(self):
        self.reject("required evidence","M072")
    def test_M073(self):
        self.reject("authorization outside role policy","M073")
    def test_M074(self):
        self.reject("authorization policy mismatch","M074")
    def test_M075(self):
        self.reject("envelope mismatch","M075")
    def test_M077(self):
        self.reject("evidence inventory mismatch","M077")
    def test_M079(self):
        self.reject("noncurrent or missing review file","M079")
    def test_positive_policy(self):
        self.assertEqual(self.evaluate_case()["status"],"PENDING_REQUIRED_QUORUMS")
