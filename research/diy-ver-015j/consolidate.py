"""Check the historical remediation record inventory, not historical execution authenticity."""
import sys
if __name__=="__main__" and not (sys.flags.isolated and sys.flags.no_site and sys.flags.dont_write_bytecode):
    print("REJECT: use -I -S -B",file=sys.stderr);sys.exit(1)
import hashlib,json,os,re,subprocess
from pathlib import Path
HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parent/"diy-ver-015b"))
import isolate as iso
def need(ok,msg):
    if not ok:raise ValueError(msg)
def sha(b):return hashlib.sha256(b).hexdigest()
def parse(raw):
    def pairs(items):
        obj={}
        for k,v in items:
            need(k not in obj,"duplicate key");obj[k]=v
        return obj
    return json.loads(raw,object_pairs_hook=pairs)
def check_record(root,row,stage):
    p=root/row["path"]
    need(p.is_file() and not p.is_symlink() and root in p.resolve().parents,"missing or unsafe record: "+row["id"])
    raw=p.read_bytes()
    need(sha(raw)==row["sha256"],"record digest mismatch: "+row["id"])
    rec=parse(raw)
    need(rec.get("status",rec.get("kind"))==row["verdict"],"record verdict mismatch: "+row["id"])
    need(rec.get("acceptance")=="PENDING" and rec.get("release_authority") is False,"record authority mismatch: "+row["id"])
    # Each historical schema chooses its own checkout identity field.
    keys=("checkout","input_commit","harness_checkout")
    need(any(rec.get(k)==stage["commit"] for k in keys),"record checkout mismatch: "+row["id"])
    return {"id":row["id"],"sha256":sha(raw),"verdict":row["verdict"]}
def validate(reg):
    need(reg["kind"]=="operator_reported_remediation_register" and reg["acceptance"]=="PENDING" and reg["release_authority"] is False,"register authority")
    need(reg["findings"]=={"F1":"PARTIAL_REMEDIATION_REVIEW_PENDING","F11":"PARTIAL_REMEDIATION_REVIEW_PENDING"},"finding status")
    stages={s["id"]:s for s in reg["stages"]}
    need(len(stages)==len(reg["stages"])==11,"stage inventory")
    rows=reg["records"]
    need(len(rows)==len({r["id"] for r in rows})==len({r["path"] for r in rows})==19,"record inventory")
    for s in stages.values():
        need(all(re.fullmatch("[0-9a-f]{40}",s[k]) for k in ("commit","tree")),"stage identity format")
    for r in rows:
        need(r["stage"] in stages and re.fullmatch("[0-9a-f]{64}",r["sha256"]),"record identity format")
        p=Path(r["path"])
        need(not p.is_absolute() and ".." not in p.parts,"unsafe registered path")
    return stages
def run(repo,pin,root,out):
    need(not any(k.startswith(("PYTHON","GIT_","LD_","DYLD_")) for k in os.environ),"unsafe inherited environment")
    need(root.is_dir(),"missing evidence root")
    need(not out.exists() and not out.is_symlink() and repo not in (out.resolve(),*out.resolve().parents),"invalid output")
    before=iso.checkout(repo,pin)
    raw=(HERE/"register.json").read_bytes();reg=parse(raw);stages=validate(reg)
    for s in stages.values():
        need(iso.git(repo,"cat-file","-t",s["commit"]).strip()==b"commit","stage not commit")
        need(iso.git(repo,"rev-parse",s["commit"]+"^{tree}").decode().strip()==s["tree"],"stage tree mismatch: "+s["id"])
    results=[check_record(root,r,stages[r["stage"]]) for r in reg["records"]]
    need(before==iso.checkout(repo,pin),"checkout changed")
    record={"schema_version":1,"status":"REMEDIATION_RECORDS_MATCH","checkout":pin,"register_sha256":sha(raw),"checker_sha256":sha(Path(__file__).read_bytes()),"records":results,"stages":len(stages),"findings":reg["findings"],"acceptance":"PENDING","release_authority":False,"independent_review":False,"execution_replayed":False,"operator_authenticated":False}
    result=(json.dumps(record,sort_keys=True,indent=2)+"\n").encode()
    with out.open("xb") as f:f.write(result)
    return {"status":record["status"],"records":len(results),"stages":len(stages),"record_sha256":sha(result),"acceptance":"PENDING","release_authority":False}
def main():
    if len(sys.argv)!=5:return 64
    try:
        print(json.dumps(run(Path(sys.argv[1]).resolve(),sys.argv[2],Path(sys.argv[3]).resolve(),Path(sys.argv[4]).absolute()),sort_keys=True));return 2
    except (ValueError,OSError,KeyError,TypeError,subprocess.SubprocessError) as e:
        print("REJECT: "+str(e),file=sys.stderr);return 1
if __name__=="__main__":sys.exit(main())
