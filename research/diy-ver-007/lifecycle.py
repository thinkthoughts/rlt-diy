"""Externally anchored review lifecycle. No release authority."""
import hashlib
import json
import re
import stat
import sys
from pathlib import Path

LIMIT = 2_000_000
ZERO = "0" * 64
SCOPES = {"artifact_integrity", "statement_fidelity", "software_execution",
          "implementation_correspondence", "physical_validation"}

class Rejected(ValueError):
    pass

def require(ok, msg):
    if not ok:
        raise Rejected(msg)

def digest(raw):
    return hashlib.sha256(raw).hexdigest()

def hex64(s):
    return type(s) is str and re.fullmatch("[0-9a-f]{64}", s) is not None

def ident(s):
    return type(s) is str and re.fullmatch("[A-Za-z0-9][A-Za-z0-9._-]{0,79}", s) is not None

def pairs(items):
    out = {}
    for k, v in items:
        require(k not in out, "duplicate JSON key")
        out[k] = v
    return out

def parse(raw):
    return json.loads(raw.decode("utf-8"), object_pairs_hook=pairs,
                      parse_constant=lambda _: (_ for _ in ()).throw(Rejected("nonfinite number")))

def canonical(x):
    return json.dumps(x, sort_keys=True, separators=(",",":"), ensure_ascii=True,
                      allow_nan=False).encode("ascii")

def obj(x, keys):
    require(type(x) is dict and set(x) == set(keys), "schema mismatch")
    return x

def read(p):
    require(stat.S_ISREG(p.lstat().st_mode), "nonregular input")
    with p.open("rb") as f:
        data = f.read(LIMIT + 1)
    require(len(data) <= LIMIT, "size limit")
    return data

def subject(x):
    obj(x, ("repository","commit","artifact_anchor_sha256"))
    require(type(x["repository"]) is str and 1 <= len(x["repository"]) <= 512,
            "repository identity")
    require(type(x["commit"]) is str and re.fullmatch("[0-9a-f]{40}",x["commit"]),
            "commit identity")
    require(hex64(x["artifact_anchor_sha256"]), "artifact anchor")
    return x

def replay(raw):
    h = obj(parse(raw), ("schema_version","stream_id","events"))
    require(type(h["schema_version"]) is int and h["schema_version"] == 1 and
            ident(h["stream_id"]), "history identity")
    events = h["events"]
    require(type(events) is list and len(events) <= 10000, "event inventory")
    previous = ZERO
    current_subject = None
    reviews = {}
    active = {}
    revoked_keys = set()
    seen_authorizations = set()
    authorized = {}
    seen_subjects = set()
    seen_envelopes = set()
    for n, e in enumerate(events, 1):
        obj(e, ("sequence","previous_sha256","kind","data"))
        require(type(e["sequence"]) is int and e["sequence"] == n and
                e["previous_sha256"] == previous, "event sequence or predecessor mismatch")
        kind, d = e["kind"], e["data"]
        if kind == "SET_SUBJECT":
            s = subject(d)
            sid = digest(canonical(s))
            require(sid not in seen_subjects, "subject replay")
            seen_subjects.add(sid)
            for rid in active.values():
                reviews[rid]["state"] = "STALE_SUBJECT"
            active.clear()
            current_subject = s
        elif kind == "AUTHORIZE":
            obj(d, ("authorization_id","reviewer_id","public_key_sha256","policy_sha256","scopes"))
            aid = d["authorization_id"]
            require(ident(aid) and aid not in seen_authorizations and ident(d["reviewer_id"]),
                    "authorization identity")
            require(hex64(d["public_key_sha256"]) and hex64(d["policy_sha256"]) and
                    d["public_key_sha256"] not in revoked_keys, "revoked or invalid key")
            scopes = d["scopes"]
            require(type(scopes) is list and scopes and
                    all(type(s) is str and s in SCOPES for s in scopes) and
                    len(set(scopes)) == len(scopes), "authorization scopes")
            seen_authorizations.add(aid)
            authorized[aid] = d
        elif kind == "REGISTER_REVIEW":
            obj(d, ("review_id","authorization_id","scope","subject","envelope_sha256","supersedes"))
            rid, aid, scope = d["review_id"], d["authorization_id"], d["scope"]
            require(ident(rid) and rid not in reviews, "review replay")
            require(ident(aid) and aid in authorized, "inactive authorization")
            require(current_subject is not None and subject(d["subject"]) == current_subject,
                    "stale subject")
            require(type(scope) is str and scope in authorized[aid]["scopes"], "unauthorized scope")
            eh = d["envelope_sha256"]
            require(hex64(eh) and eh not in seen_envelopes, "envelope replay")
            # One current review per scope; replacement must name current record.
            require(d["supersedes"] == active.get(scope), "incorrect supersession")
            if scope in active:
                reviews[active[scope]]["state"] = "SUPERSEDED"
            seen_envelopes.add(eh)
            reviews[rid] = {"state":"CURRENT_REFERENCE", "authorization_id":aid,
                            "scope":scope, "envelope_sha256":eh}
            active[scope] = rid
        elif kind == "WITHDRAW_REVIEW":
            obj(d, ("review_id",))
            rid = d["review_id"]
            require(ident(rid) and rid in reviews and
                    reviews[rid]["state"] == "CURRENT_REFERENCE", "withdrawal not current")
            reviews[rid]["state"] = "WITHDRAWN"
            del active[reviews[rid]["scope"]]
        elif kind == "REVOKE_AUTHORIZATION":
            obj(d, ("authorization_id",))
            aid = d["authorization_id"]
            require(ident(aid) and aid in authorized, "authorization not active")
            del authorized[aid]
            for scope, rid in list(active.items()):
                if reviews[rid]["authorization_id"] == aid:
                    reviews[rid]["state"] = "AUTHORIZATION_REVOKED"
                    del active[scope]
        elif kind == "REVOKE_KEY":
            obj(d, ("public_key_sha256",))
            key = d["public_key_sha256"]
            require(hex64(key) and key not in revoked_keys and
                    any(a["public_key_sha256"] == key for a in authorized.values()),
                    "key not active")
            revoked_keys.add(key)
            dead = {aid for aid,a in authorized.items() if a["public_key_sha256"] == key}
            for aid in dead:
                del authorized[aid]
            for scope, rid in list(active.items()):
                if reviews[rid]["authorization_id"] in dead:
                    reviews[rid]["state"] = "KEY_REVOKED"
                    del active[scope]
        else:
            raise Rejected("unknown event kind")
        previous = digest(canonical(e))
    return {"stream_id":h["stream_id"], "event_count":len(events), "head_sha256":previous,
            "current_subject":current_subject, "current_review_references":active,
            "review_history":reviews, "active_authorizations":sorted(authorized),
            "revoked_keys":sorted(revoked_keys)}

def verify(history_path, checkpoint_path, trusted_checkpoint_sha256):
    require(hex64(trusted_checkpoint_sha256), "checkpoint anchor syntax")
    raw = read(checkpoint_path)
    require(digest(raw) == trusted_checkpoint_sha256, "checkpoint anchor mismatch")
    cp = obj(parse(raw), ("schema_version","stream_id","event_count","head_sha256","history_sha256"))
    require(type(cp["schema_version"]) is int and cp["schema_version"] == 1 and
            ident(cp["stream_id"]) and type(cp["event_count"]) is int and
            cp["event_count"] >= 0 and hex64(cp["head_sha256"]) and
            hex64(cp["history_sha256"]), "checkpoint schema")
    history = read(history_path)
    require(digest(history) == cp["history_sha256"], "history digest mismatch")
    result = replay(history)
    for field in ("stream_id","event_count","head_sha256"):
        require(cp[field] == result[field], "checkpoint mismatch: " + field)
    return dict(result, status="ANCHORED_LIFECYCLE_MATCH", acceptance="PENDING",
                review_signatures_verified=False, evidence_contents_verified=False,
                checkpoint_freshness_verified=False, release_authority=False)

def main(argv):
    if len(argv) != 4:
        print("usage: lifecycle.py HISTORY CHECKPOINT TRUSTED_CURRENT_CHECKPOINT_SHA256",file=sys.stderr)
        return 2
    try:
        print(json.dumps(verify(Path(argv[1]),Path(argv[2]),argv[3]),sort_keys=True))
    except (ValueError,OSError,TypeError,KeyError,RecursionError) as e:
        print("REJECT: "+str(e),file=sys.stderr)
        return 1
    return 2

if __name__ == "__main__":
    sys.exit(main(sys.argv))
