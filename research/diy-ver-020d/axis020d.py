"""DIY-VER-020d successor of axis017e: retained dissent across subject transitions (SPEC.md R1-R11).

Unchanged from axis017e except: replay() records subject transitions and their relation; evaluate()
requires and verifies the history of every retired review of every subject (R8), accepts axis policy
schema 1 or 2 (R9), and retained_dissent() keeps prior-subject FAIL reviews unless an explicit,
policy-authorized resolution signed by the dissenting credential applies (R1, R5-R7).
"""
import sys
if __name__=="__main__" and not (sys.flags.isolated and sys.flags.no_site and sys.flags.dont_write_bytecode):
    print("REJECT: use -I -S -B",file=sys.stderr);sys.exit(1)
import json
import tempfile
from pathlib import Path
HERE=Path(__file__).resolve().parents[1]
for n in ("005","007","010c"):
    sys.path.insert(0,str(HERE/("diy-ver-"+n)))
import review
import lifecycle as old
import profile_check as profiles
sys.path.insert(0,str(HERE/"diy-ver-017e"))
sys.path.insert(0,str(Path(__file__).resolve().parent))
import decision
import independence017e
import vocabulary017d as vocabulary
import hashlib,os,re

AXES=profiles.AXES
DOMAIN=b"DIY-VER-011a/axis-review/v1\x00"
DISSENT_POLICY_VERSION=1
DISPOSITIONS=("RESOLVED_BY_DISSENTING_CREDENTIAL",)
RELATIONS=("CURRENT_SUBJECT","COSMETIC_VARIANT","SUCCESSOR_OR_PREDECESSOR","CORRESPONDENCE_NOT_ESTABLISHED")

def subject_digest(s):return review.digest(review.canonical(s))

def repository_key(r):
    """SPEC N(r): classification only, never identity."""
    m=re.match(r"^([A-Za-z][A-Za-z0-9+.-]*://)([^/]*)(.*)$",r)
    head,rest=((m.group(1)+m.group(2)).lower(),m.group(3)) if m else ("",r)
    rest=rest.rstrip("/")
    if rest.endswith(".git"):rest=rest[:-4]
    return head+rest.rstrip("/")

def relation(x,current):
    if review.canonical(x)==review.canonical(current):return "CURRENT_SUBJECT"
    if repository_key(x["repository"])!=repository_key(current["repository"]):return "CORRESPONDENCE_NOT_ESTABLISHED"
    if x["commit"]==current["commit"] and x["artifact_anchor_sha256"]==current["artifact_anchor_sha256"]:return "COSMETIC_VARIANT"
    return "SUCCESSOR_OR_PREDECESSOR"

def require(ok,msg):
    if not ok:
        raise ValueError(msg)

def axes(xs):
    require(type(xs) is list and xs and all(type(x) is str and x in AXES for x in xs)
            and len(set(xs))==len(xs),"axis inventory")

def replay(raw):
    h=review.obj(review.parse(raw),("schema_version","stream_id","events"))
    require(type(h["schema_version"]) is int and h["schema_version"]==2 and old.ident(h["stream_id"]),"history version")
    require(type(h["events"]) is list and len(h["events"])<=10000,"event limit")
    prev=old.ZERO; subject=None; active={}; auth={}; seen_auth=set(); revoked_keys=set()
    seen_subjects=set(); records={}; envelopes=set(); transitions=[]
    def retire(slot,state):
        records[active.pop(slot)]["state"]=state
    for i,e in enumerate(h["events"],1):
        review.obj(e,("sequence","previous_sha256","kind","data"))
        require(type(e["sequence"]) is int and e["sequence"]==i and e["previous_sha256"]==prev,"chain mismatch")
        k,d=e["kind"],e["data"]
        if k=="SET_SUBJECT":
            s=old.subject(d); sh=review.digest(review.canonical(s))
            require(sh not in seen_subjects,"subject replay")
            seen_subjects.add(sh)
            for slot in list(active):retire(slot,"STALE_SUBJECT")
            # Authorizations are subject-specific in v2. Reauthorize on change.
            # R1: the transition retires votes only; it never resolves dissent.
            if subject is not None:
                transitions.append({"sequence":i,"from_subject_sha256":subject_digest(subject),
                                    "to_subject_sha256":sh,"relation":relation(subject,s)})
            auth.clear();subject=s
        elif k=="AUTHORIZE":
            review.obj(d,("authorization_id","reviewer_id","key_sha256","axes","policy_sha256"))
            aid=d["authorization_id"]; rid=d["reviewer_id"]; key=d["key_sha256"]
            require(subject is not None and old.ident(aid) and aid not in seen_auth and old.ident(rid),"authorization identity")
            require(review.hex64(key) and key not in revoked_keys and review.hex64(d["policy_sha256"]),"key or policy")
            require(all(a["reviewer_id"]!=rid and a["key_sha256"]!=key for a in auth.values()),"duplicate active identity/key")
            axes(d["axes"]);auth[aid]=d;seen_auth.add(aid)
        elif k=="REGISTER_REVIEW":
            review.obj(d,("review_id","authorization_id","axis","subject","envelope_sha256","supersedes"))
            rid,aid,axis=d["review_id"],d["authorization_id"],d["axis"]
            require(old.ident(rid) and rid not in records and old.ident(aid) and aid in auth,"review or authorization identity")
            require(subject is not None and old.subject(d["subject"])==subject,"subject mismatch")
            require(type(axis) is str and axis in auth[aid]["axes"],"axis authorization")
            eh=d["envelope_sha256"]
            require(review.hex64(eh) and eh not in envelopes,"envelope replay")
            slot=(axis,aid)
            require(d["supersedes"]==active.get(slot),"supersession mismatch")
            if slot in active:retire(slot,"SUPERSEDED")
            records[rid]=dict(d,state="CURRENT",authorization=dict(auth[aid]));active[slot]=rid;envelopes.add(eh)
        elif k=="WITHDRAW_REVIEW":
            review.obj(d,("review_id",));rid=d["review_id"]
            require(old.ident(rid) and rid in records and records[rid]["state"]=="CURRENT","not current")
            r=records[rid];retire((r["axis"],r["authorization_id"]),"WITHDRAWN")
        elif k=="REVOKE_AUTHORIZATION":
            review.obj(d,("authorization_id",));aid=d["authorization_id"]
            require(old.ident(aid) and aid in auth,"inactive authorization")
            del auth[aid]
            for slot in list(active):
                if slot[1]==aid:retire(slot,"AUTHORIZATION_REVOKED")
        elif k=="REVOKE_KEY":
            review.obj(d,("key_sha256",));key=d["key_sha256"]
            require(review.hex64(key) and key not in revoked_keys,"invalid or repeated revocation")
            revoked_keys.add(key)
            for aid in list(auth):
                if auth[aid]["key_sha256"]==key:
                    del auth[aid]
                    for slot in list(active):
                        if slot[1]==aid:retire(slot,"KEY_REVOKED")
        else:raise ValueError("unknown event")
        prev=review.digest(review.canonical(e))
    return {"stream_id":h["stream_id"],"subject":subject,"event_count":len(h["events"]),
            "head_sha256":prev,"active":active,"authorizations":auth,"records":records,
            "transitions":transitions,"revoked_keys":revoked_keys}

def checkpoint(history,raw,anchor):
    require(review.hex64(anchor) and review.digest(raw)==anchor,"checkpoint anchor")
    cp=review.obj(review.parse(raw),("schema_version","stream_id","event_count","head_sha256","history_sha256"))
    r=replay(history)
    require(type(cp["schema_version"]) is int and cp["schema_version"]==2 and
            type(cp["event_count"]) is int and cp["event_count"]==r["event_count"] and
            cp["stream_id"]==r["stream_id"] and cp["head_sha256"]==r["head_sha256"] and
            cp["history_sha256"]==review.digest(history),"checkpoint mismatch")
    return r

def extension(oh,oc,oa,nh,nc,na):
    a=checkpoint(oh,oc,oa);b=checkpoint(nh,nc,na)
    require(a["stream_id"]==b["stream_id"],"stream mismatch")
    x=review.parse(oh)["events"];y=review.parse(nh)["events"]
    require(len(y)>=len(x) and review.canonical(y[:len(x)])==review.canonical(x),"rollback or fork")
    return b

def body(raw):
    b=review.obj(review.parse(raw),("schema_version","stream_id","authorization_id","review_id",
        "reviewer_id","subject","axis","decision","evidence_sha256","limitations"))
    require(type(b["schema_version"]) is int and b["schema_version"]==1,"body version")
    require(all(old.ident(b[k]) for k in ("stream_id","authorization_id","review_id","reviewer_id")),"identifiers")
    old.subject(b["subject"])
    require(type(b["axis"]) is str and b["axis"] in AXES and type(b["decision"]) is str and
            b["decision"] in vocabulary.REVIEW,"axis or decision")
    refs=b["evidence_sha256"]
    require(type(refs) is list and 1<=len(refs)<=100 and all(review.hex64(x) for x in refs)
            and len(set(refs))==len(refs),"evidence inventory")
    lim=b["limitations"]
    require(type(lim) is list and lim and len(lim)<=30 and all(type(x) is str and
            1<=len(x.strip())<=2000 for x in lim),"limitations")
    return b

def sign(path,key,out):
    b=body(review.read(path))
    with tempfile.TemporaryDirectory() as t:
        m=Path(t)/"msg";s=Path(t)/"sig"
        m.write_bytes(DOMAIN+review.canonical(b))
        review.openssl(["pkeyutl","-sign","-rawin","-inkey",key,"-in",m,"-out",s])
        sig=s.read_bytes();require(len(sig)==64,"signature length")
        with Path(out).open("xb") as f:f.write(review.canonical({"body":b,"signature_hex":sig.hex()})+b"\n")

def verify_signature(raw,key,expected_key):
    e=review.obj(review.parse(raw),("body","signature_hex"))
    b=body(review.canonical(e["body"]));s=e["signature_hex"]
    require(type(s) is str and len(s)==128 and all(c in "0123456789abcdef" for c in s),"signature syntax")
    with tempfile.TemporaryDirectory() as t:
        p=Path(t)/"key";m=Path(t)/"msg";sig=Path(t)/"sig"
        p.write_bytes(key);m.write_bytes(DOMAIN+review.canonical(b));sig.write_bytes(bytes.fromhex(s))
        require(review.digest(review.public_der(p))==expected_key,"key mismatch")
        review.openssl(["pkeyutl","-verify","-rawin","-pubin","-inkey",p,"-in",m,"-sigfile",sig])
    return b

def f4_cleared(records, verified):
    """R5 (unchanged F4): only a directly linked, same-authorization signed PASS clears a FAIL.
    A PENDING successor never clears it. Retired votes never count toward quorum.
    """
    cleared=set()
    for rid,b in verified.items():
        rec=records[rid]; prior=rec["supersedes"]
        if b["decision"]=="PASS" and prior in verified:
            prev=records[prior]
            if (verified[prior]["decision"]=="FAIL" and prev["state"]=="SUPERSEDED"
                and prev["authorization"]==rec["authorization"]
                and prev["subject"]==rec["subject"] and prev["axis"]==rec["axis"]
                and "supersedes-sha256:"+prev["envelope_sha256"] in b["limitations"]):
                cleared.add(prior)
    return cleared

def resolutions_syntax(x):
    """R6(a)/R7: malformed dissent_resolutions reject the evaluation."""
    require(type(x) is list and len(x)<=100,"dissent resolution syntax")
    seen=set()
    for e in x:
        review.obj(e,("dissent_envelope_sha256","resolution_envelope_sha256","disposition","rationale"))
        require(review.hex64(e["dissent_envelope_sha256"]) and review.hex64(e["resolution_envelope_sha256"]),"dissent resolution syntax")
        require(type(e["disposition"]) is str and e["disposition"] in DISPOSITIONS,"dissent resolution disposition")
        require(type(e["rationale"]) is str and 1<=len(e["rationale"].strip())<=2000,"dissent resolution rationale")
        require(e["dissent_envelope_sha256"] not in seen,"duplicate dissent resolution")
        seen.add(e["dissent_envelope_sha256"])
    return x

def retained_dissent(records, verified, current_subject, resolutions=(), revoked_keys=frozenset()):
    """R1, R5-R7. Returns (retained_dissent, detail, applied, ineffective).

    Every verified FAIL of any subject is retained unless F4-cleared (R5) or resolved by an
    effective R6 entry. A subject transition alone never resolves anything (R1).
    """
    cleared=f4_cleared(records,verified)
    fails={rid for rid,b in verified.items() if b["decision"]=="FAIL" and rid not in cleared}
    prior={records[rid]["envelope_sha256"]:rid for rid in fails if records[rid]["subject"]!=current_subject}
    current={rec["envelope_sha256"]:rid for rid,rec in records.items() if rec["state"]=="CURRENT" and rid in verified}
    applied=[];ineffective=[];resolved=set()
    for e in resolutions:
        d=e["dissent_envelope_sha256"];r=e["resolution_envelope_sha256"]
        def reason():
            if d not in prior:return "unknown or stale dissent reference"
            f=records[prior[d]]
            if r not in current:return "resolution review not current"
            rec=records[current[r]];b=verified[current[r]]
            if rec["subject"]!=current_subject:return "resolution review not on current subject"
            if rec["axis"]!=f["axis"]:return "resolution axis differs"
            if b["decision"]!="PASS":return "resolution decision not PASS"
            fa,ra=f["authorization"],rec["authorization"]
            if fa["reviewer_id"]!=ra["reviewer_id"] or fa["key_sha256"]!=ra["key_sha256"]:return "resolution not signed by dissenting credential"
            if fa["key_sha256"] in revoked_keys:return "dissenting key revoked"
            if "resolves-dissent-sha256:"+d not in b["limitations"]:return "resolution does not cite dissent"
            return None
        why=reason()
        if why is None:
            resolved.add(prior[d]);applied.append({"dissent_envelope_sha256":d,"resolution_envelope_sha256":r,"review_id":current[r]})
        else:ineffective.append({"dissent_envelope_sha256":d,"resolution_envelope_sha256":r,"reason":why})
    retained=sorted(fails-resolved)
    dissent=[{"review_id":rid,"axis":records[rid]["axis"],"state":records[rid]["state"],
              "envelope_sha256":records[rid]["envelope_sha256"]} for rid in retained]
    detail=[{"review_id":rid,"axis":records[rid]["axis"],"envelope_sha256":records[rid]["envelope_sha256"],
             "subject_sha256":subject_digest(records[rid]["subject"]),"relation":relation(records[rid]["subject"],current_subject),
             "origin":"CURRENT_SUBJECT" if records[rid]["subject"]==current_subject else "PRIOR_SUBJECT"} for rid in retained]
    return dissent,detail,applied,ineffective

def evaluate(root,policy_raw,anchor,oh,oc,oa,nh,nc,operator=None,claim_id=None,latest=None):
    require(review.hex64(anchor) and review.digest(policy_raw)==anchor,"policy anchor")
    raw_policy=review.parse(policy_raw)
    version=raw_policy.get("schema_version") if type(raw_policy) is dict else None
    require(type(version) is int and version in (1,2),"policy version or old anchor")
    p=review.obj(raw_policy,("schema_version","stream_id","subject","old_checkpoint_sha256",
        "new_checkpoint_sha256","applicability_sha256","role_policy_sha256","evidence")+(("dissent_resolutions",) if version==2 else ()))
    require(p["old_checkpoint_sha256"]==oa,"policy version or old anchor")
    resolutions=resolutions_syntax(p["dissent_resolutions"]) if version==2 else []
    require(old.ident(p["stream_id"]),"stream identity")
    old.subject(p["subject"])
    root=Path(root);require(root.is_dir() and not root.is_symlink(),"input root")
    def read(name):return old.read(root/name)
    state=extension(oh,oc,oa,nh,nc,p["new_checkpoint_sha256"])
    require(state["subject"]==p["subject"] and state["stream_id"]==p["stream_id"],"state identity")
    from freshness import check
    check(latest,state,p["new_checkpoint_sha256"],review.digest(policy_raw))
    app=profiles.applicability(read("applicability.json"),p["applicability_sha256"])
    require(app["subject"]==p["subject"],"applicability identity")
    if claim_id is not None:
        from category import check
        check(claim_id,app)
    roles_raw=read("roles.json")
    require(review.hex64(p["role_policy_sha256"]) and review.digest(roles_raw)==p["role_policy_sha256"],"role anchor")
    roles=review.obj(review.parse(roles_raw),("schema_version","stream_id","subject","author_keys","reviewers","quorum"))
    require(type(roles["schema_version"]) is int and roles["schema_version"]==1 and
            roles["stream_id"]==p["stream_id"] and roles["subject"]==p["subject"],"role policy identity")
    authors=roles["author_keys"]
    require(type(authors) is list and authors and all(review.hex64(k) for k in authors) and
            len(set(authors))==len(authors),"author inventory")
    rs=roles["reviewers"];require(type(rs) is dict and 1<=len(rs)<=100,"reviewer inventory")
    keys=set();ids=set()
    for aid,a in rs.items():
        require(old.ident(aid),"authorization ID")
        review.obj(a,("reviewer_id","key_sha256","axes"));key=a["key_sha256"];rid=a["reviewer_id"]
        require(old.ident(rid) and rid not in ids and review.hex64(key) and key not in keys and key not in authors,"role separation")
        axes(a["axes"]);keys.add(key);ids.add(rid)
    if operator is not None:
        from separation import check
        check(operator,roles,state,p["subject"])
    q=review.obj(roles["quorum"],AXES);evidence=review.obj(p["evidence"],AXES)
    for axis,n in q.items():
        require(type(n) is int and 1<=n<=sum(axis in a["axes"] for a in rs.values()),"quorum")
        refs=evidence[axis]
        require(type(refs) is list and refs and len(refs)<=100 and all(review.hex64(h) for h in refs) and
                len(set(refs))==len(refs),"required evidence")
    from evidence017a import verify_inventory
    inventory=verify_inventory(evidence,read)
    votes={a:[] for a in AXES};verified={}
    # Exact inventory of current signature pairs. Historical files live elsewhere.
    expected=set()
    for (axis,aid),rid in state["active"].items():
        stem=axis+"--"+aid;expected.update((stem+".json",stem+".pem"))
        require(aid in rs,"authorization outside role policy")
        a=state["authorizations"][aid];r=rs[aid]
        require(all(a[k]==r[k] for k in ("reviewer_id","key_sha256","axes")) and
                a["policy_sha256"]==p["role_policy_sha256"],"authorization policy mismatch")
        raw=read(stem+".json");key=read(stem+".pem")
        require(review.digest(raw)==state["records"][rid]["envelope_sha256"],"envelope mismatch")
        b=verify_signature(raw,key,r["key_sha256"])
        require(b["review_id"]==rid and b["authorization_id"]==aid and b["axis"]==axis and
                b["reviewer_id"]==r["reviewer_id"] and b["subject"]==p["subject"] and
                b["stream_id"]==p["stream_id"],"signed identity mismatch")
        require(set(b["evidence_sha256"])==set(evidence[axis]),"evidence inventory mismatch")
        votes[axis].append(b["decision"]);verified[rid]=b
    # R8: every retired review of every subject in the stream must retain its signed envelope and key.
    # Historical authorization is captured at registration, before revocation.
    for rid,rec in state["records"].items():
        if rec["state"]=="CURRENT":continue
        stem="history--"+rid;expected.update((stem+".json",stem+".pem"))
        require(all(os.path.lexists(root/(stem+x)) for x in (".json",".pem")),"prior review evidence missing: "+rid)
        raw=read(stem+".json");key=read(stem+".pem")
        require(review.digest(raw)==rec["envelope_sha256"],"historical envelope mismatch")
        a=rec["authorization"];b=verify_signature(raw,key,a["key_sha256"])
        require(b["review_id"]==rid and b["authorization_id"]==rec["authorization_id"] and
                b["axis"]==rec["axis"] and b["reviewer_id"]==a["reviewer_id"] and
                b["subject"]==rec["subject"] and b["stream_id"]==p["stream_id"],"historical signed identity mismatch")
        for h in b["evidence_sha256"]:require(review.digest(read(h+".evidence"))==h,"historical evidence bytes mismatch")
        verified[rid]=b
    dissent,detail,applied,ineffective=retained_dissent(state["records"],verified,p["subject"],resolutions,frozenset(state["revoked_keys"]))
    actual={x.name for x in root.iterdir() if x.name.endswith(".pem") or
            ("--" in x.name and x.name.endswith(".json"))}
    require(actual==expected,"noncurrent or missing review file")
    rows={}
    for a,v in votes.items():
        rows[a]={"pass":v.count("PASS"),"fail":v.count("FAIL"),"pending":v.count("PENDING"),
                 "quorum":q[a],"required":a in app["required_axes"]}
    blocked=bool(dissent) or any(r["fail"] for r in rows.values())
    ready=all(rows[a]["pass"]>=q[a] for a in app["required_axes"])
    return {"status":"BLOCKED_REPORTED_FAILURE" if blocked else "REQUIRED_KEY_QUORUMS_RESOLVED" if ready
             else "PENDING_REQUIRED_QUORUMS","axes":rows,"reviewer_credential_assessment":independence017e.describe(roles,state["active"],verified,rows,dissent),"vocabulary_version":1,"axis_vocabulary":vocabulary.describe(rows,app,dissent),"policy_evidence_integrity_verified":True,"policy_evidence_inventory":inventory,"retained_dissent":dissent,"operator_credential_separation_verified":operator is not None,"claim_category_binding_verified":claim_id is not None,"category":app["category"],"required_axes":app["required_axes"],"subject":p["subject"],
             "new_checkpoint_sha256":p["new_checkpoint_sha256"],"acceptance":"PENDING",
             "human_independence_verified":False,"semantic_validity_verified":False,
             "checkpoint_freshness_verified":False,"trusted_current_reference_match":True,"trusted_current_reference":latest,"release_authority":False,
             "dissent_policy_version":DISSENT_POLICY_VERSION,"axis_policy_schema_version":version,"subject_transitions":state["transitions"],
             "retained_dissent_detail":detail,"dissent_resolutions_applied":applied,"dissent_resolutions_ineffective":ineffective}

def main(argv):
    try:
        if len(argv)==5 and argv[1]=="sign":
            sign(*map(Path,argv[2:]));r={"status":"SIGNED_AXIS_REVIEW","acceptance":"PENDING","release_authority":False}
        elif len(argv)==13 and argv[1]=="evaluate":
            root,pol,anchor,oh,oc,oa,nh,nc,latest_path,latest_anchor,latest_stream=argv[2:]
            from freshness import load
            latest=load(old.read(Path(latest_path)),latest_anchor,latest_stream)
            r=evaluate(root,old.read(Path(pol)),anchor,old.read(Path(oh)),old.read(Path(oc)),oa,old.read(Path(nh)),old.read(Path(nc)),latest=latest)
        else:
            print("usage: axis_review.py sign BODY KEY OUTPUT | evaluate INPUTS POLICY ANCHOR OLD_HISTORY OLD_CHECKPOINT OLD_ANCHOR NEW_HISTORY NEW_CHECKPOINT TRUSTED_REFERENCE TRUSTED_REFERENCE_SHA256 TRUSTED_STREAM",file=sys.stderr);return 64
        code=decision.signing_exit(r,"SIGNED_AXIS_REVIEW") if argv[1]=="sign" else decision.axis_exit(r)
        print(json.dumps(r,sort_keys=True));return code
    except (ValueError,OSError,TypeError,KeyError,RecursionError,review.subprocess.SubprocessError) as e:
        print("REJECT: "+str(e),file=sys.stderr);return 1

if __name__=="__main__":sys.exit(main(sys.argv))
