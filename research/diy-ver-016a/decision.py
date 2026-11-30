"""F3 exit contract. Zero is scoped decision resolution, never release."""
BLOCKED="BLOCKED_REPORTED_FAILURE"
PENDING="PENDING_REQUIRED_QUORUMS"
RESOLVED="REQUIRED_KEY_QUORUMS_RESOLVED"
CODES={BLOCKED:3,PENDING:2,RESOLVED:0}
def need(ok,msg):
    if not ok:raise ValueError(msg)
def authority(r):
    need(type(r) is dict and r.get("acceptance")=="PENDING" and r.get("release_authority") is False,"decision authority")
def axis_exit(r):
    authority(r)
    need(type(r.get("status")) is str and r["status"] in CODES,"unknown decision")
    return CODES[r["status"]]
def integration_exit(r):
    authority(r)
    nested=r.get("reviews")
    code=axis_exit(nested)
    need(r.get("status")== (BLOCKED if code==3 else "INTEGRATED_RESEARCH_REPRODUCTION_MATCH"),"decision status mismatch")
    return code
def signing_exit(r,status):
    need(type(r) is dict and r.get("status")==status and r.get("acceptance")=="PENDING" and r.get("release_authority",False) is False,"signing status")
    return 2
