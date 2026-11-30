"""Credential correspondence is not human independence."""
def describe(roles,active,verified,rows,dissent):
    reviewers=roles["reviewers"]
    used={aid for (axis,aid),rid in active.items() if rid in verified}
    passing={aid for (axis,aid),rid in active.items() if rid in verified and verified[rid]["decision"]=="PASS"}
    required=[a for a,r in rows.items() if r["required"]]
    return {"scope":"CRYPTOGRAPHIC_CREDENTIALS_ONLY",
            "registered_reviewer_ids":len({r["reviewer_id"] for r in reviewers.values()}),
            "registered_reviewer_keys":len({r["key_sha256"] for r in reviewers.values()}),
            "current_signing_credentials":len(used),
            "current_pass_credentials":len(passing),
            "required_key_quorums_met":all(rows[a]["pass"]>=rows[a]["quorum"] for a in required),
            "reported_dissent_present":bool(dissent) or any(r["fail"] for r in rows.values()),
            "distinct_human_reviewers_verified":False,
            "human_independence_verified":False,
            "independent_judgment_verified":False,
            "independent_acceptance_verified":False}
