"""Resolve authenticated scoped reviews against an externally anchored fixed policy."""
import hashlib
import json
import re
import stat
import sys
from pathlib import Path

# Trusted sibling implementation from the same pinned checkout, not package code.
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "diy-ver-005"))
import review

LIMIT = 2_000_000
SCOPES = ("artifact_integrity", "statement_fidelity", "software_execution",
          "implementation_correspondence", "physical_validation")

def require(ok, msg):
    if not ok:
        raise review.Rejected(msg)

def read_regular(p):
    require(stat.S_ISREG(p.lstat().st_mode), "nonregular file")
    with p.open("rb") as f:
        raw = f.read(LIMIT + 1)
    require(len(raw) <= LIMIT, "size limit")
    return raw

def safe_file(root, name):
    require(type(name) is str and re.fullmatch(r"[A-Za-z0-9._-]+", name)
            and name not in (".", ".."), "invalid file name")
    require(stat.S_ISDIR(root.lstat().st_mode), "nonregular root")
    p = root / name
    read_regular(p)
    return p

def resolve(root, policy_path, anchor):
    require(review.hex64(anchor), "external policy anchor syntax")
    raw = read_regular(policy_path)
    require(review.digest(raw) == anchor, "external policy anchor mismatch")
    p = review.obj(review.parse(raw), ("schema_version", "subject", "obligations"))
    require(type(p["schema_version"]) is int and p["schema_version"] == 1, "schema version")
    subject = review.obj(p["subject"], ("repository", "commit", "artifact_anchor_sha256"))
    require(type(subject["repository"]) is str and bool(subject["repository"].strip())
            and type(subject["commit"]) is str and re.fullmatch("[0-9a-f]{40}", subject["commit"])
            and review.hex64(subject["artifact_anchor_sha256"]), "subject identity")
    obligations = review.obj(p["obligations"], SCOPES)
    rows = {}
    seen_ids = set()
    for scope in SCOPES:
        item = review.obj(obligations[scope], ("policy_sha256", "evidence_sha256"))
        require(review.hex64(item["policy_sha256"]), "review policy digest")
        refs = item["evidence_sha256"]
        require(type(refs) is list and 1 <= len(refs) <= 100
                and all(review.hex64(x) for x in refs) and len(set(refs)) == len(refs),
                "required evidence inventory")
        names = [scope + suffix for suffix in (".envelope.json", ".public.pem", ".policy.json")]
        paths = [root / n for n in names]
        present = [x.exists() or x.is_symlink() for x in paths]
        if not any(present):
            rows[scope] = "PENDING_REVIEW"
            continue
        require(all(present), "incomplete review files: " + scope)
        env, key, pol = [safe_file(root, n) for n in names]
        # Authenticate with the trusted per-scope policy digest, not with an
        # authorization supplied only by the envelope.
        result = review.verify(env, key, pol, item["policy_sha256"])
        r = review.review(review.canonical(review.parse(read_regular(env))["review"]))
        require(r["subject"] == subject and r["scope"] == scope, "review subject/scope mismatch")
        require(r["review_id"] not in seen_ids, "duplicate review identity")
        seen_ids.add(r["review_id"])
        require(set(r["evidence_sha256"]) == set(refs), "evidence inventory mismatch")
        for h in refs:
            f = safe_file(root, h + ".evidence")
            require(hashlib.sha256(read_regular(f)).hexdigest() == h, "evidence digest mismatch")
        rows[scope] = {"PASS":"REPORTED_PASS_RESOLVED", "FAIL":"REPORTED_FAIL_RESOLVED",
                       "PENDING":"REPORTED_PENDING_RESOLVED"}[result["reported_decision"]]
    if "REPORTED_FAIL_RESOLVED" in rows.values():
        verdict = "BLOCKED_REPORTED_FAILURE"
    elif all(x == "REPORTED_PASS_RESOLVED" for x in rows.values()):
        verdict = "ALL_SCOPED_REPORTS_RESOLVED"
    else:
        verdict = "PENDING_OBLIGATIONS"
    return {"status":verdict, "obligations":rows, "subject":subject,
            "acceptance":"PENDING", "scientific_validity_verified":False,
            "independence_verified":False, "release_authority":False}

def main(argv):
    if len(argv) != 4:
        print("usage: resolve.py REVIEW_DIRECTORY POLICY TRUSTED_POLICY_SHA256", file=sys.stderr)
        return 2
    try:
        print(json.dumps(resolve(Path(argv[1]).absolute(), Path(argv[2]).absolute(), argv[3]),
                         sort_keys=True))
    except (ValueError, OSError, TypeError, KeyError, RecursionError,
            review.subprocess.SubprocessError) as e:
        print("REJECT: " + str(e), file=sys.stderr)
        return 1
    return 2

if __name__ == "__main__":
    sys.exit(main(sys.argv))
