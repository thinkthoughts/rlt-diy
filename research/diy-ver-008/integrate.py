"""Integrated pending-only verification, fixed VER-003 profile."""
import json
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parents[1]
for n in ("004","005","006","007"):
    sys.path.insert(0,str(HERE/("diy-ver-"+n)))
import offline
import review
import resolve
import lifecycle

def require(ok,msg):
    if not ok:
        raise review.Rejected(msg)

def integrate(package, commitment, reviews, history, checkpoint, policy_path, anchor):
    raw = resolve.read_regular(policy_path)
    require(review.hex64(anchor) and review.digest(raw)==anchor,"integrated policy anchor mismatch")
    p=review.obj(review.parse(raw),("schema_version","subject","checkpoint_sha256","resolution_policy_sha256","stream_id"))
    require(type(p["schema_version"]) is int and p["schema_version"]==1,"policy version")
    subject=lifecycle.subject(p["subject"])
    require(lifecycle.ident(p["stream_id"]),"stream identity")
    require(review.hex64(p["checkpoint_sha256"]) and review.hex64(p["resolution_policy_sha256"]),"policy digest syntax")
    # Snapshot the small control files and review directory into a private
    # temporary directory so the same bytes are used by all layers.
    import tempfile
    with tempfile.TemporaryDirectory() as t:
        root=Path(t)
        for name, src in (("history.json",history),("checkpoint.json",checkpoint)):
            (root/name).write_bytes(resolve.read_regular(src))
        life=lifecycle.verify(root/"history.json",root/"checkpoint.json",p["checkpoint_sha256"])
        require(life["stream_id"]==p["stream_id"] and life["current_subject"]==subject,"lifecycle subject mismatch")
        hist=lifecycle.parse((root/"history.json").read_bytes())
        auth={e["data"]["authorization_id"]:e["data"] for e in hist["events"] if e["kind"]=="AUTHORIZE"}
        active=life["current_review_references"]
        rp=resolve.safe_file(reviews,"acceptance.json")
        polraw=resolve.read_regular(rp)
        require(review.digest(polraw)==p["resolution_policy_sha256"],"resolution policy anchor mismatch")
        pol=review.parse(polraw)
        require(pol["subject"]==subject,"resolution subject mismatch")
        dest=root/"reviews"; dest.mkdir()
        (dest/"acceptance.json").write_bytes(polraw)
        for scope in resolve.SCOPES:
            names=[scope+x for x in (".envelope.json",".public.pem",".policy.json")]
            present=[(reviews/n).exists() or (reviews/n).is_symlink() for n in names]
            if scope not in active:
                require(not any(present),"noncurrent review supplied: "+scope)
                continue
            require(all(present),"current review missing: "+scope)
            for n in names:
                (dest/n).write_bytes(resolve.read_regular(resolve.safe_file(reviews,n)))
            rid=active[scope]
            entry=life["review_history"][rid]
            a=auth[entry["authorization_id"]]
            envraw=(dest/names[0]).read_bytes()
            require(review.digest(envraw)==entry["envelope_sha256"],"current envelope identity mismatch")
            r=review.review(review.canonical(review.parse(envraw)["review"]))
            require(r["review_id"]==rid and r["reviewer_id"]==a["reviewer_id"] and
                    r["subject"]==subject and r["scope"]==scope and scope in a["scopes"],
                    "lifecycle review binding mismatch")
            pr=(dest/names[2]).read_bytes()
            require(review.digest(pr)==a["policy_sha256"],"lifecycle policy mismatch")
            ap=review.policy(pr)
            require(ap["public_key_sha256"]==a["public_key_sha256"],"lifecycle key mismatch")
            for h in r["evidence_sha256"]:
                n=h+".evidence"
                (dest/n).write_bytes(resolve.read_regular(resolve.safe_file(reviews,n)))
        result=resolve.resolve(dest,dest/"acceptance.json",p["resolution_policy_sha256"])
        integrity=offline.verify(package,commitment,subject["artifact_anchor_sha256"])
        status={"BLOCKED_REPORTED_FAILURE":"BLOCKED_REPORTED_FAILURE",
                "PENDING_OBLIGATIONS":"PENDING_OBLIGATIONS",
                "ALL_SCOPED_REPORTS_RESOLVED":"READY_FOR_SEPARATE_REVIEW"}[result["status"]]
        return {"status":status,"subject":subject,"obligations":result["obligations"],
                "package_integrity":integrity["status"],"lifecycle":life["status"],
                "checkpoint_freshness_verified":False,"source_provenance_verified":False,
                "scientific_validity_verified":False,"independence_verified":False,
                "acceptance":"PENDING","release_authority":False}

def main(argv):
    if len(argv)!=8:
        print("usage: integrate.py PACKAGE COMMITMENT REVIEWS HISTORY CHECKPOINT POLICY TRUSTED_POLICY_SHA256",file=sys.stderr)
        return 2
    try:
        print(json.dumps(integrate(*(Path(x).absolute() for x in argv[1:7]),argv[7]),sort_keys=True))
    except (ValueError,OSError,KeyError,TypeError,RecursionError,review.subprocess.SubprocessError) as e:
        print("REJECT: "+str(e),file=sys.stderr)
        return 1
    return 2

if __name__=="__main__":
    sys.exit(main(sys.argv))
