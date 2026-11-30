"""F5: credential separation, not human identity verification."""
def need(ok,msg):
    if not ok:raise ValueError(msg)
def check(operator,roles,state,subject):
    oid=operator["operator_id"];key=operator["key_sha256"]
    need(key in roles["author_keys"],"operator key absent from author keys")
    def distinct(a):
        need(a["reviewer_id"]!=oid,"operator reviewer identity overlap")
        need(a["key_sha256"]!=key,"operator reviewer key overlap")
    for a in roles["reviewers"].values():distinct(a)
    for a in state["authorizations"].values():distinct(a)
    for rec in state["records"].values():
        if rec["subject"]==subject:distinct(rec["authorization"])
