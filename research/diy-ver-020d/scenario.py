"""DIY-VER-020d synthetic axis-review streams with subject transitions (harness code, not evaluated).

Builds real Ed25519-signed review envelopes, chained histories, checkpoints, role and applicability
policies, axis policies (schema 1, or schema 2 with dissent_resolutions) and a trusted reference for
the standalone axis evaluator interface. All keys are generated in a private temporary directory.

    s=Stream(work)                              # work: new directory
    s.subject(A); s.auth("a0","rev-0","k0"); s.review("r1","a0","software_execution","FAIL")
    s.subject(B); ...
    argv=s.finish(final_reviewers={"b0":("rev-0","k0"),...}, prior_history=True)
"""
import hashlib,importlib.util,json,shutil,subprocess,sys,tempfile
from pathlib import Path
ROOT=Path(__file__).resolve().parents[2]
def _load(name,rel):
    spec=importlib.util.spec_from_file_location(name,ROOT/rel);m=importlib.util.module_from_spec(spec)
    sys.modules.setdefault(name,m);spec.loader.exec_module(m);return m
for _d in ("diy-ver-005","diy-ver-007","diy-ver-010c","diy-ver-017e"):
    if str(ROOT/"research"/_d) not in sys.path:sys.path.append(str(ROOT/"research"/_d))
review=_load("review","research/diy-ver-005/review.py")
profiles=_load("profile_check","research/diy-ver-010c/profile_check.py")
AXES=profiles.AXES
REQUIRED=sorted(profiles.MINIMUM["software"])
REPO="https://github.com/thinkthoughts/rlt-diy"
def sha(b):return hashlib.sha256(b).hexdigest()
def subj(repository=REPO,commit="5099cf7cabb073fb6fb60a2e086f78087aa366f7",anchor="c5dfd2a937b520ae1d0e692568eb3e8539ecbc2434612c72f8d2b319d2b9d74b"):
    return {"repository":repository,"commit":commit,"artifact_anchor_sha256":anchor}
DOMAIN=b"DIY-VER-011a/axis-review/v1\x00"
def W(p,o):raw=review.canonical(o)+b"\n";Path(p).write_bytes(raw);return raw

class Stream:
    def __init__(self,work,stream_id="n3-stream",keys=None):
        self.work=Path(work);self.work.mkdir(parents=True)
        self.rv=self.work/"reviews";self.rv.mkdir()
        self.kd=Path(keys or tempfile.mkdtemp(prefix="n3keys-"));self.own_keys=keys is None
        self.kd.mkdir(parents=True,exist_ok=True)
        self.stream=stream_id;self.events=[];self.keys={};self.env={};self.signer={}
        self.cur=None;self.subjects=[];self.auth_info={}
        self.evidence={a:[sha(review.canonical({"axis":a,"n3":True}))] for a in AXES}
        for a in AXES:(self.rv/(self.evidence[a][0]+".evidence")).write_bytes(review.canonical({"axis":a,"n3":True}))
        self.author=self.key("author")[2]
        self.pending_auth=[]
    def cleanup(self):
        if self.own_keys:shutil.rmtree(self.kd,ignore_errors=True)
    def key(self,name):
        if name not in self.keys:
            k=self.kd/(name+".key");p=self.kd/(name+".pem")
            review.openssl(["genpkey","-algorithm","ED25519","-out",k]);review.openssl(["pkey","-in",k,"-pubout","-out",p])
            self.keys[name]=(k,p,review.digest(review.public_der(p)))
        return self.keys[name]
    def add(self,kind,data):
        prev=review.digest(review.canonical(self.events[-1])) if self.events else "0"*64
        self.events.append({"sequence":len(self.events)+1,"previous_sha256":prev,"kind":kind,"data":data})
    def subject(self,s):self.cur=s;self.subjects.append(s);self.add("SET_SUBJECT",s)
    def auth(self,aid,reviewer_id,key,axes=None,policy=None):
        k=self.key(key)
        d={"authorization_id":aid,"reviewer_id":reviewer_id,"key_sha256":k[2],"axes":list(axes or AXES),"policy_sha256":policy or "1"*64}
        self.auth_info[aid]=(reviewer_id,key);self.add("AUTHORIZE",d);self.pending_auth.append(len(self.events)-1)
    def sign(self,rid,aid,axis,decision,extra=(),subject=None,key=None):
        reviewer_id,kname=self.auth_info[aid];k=self.key(key or kname)
        b={"schema_version":1,"stream_id":self.stream,"authorization_id":aid,"review_id":rid,"reviewer_id":reviewer_id,
           "subject":subject or self.cur,"axis":axis,"decision":decision,"evidence_sha256":self.evidence[axis],
           "limitations":["Synthetic N3 control key."]+list(extra)}
        m=self.kd/(rid+".msg");s=self.kd/(rid+".sig");m.write_bytes(DOMAIN+review.canonical(b))
        review.openssl(["pkeyutl","-sign","-rawin","-inkey",k[0],"-in",m,"-out",s])
        raw=review.canonical({"body":b,"signature_hex":s.read_bytes().hex()})+b"\n"
        self.env[rid]=raw;self.signer[rid]=k[1].read_bytes();return raw
    def review(self,rid,aid,axis,decision,extra=(),supersedes=None,**kw):
        raw=self.sign(rid,aid,axis,decision,extra,**kw)
        self.add("REGISTER_REVIEW",{"review_id":rid,"authorization_id":aid,"axis":axis,"subject":self.cur,
                 "envelope_sha256":sha(raw),"supersedes":supersedes})
        return sha(raw)
    def withdraw(self,rid):self.add("WITHDRAW_REVIEW",{"review_id":rid})
    def revoke_auth(self,aid):self.add("REVOKE_AUTHORIZATION",{"authorization_id":aid})
    def revoke_key(self,key):self.add("REVOKE_KEY",{"key_sha256":self.key(key)[2]})
    def finish(self,final_reviewers,prior_history=True,current_history=True,policy_version=1,resolutions=(),
               old_at=1,quorum=2,replay=None,drop_history=()):
        """final_reviewers: {aid:(reviewer_id,key)} for the final subject's role policy."""
        roles={"schema_version":1,"stream_id":self.stream,"subject":self.cur,"author_keys":[self.author],
               "reviewers":{aid:{"reviewer_id":r,"key_sha256":self.key(k)[2],"axes":list(AXES)} for aid,(r,k) in final_reviewers.items()},
               "quorum":{a:quorum for a in AXES}}
        rraw=W(self.rv/"roles.json",roles);rh=sha(rraw)
        # Authorizations for the final subject carry the role-policy digest.
        last=max(i for i,e in enumerate(self.events) if e["kind"]=="SET_SUBJECT")
        for i in self.pending_auth:
            if i>last and self.events[i]["data"]["authorization_id"] in final_reviewers:self.events[i]["data"]["policy_sha256"]=rh
        prev="0"*64
        for i,e in enumerate(self.events,1):e["sequence"]=i;e["previous_sha256"]=prev;prev=review.digest(review.canonical(e))
        app={"schema_version":1,"subject":self.cur,"category":"software","obligations":{a:(
            {"classification":"REQUIRED","rationale":"N3 control","revisit_condition":None} if a in REQUIRED else
            {"classification":"DEFERRED","rationale":"N3 control","revisit_condition":"control"}) for a in AXES}}
        araw=W(self.rv/"applicability.json",app)
        def hist(prefix,evs):
            raw=review.canonical({"schema_version":2,"stream_id":self.stream,"events":evs})+b"\n";(self.work/(prefix+"-history.json")).write_bytes(raw)
            head=review.digest(review.canonical(evs[-1]))
            cp=W(self.work/(prefix+"-checkpoint.json"),{"schema_version":2,"stream_id":self.stream,"event_count":len(evs),"head_sha256":head,"history_sha256":sha(raw)})
            return raw,cp,sha(cp)
        oh,oc,oa=hist("old",self.events[:old_at]);nh,nc,na=hist("new",self.events)
        state=(replay or _replay)(nh)
        for rid,rec in state["records"].items():
            if rid in drop_history:continue
            if rec["state"]=="CURRENT":
                if not current_history:continue
                stem=rec["axis"]+"--"+rec["authorization_id"]
            else:
                if rec["subject"]!=self.cur and not prior_history:continue
                stem="history--"+rid
            (self.rv/(stem+".json")).write_bytes(self.env[rid]);(self.rv/(stem+".pem")).write_bytes(self.signer[rid])
        pol={"schema_version":policy_version,"stream_id":self.stream,"subject":self.cur,"old_checkpoint_sha256":oa,
             "new_checkpoint_sha256":na,"applicability_sha256":sha(araw),"role_policy_sha256":rh,"evidence":self.evidence}
        if policy_version==2:pol["dissent_resolutions"]=list(resolutions)
        praw=W(self.work/"axis-policy.json",pol)
        ref=W(self.work/"trusted-reference.json",{"schema_version":1,"stream_id":self.stream,"event_count":len(self.events),
              "checkpoint_sha256":sha(nc),"axis_policy_sha256":sha(praw)})
        self.state=state
        return [str(self.rv),str(self.work/"axis-policy.json"),sha(praw),str(self.work/"old-history.json"),str(self.work/"old-checkpoint.json"),oa,
                str(self.work/"new-history.json"),str(self.work/"new-checkpoint.json"),str(self.work/"trusted-reference.json"),sha(ref),self.stream]

def _replay(raw):
    """Independent record-state replay used only to place files (current vs retired)."""
    h=json.loads(raw);records={};active={};subject=None;auth={}
    for e in h["events"]:
        k,d=e["kind"],e["data"]
        if k=="SET_SUBJECT":
            for slot in list(active):records[active.pop(slot)]["state"]="STALE_SUBJECT"
            subject=d;auth={}
        elif k=="AUTHORIZE":auth[d["authorization_id"]]=d
        elif k=="REGISTER_REVIEW":
            slot=(d["axis"],d["authorization_id"])
            if slot in active:records[active.pop(slot)]["state"]="SUPERSEDED"
            records[d["review_id"]]=dict(d,state="CURRENT");active[slot]=d["review_id"]
        elif k=="WITHDRAW_REVIEW":
            r=records[d["review_id"]];active.pop((r["axis"],r["authorization_id"]),None);r["state"]="WITHDRAWN"
        elif k=="REVOKE_AUTHORIZATION":
            auth.pop(d["authorization_id"],None)
            for slot in list(active):
                if slot[1]==d["authorization_id"]:records[active.pop(slot)]["state"]="AUTHORIZATION_REVOKED"
        elif k=="REVOKE_KEY":
            for aid in [a for a,x in auth.items() if x["key_sha256"]==d["key_sha256"]]:
                auth.pop(aid)
                for slot in list(active):
                    if slot[1]==aid:records[active.pop(slot)]["state"]="KEY_REVOKED"
    return {"records":records}

def blocked_stream(work,**kw):
    """Three reviewers on subject A: rev-0, rev-1 PASS every required axis; rev-2 FAILs software_execution."""
    s=Stream(work,**kw);s.subject(subj())
    for n in range(3):s.auth("a"+str(n),"rev-"+str(n),"k"+str(n))
    for a in REQUIRED:
        for n in (0,1):s.review("pa-%d-%s"%(n,a),"a"+str(n),a,"PASS")
    s.fail_env=s.review("fail-a","a2","software_execution","FAIL")
    return s

def transition(s,new,prefix="b",signers=(0,1)):
    """Unsigned SET_SUBJECT, then re-authorize rev-0/rev-1 under new IDs and PASS every required axis."""
    s.subject(new)
    for n in signers:s.auth(prefix+str(n),"rev-"+str(n),"k"+str(n))
    for a in REQUIRED:
        for n in signers:s.review("p%s-%d-%s"%(prefix,n,a),prefix+str(n),a,"PASS")
    return {prefix+str(n):("rev-"+str(n),"k"+str(n)) for n in signers}

def integrated_reverse(B,out,prior_history,resolve=None,variant_suffix=".git"):
    """Integrated N3, reverse direction: rev-2 FAILs on a cosmetic variant of the registered subject,
    then an unsigned SET_SUBJECT moves the stream to the registered subject, where rev-0/rev-1 PASS.
    B is the 017e audit builder module (already configured with package and claim inputs)."""
    req=sorted(B.profiles.MINIMUM["software"])
    holder={}
    def hook_events(c):
        variant=dict(c.subject,repository=c.subject["repository"]+variant_suffix)
        k=c.rk[2]
        b={"schema_version":1,"stream_id":"adv-"+c.claim,"authorization_id":"pre-2","review_id":"pre-fail",
           "reviewer_id":"adv-reviewer-2","subject":variant,"axis":"software_execution","decision":"FAIL",
           "evidence_sha256":c.evidence["software_execution"],"limitations":["Synthetic N3 control key."]}
        B.W(c.kd/"pre-body.json",b);ep=c.kd/"pre-env.json";B.AR.sign(c.kd/"pre-body.json",k[0],ep)
        raw=ep.read_bytes();holder["fail"]=(raw,k[1].read_bytes())
        pre=[("SET_SUBJECT",variant),
             ("AUTHORIZE",{"authorization_id":"pre-2","reviewer_id":"adv-reviewer-2","key_sha256":k[2],"axes":list(B.AR.AXES),"policy_sha256":"1"*64}),
             ("REGISTER_REVIEW",{"review_id":"pre-fail","authorization_id":"pre-2","axis":"software_execution","subject":variant,
                                 "envelope_sha256":sha(raw),"supersedes":None})]
        rest=[(e["kind"],e["data"]) for e in c.events]
        c.events.clear()
        for kind,data in pre+rest:c.add(kind,data)
    def hook_inputs(c):
        if prior_history:
            raw,pem=holder["fail"]
            (c.rv/"history--pre-fail.json").write_bytes(raw);(c.rv/"history--pre-fail.pem").write_bytes(pem)
    c=B.build(out,n_reviewers=3,reviews=[(n,a,"PASS") for a in req for n in (0,1)],hook_events=hook_events,hook_inputs=hook_inputs)
    ap=c.root/"axis-policy.json";cp=B.review.parse(c.new[1]);rp=c.out/"trusted-reference.json"
    ref=B.W(rp,dict(schema_version=1,stream_id=cp["stream_id"],event_count=cp["event_count"],checkpoint_sha256=sha(c.new[1]),axis_policy_sha256=sha(ap.read_bytes())))
    full=c.argv();full.extend([str(rp),sha(ref),cp["stream_id"]])
    c.fail_env=sha(holder["fail"][0])
    return c,full
