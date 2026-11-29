"""Scoped signed review envelope, prototype. Never grants release approval."""
import hashlib
import json
import re
import subprocess
import sys
import tempfile
from pathlib import Path

DOMAIN = b"DIY-VER-005/review/v1\x00"
LIMIT = 128_000
SCOPES = {"artifact_integrity", "statement_fidelity", "software_execution",
          "implementation_correspondence", "physical_validation"}
DECISIONS = {"PASS", "FAIL", "PENDING"}

class Rejected(ValueError):
    pass

def require(ok, msg):
    if not ok:
        raise Rejected(msg)

def digest(raw):
    return hashlib.sha256(raw).hexdigest()

def hex64(s):
    return type(s) is str and re.fullmatch("[0-9a-f]{64}", s) is not None

def read(p):
    with Path(p).open("rb") as f:
        data = f.read(LIMIT + 1)
    require(len(data) <= LIMIT, "size limit")
    return data

def pairs(items):
    out = {}
    for k, v in items:
        require(k not in out, "duplicate key")
        out[k] = v
    return out

def parse(raw):
    return json.loads(raw.decode("utf-8"), object_pairs_hook=pairs,
                      parse_constant=lambda _: (_ for _ in ()).throw(Rejected("nonfinite number")))

def canonical(o):
    return json.dumps(o, sort_keys=True, separators=(",", ":"), ensure_ascii=True,
                      allow_nan=False).encode("ascii")

def obj(o, keys):
    require(type(o) is dict and set(o) == set(keys), "schema mismatch")
    return o

def identifier(s):
    return type(s) is str and re.fullmatch("[A-Za-z0-9][A-Za-z0-9._-]{0,79}", s) is not None

def review(raw):
    r = obj(parse(raw), ("schema_version", "review_id", "reviewer_id", "subject",
                         "scope", "decision", "evidence_sha256", "limitations"))
    require(type(r["schema_version"]) is int and r["schema_version"] == 1, "schema version")
    require(identifier(r["review_id"]) and identifier(r["reviewer_id"]), "identifier")
    s = obj(r["subject"], ("repository", "commit", "artifact_anchor_sha256"))
    require(type(s["repository"]) is str and 1 <= len(s["repository"]) <= 512, "repository")
    require(type(s["commit"]) is str and re.fullmatch("[0-9a-f]{40}", s["commit"]), "commit")
    require(hex64(s["artifact_anchor_sha256"]), "artifact anchor")
    require(type(r["scope"]) is str and r["scope"] in SCOPES, "scope")
    require(type(r["decision"]) is str and r["decision"] in DECISIONS, "decision")
    e = r["evidence_sha256"]
    require(type(e) is list and 1 <= len(e) <= 100 and all(hex64(x) for x in e)
            and len(set(e)) == len(e), "evidence references")
    l = r["limitations"]
    require(type(l) is list and 1 <= len(l) <= 30 and
            all(type(x) is str and 1 <= len(x.strip()) <= 2000 for x in l), "limitations")
    return r

def openssl(args):
    p = subprocess.run(["openssl", *map(str,args)], stdout=subprocess.PIPE,
                       stderr=subprocess.PIPE, timeout=30)
    require(p.returncode == 0, "OpenSSL rejected operation: " +
            p.stderr.decode(errors="replace")[-500:])
    return p.stdout

def public_der(key):
    # OpenSSL's canonical Ed25519 SPKI is a fixed 12-byte prefix + 32-byte key.
    d = openssl(["pkey","-pubin","-in",key,"-outform","DER"])
    require(len(d) == 44 and d[:12] == bytes.fromhex("302a300506032b6570032100"),
            "Ed25519 public key required")
    return d

def sign(review_path, private_key, output):
    r = review(read(review_path))
    with tempfile.TemporaryDirectory() as t:
        msg = Path(t)/"message"
        sig = Path(t)/"signature"
        msg.write_bytes(DOMAIN + canonical(r))
        openssl(["pkeyutl","-sign","-rawin","-inkey",private_key,
                 "-in",msg,"-out",sig])
        raw = read(sig)
        require(len(raw) == 64, "Ed25519 signature length")
        envelope = {"review":r,"signature_hex":raw.hex()}
        with Path(output).open("xb") as f:
            f.write(canonical(envelope)+b"\n")
    return {"status":"SIGNED_REVIEW_CREATED","release_authority":False}

def policy(raw):
    p = obj(parse(raw), ("schema_version","reviewer_id","public_key_sha256",
                         "subject","allowed_scopes","excluded_author_ids"))
    require(type(p["schema_version"]) is int and p["schema_version"] == 1, "policy version")
    require(identifier(p["reviewer_id"]) and hex64(p["public_key_sha256"]), "policy identity")
    scopes = p["allowed_scopes"]
    require(type(scopes) is list and scopes and all(type(x) is str and x in SCOPES for x in scopes)
            and len(set(scopes)) == len(scopes), "policy scopes")
    authors = p["excluded_author_ids"]
    require(type(authors) is list and authors and all(identifier(x) for x in authors)
            and len(set(authors)) == len(authors), "author exclusion")
    require(p["reviewer_id"] not in authors, "self-review prohibited by policy")
    return p

def verify(envelope_path, public_key, policy_path, trusted_policy_hash):
    require(hex64(trusted_policy_hash), "trusted policy digest syntax")
    raw = read(policy_path)
    require(digest(raw) == trusted_policy_hash, "external policy anchor mismatch")
    p = policy(raw)
    e = obj(parse(read(envelope_path)), ("review","signature_hex"))
    r = review(canonical(e["review"]))
    require(r["reviewer_id"] == p["reviewer_id"], "reviewer mismatch")
    require(r["subject"] == p["subject"], "subject mismatch")
    require(r["scope"] in p["allowed_scopes"], "unauthorized scope")
    s = e["signature_hex"]
    require(type(s) is str and re.fullmatch("[0-9a-f]{128}",s), "signature syntax")
    # Snapshot validated public key bytes before use.
    with tempfile.TemporaryDirectory() as t:
        key = Path(t)/"public.pem"
        key.write_bytes(read(public_key))
        require(digest(public_der(key)) == p["public_key_sha256"], "public key mismatch")
        msg = Path(t)/"message"; sig = Path(t)/"signature"
        msg.write_bytes(DOMAIN + canonical(r)); sig.write_bytes(bytes.fromhex(s))
        openssl(["pkeyutl","-verify","-rawin","-pubin","-inkey",key,
                 "-in",msg,"-sigfile",sig])
    return {"status":"SIGNED_SCOPED_REVIEW_MATCH","review_id":r["review_id"],
            "reviewer_id":r["reviewer_id"],"scope":r["scope"],
            "reported_decision":r["decision"],"signature_verified":True,
            "authorized_by_supplied_policy":True,"independence_verified":False,
            "evidence_contents_verified":False,"acceptance":"PENDING",
            "release_authority":False}

def main(argv):
    try:
        if len(argv)==5 and argv[1]=="sign":
            result=sign(*argv[2:])
        elif len(argv)==6 and argv[1]=="verify":
            result=verify(*argv[2:])
        else:
            print("usage: review.py sign REVIEW PRIVATE_KEY OUTPUT | verify ENVELOPE PUBLIC_KEY POLICY TRUSTED_POLICY_SHA256",file=sys.stderr)
            return 2
        print(json.dumps(result,sort_keys=True))
    except (ValueError,OSError,TypeError,KeyError,RecursionError,subprocess.SubprocessError) as e:
        print("REJECT: "+str(e),file=sys.stderr)
        return 1
    return 2

if __name__=="__main__":
    sys.exit(main(sys.argv))
