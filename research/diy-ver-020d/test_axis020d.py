"""DIY-VER-020d specification tests (SPEC.md R1-R11) with real signed synthetic streams."""
import importlib.util,json,sys,tempfile,unittest
from pathlib import Path
HERE=Path(__file__).resolve().parent;ROOT=HERE.parents[1]
def load(name,path):
    spec=importlib.util.spec_from_file_location(name,path);m=importlib.util.module_from_spec(spec);spec.loader.exec_module(m);return m
S=load("scenario020d",HERE/"scenario.py")
A20=load("axis020d",HERE/"axis020d.py")
A17=load("axis017e_frozen",ROOT/"research/diy-ver-017e/axis017e.py")
fresh=load("freshness_mod",ROOT/"research/diy-ver-017e/freshness.py")
decision=load("decision_mod",ROOT/"research/diy-ver-017e/decision.py")
def rd(p):return Path(p).read_bytes()
def run(mod,argv):
    root,pol,anchor,oh,oc,oa,nh,nc,ref,refsha,stream=argv
    latest=fresh.load(rd(ref),refsha,stream)
    return mod.evaluate(root,rd(pol),anchor,rd(oh),rd(oc),oa,rd(nh),rd(nc),latest=latest)
A=S.subj();GIT=S.subj(S.REPO+".git")
FINAL2={"b0":("rev-0","k0"),"b1":("rev-1","k1")}
FINAL3=dict(FINAL2,b2=("rev-2","k2"))

class Base(unittest.TestCase):
    def setUp(self):
        t=tempfile.TemporaryDirectory();self.addCleanup(t.cleanup);self.t=Path(t.name);self.n=0
        k=tempfile.TemporaryDirectory();self.addCleanup(k.cleanup);self.keys=Path(k.name)
    def stream(self,**kw):
        self.n+=1;return S.blocked_stream(self.t/("s"+str(self.n)),keys=self.keys/("k"+str(self.n)),**kw)
    def status(self,r):return r["status"],decision.axis_exit(r)
    def blocked(self,r,n=1):
        self.assertEqual(self.status(r),("BLOCKED_REPORTED_FAILURE",3));self.assertEqual(len(r["retained_dissent"]),n)
    def resolved(self,r):
        self.assertEqual(self.status(r),("REQUIRED_KEY_QUORUMS_RESOLVED",0));self.assertEqual(r["retained_dissent"],[])
        for k in ("release_authority","human_independence_verified","semantic_validity_verified","checkpoint_freshness_verified"):self.assertIs(r[k],False)
        self.assertEqual(r["acceptance"],"PENDING")
    def rejects(self,argv,msg):
        with self.assertRaisesRegex(ValueError,msg):run(A20,argv)
    def resolution(self,s,dissent=None,signer="b2",axis="software_execution",cite=True,decision_="PASS",rid="res"):
        d=dissent or s.fail_env
        return s.review(rid,signer,axis,decision_,extra=(["resolves-dissent-sha256:"+d] if cite else []))
    def entry(self,d,e,disposition="RESOLVED_BY_DISSENTING_CREDENTIAL",rationale="dissenter withdrew objection after fix"):
        return {"dissent_envelope_sha256":d,"resolution_envelope_sha256":e,"disposition":disposition,"rationale":rationale}

class Original(Base):
    def test_control_blocked(self):
        s=self.stream();self.blocked(run(A20,s.finish({"a0":("rev-0","k0"),"a1":("rev-1","k1"),"a2":("rev-2","k2")})))
    def test_N3_original_frozen_017e_resolves(self):
        # Calibration: the frozen evaluator accepts the audit's cosmetic transition (exit 0).
        s=self.stream();S.transition(s,GIT);self.resolved(run(A17,s.finish(FINAL2,prior_history=False)))
    def test_N3_original_020d_retains(self):
        s=self.stream();S.transition(s,GIT);r=run(A20,s.finish(FINAL2))
        self.blocked(r);d=r["retained_dissent_detail"][0]
        self.assertEqual((d["origin"],d["relation"],d["envelope_sha256"]),("PRIOR_SUBJECT","COSMETIC_VARIANT",s.fail_env))
        self.assertEqual([x["relation"] for x in r["subject_transitions"]],["COSMETIC_VARIANT"])
        self.assertEqual(r["axis_vocabulary"]["software_execution"]["reported_evidence_status"],"FAIL")
        self.assertTrue(r["reviewer_credential_assessment"]["reported_dissent_present"])
    def test_attacker_omits_prior_history(self):
        s=self.stream();S.transition(s,GIT);self.rejects(s.finish(FINAL2,prior_history=False),"prior review evidence missing: ")
    def test_attacker_omits_only_the_dissent(self):
        s=self.stream();S.transition(s,GIT);self.rejects(s.finish(FINAL2,drop_history=("fail-a",)),"prior review evidence missing: fail-a")
    def test_retained_dissent_entry_schema_unchanged(self):
        s=self.stream();S.transition(s,GIT);r=run(A20,s.finish(FINAL2))
        self.assertEqual(set(r["retained_dissent"][0]),{"review_id","axis","state","envelope_sha256"})
        self.assertEqual(r["retained_dissent"][0]["state"],"STALE_SUBJECT")

class Transitions(Base):
    def test_successor_commit(self):
        s=self.stream();S.transition(s,S.subj(commit="8c1eff6df4dcdec7007449e6b8704de12b4d9f66"));r=run(A20,s.finish(FINAL2))
        self.blocked(r);self.assertEqual(r["retained_dissent_detail"][0]["relation"],"SUCCESSOR_OR_PREDECESSOR")
    def test_successor_anchor(self):
        s=self.stream();S.transition(s,S.subj(anchor="e"*64));r=run(A20,s.finish(FINAL2))
        self.blocked(r);self.assertEqual(r["retained_dissent_detail"][0]["relation"],"SUCCESSOR_OR_PREDECESSOR")
    def test_uncorrelated_repository_in_stream(self):
        s=self.stream();S.transition(s,S.subj("https://example.org/other/project"));r=run(A20,s.finish(FINAL2))
        self.blocked(r);self.assertEqual(r["retained_dissent_detail"][0]["relation"],"CORRESPONDENCE_NOT_ESTABLISHED")
    def test_repeated_transitions(self):
        s=self.stream();S.transition(s,GIT,prefix="b");S.transition(s,S.subj(S.REPO+"/"),prefix="c")
        S.transition(s,S.subj("HTTPS://GitHub.com/thinkthoughts/rlt-diy.git/"),prefix="d")
        r=run(A20,s.finish({"d0":("rev-0","k0"),"d1":("rev-1","k1")}))
        self.blocked(r);self.assertEqual([x["relation"] for x in r["subject_transitions"]],["COSMETIC_VARIANT"]*3)
        self.assertEqual(r["retained_dissent_detail"][0]["relation"],"COSMETIC_VARIANT")
    def test_dissent_on_intermediate_subject(self):
        s=self.stream();S.transition(s,GIT,prefix="b",signers=(0,1))
        s.auth("b2","rev-2","k2");f2=s.review("fail-b","b2","software_execution","FAIL")
        S.transition(s,S.subj(S.REPO+"/"),prefix="c")
        r=run(A20,s.finish({"c0":("rev-0","k0"),"c1":("rev-1","k1")}))
        self.blocked(r,2);self.assertEqual({x["envelope_sha256"] for x in r["retained_dissent"]},{s.fail_env,f2})
    def test_withdrawn_then_transition(self):
        s=self.stream();s.withdraw("fail-a");S.transition(s,GIT);r=run(A20,s.finish(FINAL2))
        self.blocked(r);self.assertEqual(r["retained_dissent"][0]["state"],"WITHDRAWN")
    def test_revoked_auth_then_transition(self):
        s=self.stream();s.revoke_auth("a2");S.transition(s,GIT);r=run(A20,s.finish(FINAL2))
        self.blocked(r);self.assertEqual(r["retained_dissent"][0]["state"],"AUTHORIZATION_REVOKED")
    def test_legitimate_new_stream(self):
        s=S.Stream(self.t/"fresh",stream_id="other-stream",keys=self.keys/"fresh")
        s.subject(S.subj("https://example.org/other/project"))
        for n in (0,1):s.auth("a"+str(n),"rev-"+str(n),"k"+str(n))
        for a in S.REQUIRED:
            for n in (0,1):s.review("p%d%s"%(n,a),"a"+str(n),a,"PASS")
        r=run(A20,s.finish({"a0":("rev-0","k0"),"a1":("rev-1","k1")}));self.resolved(r);self.assertEqual(r["subject_transitions"],[])

class Resolution(Base):
    def resolvable(self):
        s=self.stream();S.transition(s,GIT);s.auth("b2","rev-2","k2");return s
    def test_valid_signed_resolution(self):
        s=self.resolvable();e=self.resolution(s)
        r=run(A20,s.finish(FINAL3,policy_version=2,resolutions=[self.entry(s.fail_env,e)]))
        self.resolved(r);self.assertEqual(r["dissent_resolutions_applied"],[{"dissent_envelope_sha256":s.fail_env,"resolution_envelope_sha256":e,"review_id":"res"}])
        self.assertEqual(r["reviewer_credential_assessment"]["human_independence_verified"],False)
        self.assertEqual(r["axis_policy_schema_version"],2)
    def ineffective(self,s,entries,reason,n=1):
        r=run(A20,s.finish(FINAL3,policy_version=2,resolutions=entries))
        self.blocked(r,n);self.assertEqual([x["reason"] for x in r["dissent_resolutions_ineffective"]],[reason]);return r
    def test_signature_without_policy_v1(self):
        s=self.resolvable();self.resolution(s);self.blocked(run(A20,s.finish(FINAL3)))
    def test_signature_without_policy_entry_v2(self):
        s=self.resolvable();self.resolution(s);r=run(A20,s.finish(FINAL3,policy_version=2,resolutions=[]));self.blocked(r)
    def test_policy_without_citation(self):
        s=self.resolvable();e=self.resolution(s,cite=False);self.ineffective(s,[self.entry(s.fail_env,e)],"resolution does not cite dissent")
    def test_wrong_signer(self):
        s=self.resolvable()
        e=s.review("res0","b0","software_execution","PASS",extra=["resolves-dissent-sha256:"+s.fail_env],supersedes="pb-0-software_execution")
        self.ineffective(s,[self.entry(s.fail_env,e)],"resolution not signed by dissenting credential")
    def test_wrong_axis(self):
        s=self.resolvable();axis=[a for a in S.REQUIRED if a!="software_execution"][0];e=self.resolution(s,axis=axis)
        self.ineffective(s,[self.entry(s.fail_env,e)],"resolution axis differs")
    def test_pending_resolution(self):
        s=self.resolvable();e=self.resolution(s,decision_="PENDING")
        r=self.ineffective(s,[self.entry(s.fail_env,e)],"resolution decision not PASS");self.assertEqual(r["status"],"BLOCKED_REPORTED_FAILURE")
    def test_stale_dissent_reference(self):
        s=self.resolvable();e=self.resolution(s);self.ineffective(s,[self.entry("d"*64,e)],"unknown or stale dissent reference")
    def test_reference_to_current_subject_or_passing_review(self):
        s=self.resolvable();e=self.resolution(s)
        self.ineffective(s,[self.entry(e,e)],"unknown or stale dissent reference")
    def test_stale_resolution_envelope(self):
        s=self.resolvable();e1=self.resolution(s,rid="res1")
        s.review("res2","b2","software_execution","PASS",supersedes="res1")
        self.ineffective(s,[self.entry(s.fail_env,e1)],"resolution review not current")
    def test_withdrawn_resolution(self):
        s=self.resolvable();e=self.resolution(s);s.withdraw("res")
        self.ineffective(s,[self.entry(s.fail_env,e)],"resolution review not current")
    def test_key_rotation_does_not_transfer(self):
        s=self.stream();s.revoke_key("k2");S.transition(s,GIT);s.auth("b2","rev-2","k2-rotated")
        e=self.resolution(s)
        r=run(A20,s.finish(dict(FINAL2,b2=("rev-2","k2-rotated")),policy_version=2,resolutions=[self.entry(s.fail_env,e)]))
        self.blocked(r);self.assertEqual(r["retained_dissent"][0]["state"],"KEY_REVOKED")
        self.assertEqual(r["dissent_resolutions_ineffective"][0]["reason"],"resolution not signed by dissenting credential")
    def test_multiple_dissent_partial_and_full(self):
        def build():
            s=self.stream();s.auth("a3","rev-3","k3");axis=[a for a in S.REQUIRED if a!="software_execution"][0]
            f2=s.review("fail-a3","a3",axis,"FAIL");S.transition(s,GIT);s.auth("b2","rev-2","k2");s.auth("b3","rev-3","k3")
            return s,axis,f2
        s,axis,f2=build();e1=self.resolution(s)
        r=run(A20,s.finish(dict(FINAL3,b3=("rev-3","k3")),policy_version=2,resolutions=[self.entry(s.fail_env,e1)]))
        self.blocked(r,1);self.assertEqual(r["retained_dissent"][0]["envelope_sha256"],f2)
        s,axis,f2=build();e1=self.resolution(s);e2=self.resolution(s,dissent=f2,signer="b3",axis=axis,rid="res3")
        r=run(A20,s.finish(dict(FINAL3,b3=("rev-3","k3")),policy_version=2,resolutions=[self.entry(s.fail_env,e1),self.entry(f2,e2)]))
        self.resolved(r);self.assertEqual(len(r["dissent_resolutions_applied"]),2)
    def test_one_resolution_cannot_cover_two_dissents(self):
        s=self.stream();s.auth("a3","rev-3","k3");f2=s.review("fail-a3","a3","software_execution","FAIL")
        S.transition(s,GIT);s.auth("b2","rev-2","k2");e=self.resolution(s)
        r=run(A20,s.finish(FINAL3,policy_version=2,resolutions=[self.entry(s.fail_env,e),self.entry(f2,e)]))
        self.blocked(r,1);self.assertEqual(r["dissent_resolutions_ineffective"][0]["reason"],"resolution not signed by dissenting credential")

def repolicy(a,mutate):
    """Rewrite the axis policy and re-anchor both its argument digest and the trusted reference,
    so the evaluator reaches the policy checks instead of failing the reference binding."""
    p=Path(a[1]);x=json.loads(p.read_text());mutate(x);raw=S.W(p,x);a[2]=S.sha(raw)
    r=Path(a[8]);ref=json.loads(r.read_text());ref["axis_policy_sha256"]=S.sha(raw);a[9]=S.sha(S.W(r,ref))
    return a

class Malformed(Base):
    def resolvable(self):
        s=self.stream();S.transition(s,GIT);s.auth("b2","rev-2","k2");return s,self.resolution(s)
    def test_duplicate_entry(self):
        s,e=self.resolvable();x=self.entry(s.fail_env,e)
        self.rejects(s.finish(FINAL3,policy_version=2,resolutions=[x,x]),"duplicate dissent resolution")
    def test_disposition_vocabulary(self):
        s,e=self.resolvable()
        self.rejects(s.finish(FINAL3,policy_version=2,resolutions=[self.entry(s.fail_env,e,disposition="SUBJECT_CHANGED")]),"dissent resolution disposition")
    def test_rationale_required(self):
        s,e=self.resolvable()
        self.rejects(s.finish(FINAL3,policy_version=2,resolutions=[self.entry(s.fail_env,e,rationale="  ")]),"dissent resolution rationale")
    def test_digest_syntax(self):
        s,e=self.resolvable()
        self.rejects(s.finish(FINAL3,policy_version=2,resolutions=[self.entry("XYZ",e)]),"dissent resolution syntax")
    def test_extra_key(self):
        s,e=self.resolvable();x=dict(self.entry(s.fail_env,e),signer="policy-owner")
        with self.assertRaises(ValueError):run(A20,s.finish(FINAL3,policy_version=2,resolutions=[x]))
    def test_v1_with_resolutions_field_rejected(self):
        # A valid resolution entry inside a schema-1 policy must be rejected by the schema-1 key set (R9),
        # not applied and not rejected for an unrelated reason.
        s,e=self.resolvable();a=s.finish(FINAL3,policy_version=2,resolutions=[self.entry(s.fail_env,e)])
        self.rejects(repolicy(a,lambda x:x.__setitem__("schema_version",1)),"schema mismatch")
    def test_v2_without_resolutions_field_rejected(self):
        s,e=self.resolvable();a=s.finish(FINAL3,policy_version=2,resolutions=[])
        self.rejects(repolicy(a,lambda x:x.pop("dissent_resolutions")),"schema mismatch")
    def test_repolicy_control_still_resolves(self):
        # Control for the helper: re-anchoring alone leaves a valid schema-2 resolution effective.
        s,e=self.resolvable();a=s.finish(FINAL3,policy_version=2,resolutions=[self.entry(s.fail_env,e)])
        self.resolved(run(A20,repolicy(a,lambda x:None)))
    def test_unknown_policy_version(self):
        s,e=self.resolvable();a=s.finish(FINAL3)
        self.rejects(repolicy(a,lambda x:x.__setitem__("schema_version",3)),"policy version or old anchor")
    def test_too_many_entries(self):
        s,e=self.resolvable()
        self.rejects(s.finish(FINAL3,policy_version=2,resolutions=[self.entry("%064x"%i,e) for i in range(101)]),"dissent resolution syntax")

class F4(Base):
    def test_linked_same_subject_pass_clears(self):
        s=self.stream();s.review("fix","a2","software_execution","PASS",extra=["supersedes-sha256:"+s.fail_env],supersedes="fail-a")
        self.resolved(run(A20,s.finish({"a0":("rev-0","k0"),"a1":("rev-1","k1"),"a2":("rev-2","k2")})))
    def test_unlinked_same_subject_pass_blocked(self):
        s=self.stream();s.review("fix","a2","software_execution","PASS",supersedes="fail-a")
        self.blocked(run(A20,s.finish({"a0":("rev-0","k0"),"a1":("rev-1","k1"),"a2":("rev-2","k2")})))
    def test_withdraw_revoke_keep_dissent(self):
        for op in ("withdraw","revoke_auth","revoke_key"):
            with self.subTest(op=op):
                s=self.stream()
                {"withdraw":lambda:s.withdraw("fail-a"),"revoke_auth":lambda:s.revoke_auth("a2"),"revoke_key":lambda:s.revoke_key("k2")}[op]()
                final={"a0":("rev-0","k0"),"a1":("rev-1","k1")}
                self.blocked(run(A20,s.finish(final)))
    def test_missing_same_subject_history(self):
        s=self.stream();s.withdraw("fail-a")
        self.rejects(s.finish({"a0":("rev-0","k0"),"a1":("rev-1","k1")},drop_history=("fail-a",)),"prior review evidence missing: fail-a")
    def test_linked_clear_then_transition_stays_cleared(self):
        s=self.stream();s.review("fix","a2","software_execution","PASS",extra=["supersedes-sha256:"+s.fail_env],supersedes="fail-a")
        S.transition(s,GIT);self.resolved(run(A20,s.finish(FINAL2)))

class Relation(unittest.TestCase):
    def test_repository_key(self):
        k=A20.repository_key
        self.assertEqual(k("https://github.com/thinkthoughts/rlt-diy.git"),"https://github.com/thinkthoughts/rlt-diy")
        self.assertEqual(k("HTTPS://GitHub.com/thinkthoughts/rlt-diy/"),"https://github.com/thinkthoughts/rlt-diy")
        self.assertEqual(k("https://github.com/thinkthoughts/rlt-diy.git/"),"https://github.com/thinkthoughts/rlt-diy")
        self.assertNotEqual(k("https://github.com/thinkthoughts/RLT-diy"),k("https://github.com/thinkthoughts/rlt-diy"))
        self.assertEqual(k("https://github.com/x/y.git.git"),"https://github.com/x/y.git")
    def test_relation(self):
        r=A20.relation
        self.assertEqual(r(A,A),"CURRENT_SUBJECT");self.assertEqual(r(GIT,A),"COSMETIC_VARIANT")
        self.assertEqual(r(S.subj(commit="0"*40),A),"SUCCESSOR_OR_PREDECESSOR")
        self.assertEqual(r(S.subj("https://example.org/p"),A),"CORRESPONDENCE_NOT_ESTABLISHED")

class Bytes(unittest.TestCase):
    def test_historical_evaluators_unchanged(self):
        import hashlib,subprocess
        for p in ("research/diy-ver-017e/axis017e.py","research/diy-ver-017e/integrate017e.py"):
            old=subprocess.run(["/usr/bin/git","-C",str(ROOT),"show","41caeb93c627b9fda8eb1660f1fe528e193961ec:"+p],check=True,capture_output=True).stdout
            self.assertEqual((ROOT/p).read_bytes(),old,p)
    def test_integrate020d_minimal_delta(self):
        a=(ROOT/"research/diy-ver-017e/integrate017e.py").read_text().splitlines();b=(HERE/"integrate020d.py").read_text().splitlines()
        import difflib
        changed=[l for l in difflib.unified_diff(a,b,lineterm="",n=0) if l[:1] in "+-" and not l.startswith(("+++","---"))]
        self.assertEqual(len([l for l in changed if l.startswith("+")]),3);self.assertIn("+import axis020d as axis_review",changed)

if __name__=="__main__":unittest.main()
