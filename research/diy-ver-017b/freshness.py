"""Externally anchored current reference; no claim of wall-clock freshness."""
import hashlib,json,re
def need(ok,msg):
    if not ok:raise ValueError(msg)
def hex64(s):return type(s) is str and re.fullmatch("[0-9a-f]{64}",s) is not None
def load(raw,anchor,stream):
    need(hex64(anchor) and hashlib.sha256(raw).hexdigest()==anchor,"trusted reference anchor mismatch")
    def pairs(xs):
        d={}
        for k,v in xs:
            need(k not in d,"duplicate trusted reference key");d[k]=v
        return d
    r=json.loads(raw,object_pairs_hook=pairs)
    need(type(r) is dict and set(r)=={"schema_version","stream_id","event_count","checkpoint_sha256","axis_policy_sha256"},"trusted reference fields")
    need(type(r["schema_version"]) is int and r["schema_version"]==1,"trusted reference version")
    need(type(stream) is str and bool(stream) and r["stream_id"]==stream,"trusted reference stream mismatch")
    need(type(r["event_count"]) is int and 1<=r["event_count"]<=10000,"trusted reference event count")
    need(hex64(r["checkpoint_sha256"]) and hex64(r["axis_policy_sha256"]),"trusted reference digest syntax")
    return dict(r,reference_sha256=anchor)
def check(latest,state,checkpoint,policy):
    need(latest is not None,"trusted current reference required")
    need(latest["stream_id"]==state["stream_id"],"current reference stream mismatch")
    need(latest["event_count"]==state["event_count"],"current reference event count mismatch")
    need(latest["checkpoint_sha256"]==checkpoint,"current reference checkpoint mismatch")
    need(latest["axis_policy_sha256"]==policy,"current reference policy mismatch")
