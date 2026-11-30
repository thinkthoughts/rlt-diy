"""Check historical evidence and cumulative scenario records; no release authority."""
import hashlib,json
from pathlib import Path
def need(ok,msg):
    if not ok:raise ValueError(msg)
def sha(raw):return hashlib.sha256(raw).hexdigest()
def parse(raw):
    def pairs(xs):
        d={}
        for k,v in xs:
            need(k not in d,"duplicate JSON key");d[k]=v
        return d
    return json.loads(raw,object_pairs_hook=pairs)
def check(raw,entry,checkout,replay=False):
    if not replay:need(sha(raw)==entry["sha256"],"historical digest mismatch")
    r=parse(raw)
    need(r["checkout"]==checkout,"checkout mismatch")
    need(r["status"]==entry["status"],"status mismatch")
    need(r["acceptance"]=="PENDING" and r["release_authority"] is False,"authority mismatch")
    n=entry["controls"]
    need(type(r["controls"]) is int and type(r["passed"]) is int and r["controls"]==r["passed"]==n,"control counts")
    rows=r["cases"]
    need(len(rows)==n and len({x["case"] for x in rows})==n,"case inventory")
    for x in rows:
        need(x["passed"] is True and x["actual_exit"]==x["expected_exit"] and x["actual_status"]==x["expected_status"],"case mismatch")
    if replay:need(r["evaluator"]==entry["evaluator"],"evaluator mismatch")
    return r
def check_logs(root,r):
    for row in r["cases"]:
        label=row["case"]
        need("/" not in label and "\\" not in label and label not in (".",".."),"unsafe case")
        for ext in ("stdout","stderr"):
            p=root/(label+"."+ext)
            need(p.is_file() and not p.is_symlink(),"missing log")
            need(sha(p.read_bytes())==row[ext+"_sha256"],"log digest mismatch")
def inventory(r):
    return [(x["case"],x["expected_exit"],x["expected_status"]) for x in r["cases"]]
