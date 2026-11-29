"""Candidate trust-policy primitives; not a release or freshness authority."""
import sys
import json
import tempfile
from pathlib import Path

HERE=Path(__file__).resolve().parents[1]
for n in ("005","007"):
    sys.path.insert(0,str(HERE/("diy-ver-"+n)))
import review
import lifecycle

DOMAIN=b"DIY-VER-010b/bound-review/v1\x00"

def require(ok,msg):
    if not ok:
        raise review.Rejected(msg)

def extension(old_history,old_checkpoint,old_anchor,new_history,new_checkpoint,new_anchor):
    # All checks operate on snapshots. Old anchor must come from persisted trusted state.
    with tempfile.TemporaryDirectory() as tmp:
        root=Path(tmp)
        paths=[]
        for i,src in enumerate((old_history,old_checkpoint,new_history,new_checkpoint)):
            p=root/str(i); p.write_bytes(lifecycle.read(src)); paths.append(p)
        old=lifecycle.verify(paths[0],paths[1],old_anchor)
        new=lifecycle.verify(paths[2],paths[3],new_anchor)
        require(old["stream_id"]==new["stream_id"],"stream changed")
        a=lifecycle.parse(paths[0].read_bytes())["events"]
        b=lifecycle.parse(paths[2].read_bytes())["events"]
        require(len(b)>=len(a),"rollback")
        require(lifecycle.canonical(b[:len(a)])==lifecycle.canonical(a),"history fork")
        return {"status":"MONOTONIC_EXTENSION_MATCH","stream_id":new["stream_id"],
                "old_count":len(a),"new_count":len(b),"new_checkpoint_sha256":new_anchor,
                "freshness_verified":False,"acceptance":"PENDING","release_authority":False}

def policy(raw):
    p=review.obj(review.parse(raw),("schema_version","stream_id","subject","author_key_sha256",
             "reviewers","quorum"))
    require(type(p["schema_version"]) is int and p["schema_version"]==1,"policy version")
    require(lifecycle.ident(p["stream_id"]),"stream ID")
    lifecycle.subject(p["subject"])
    authors=p["author_key_sha256"]
    require(type(authors) is list and authors and all(review.hex64(k) for k in authors)
            and len(set(authors))==len(authors),"author key inventory")
    reviewers=p["reviewers"]
    require(type(reviewers) is dict and 1<=len(reviewers)<=100,"reviewer inventory")
    ids=set(); keys=set()
    for aid,a in reviewers.items():
        require(lifecycle.ident(aid),"authorization ID")
        review.obj(a,("reviewer_id","key_sha256","scopes"))
        rid=a["reviewer_id"]; key=a["key_sha256"]
        require(lifecycle.ident(rid) and rid not in ids,"duplicate reviewer identity")
        require(review.hex64(key) and key not in keys and key not in authors,"reviewer key separation")
        ids.add(rid);keys.add(key)
        scopes=a["scopes"]
        require(type(scopes) is list and scopes and all(type(s) is str and s in lifecycle.SCOPES for s in scopes)
                and len(set(scopes))==len(scopes),"reviewer scopes")
    q=review.obj(p["quorum"],lifecycle.SCOPES)
    for s,n in q.items():
        require(type(n) is int and 1<=n<=sum(s in a["scopes"] for a in reviewers.values()),"impossible quorum")
    return p

def bound(raw):
    x=review.obj(review.parse(raw),("schema_version","stream_id","authorization_id","review"))
    require(type(x["schema_version"]) is int and x["schema_version"]==1,"bound version")
    require(lifecycle.ident(x["stream_id"]) and lifecycle.ident(x["authorization_id"]),"bound identifiers")
    review.review(review.canonical(x["review"]))
    return x

def sign(body,private_key,output):
    x=bound(review.read(body))
    with tempfile.TemporaryDirectory() as t:
        m=Path(t)/"message"; s=Path(t)/"signature"
        m.write_bytes(DOMAIN+review.canonical(x))
        review.openssl(["pkeyutl","-sign","-rawin","-inkey",private_key,"-in",m,"-out",s])
        sig=s.read_bytes()
        require(len(sig)==64,"signature length")
        with Path(output).open("xb") as f:
            f.write(review.canonical({"body":x,"signature_hex":sig.hex()})+b"\n")

def verify_bound(raw,key_raw,p):
    e=review.obj(review.parse(raw),("body","signature_hex"))
    x=bound(review.canonical(e["body"]))
    r=x["review"]; aid=x["authorization_id"]
    require(x["stream_id"]==p["stream_id"] and r["subject"]==p["subject"],"stream or subject mismatch")
    require(aid in p["reviewers"],"unknown authorization")
    a=p["reviewers"][aid]
    require(r["reviewer_id"]==a["reviewer_id"] and r["scope"] in a["scopes"],"role or scope mismatch")
    sig=e["signature_hex"]
    require(type(sig) is str and len(sig)==128 and all(c in "0123456789abcdef" for c in sig),"signature syntax")
    with tempfile.TemporaryDirectory() as t:
        key=Path(t)/"public.pem"; key.write_bytes(key_raw)
        require(review.digest(review.public_der(key))==a["key_sha256"],"key mismatch")
        m=Path(t)/"message"; s=Path(t)/"signature"
        m.write_bytes(DOMAIN+review.canonical(x)); s.write_bytes(bytes.fromhex(sig))
        review.openssl(["pkeyutl","-verify","-rawin","-pubin","-inkey",key,"-in",m,"-sigfile",s])
    return x

def evaluate(policy_path,anchor,inputs):
    raw=review.read(policy_path)
    require(review.hex64(anchor) and review.digest(raw)==anchor,"policy anchor mismatch")
    p=policy(raw)
    require(len(inputs)<=500,"input limit")
    seen=set(); ids=set()
    votes={s:[] for s in sorted(lifecycle.SCOPES)}
    for envelope,key in inputs:
        x=verify_bound(review.read(envelope),review.read(key),p)
        r=x["review"]; slot=(x["authorization_id"],r["scope"])
        require(slot not in seen and r["review_id"] not in ids,"duplicate review or vote")
        seen.add(slot);ids.add(r["review_id"])
        votes[r["scope"]].append(r["decision"])
    rows={}
    for s,v in votes.items():
        rows[s]={"pass":v.count("PASS"),"fail":v.count("FAIL"),"pending":v.count("PENDING"),"required":p["quorum"][s]}
    fail=any(v["fail"] for v in rows.values())
    ready=all(v["pass"]>=v["required"] for v in rows.values())
    return {"status":"BLOCKED_REPORTED_FAILURE" if fail else "KEY_QUORUM_MATCH" if ready else "PENDING_QUORUM",
            "scopes":rows,"stream_id":p["stream_id"],"subject":p["subject"],
            "human_independence_verified":False,"lifecycle_currentness_verified":False,
            "evidence_contents_verified":False,"acceptance":"PENDING","release_authority":False}

def main(argv):
    # Separate usage from valid pending results.
    if len(argv)<2:
        return 64
    try:
        if argv[1]=="extension" and len(argv)==8:
            a,b,c,d,e,f=argv[2:]
            result=extension(Path(a),Path(b),c,Path(d),Path(e),f)
        elif argv[1]=="quorum" and len(argv)>=4 and (len(argv)-4)%2==0:
            result=evaluate(Path(argv[2]),argv[3],[(Path(argv[i]),Path(argv[i+1])) for i in range(4,len(argv),2)])
        elif argv[1]=="sign" and len(argv)==5:
            sign(*map(Path,argv[2:]))
            result={"status":"BOUND_SIGNATURE_CREATED","acceptance":"PENDING","release_authority":False}
        else:
            print("usage: trust.py extension OLD_HISTORY OLD_CHECKPOINT OLD_ANCHOR NEW_HISTORY NEW_CHECKPOINT NEW_ANCHOR | quorum POLICY ANCHOR [ENVELOPE PUBLIC_KEY]... | sign BODY PRIVATE_KEY OUTPUT",file=sys.stderr)
            return 64
        print(json.dumps(result,sort_keys=True))
        return 2
    except (ValueError,OSError,TypeError,KeyError,RecursionError,review.subprocess.SubprocessError) as e:
        print("REJECT: "+str(e),file=sys.stderr)
        return 1

if __name__=="__main__":
    sys.exit(main(sys.argv))
