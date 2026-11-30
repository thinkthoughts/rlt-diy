"""Compare the three registered experiments against original local evidence."""
import sys
if __name__=="__main__" and not (sys.flags.isolated and sys.flags.no_site and sys.flags.dont_write_bytecode):
    print("REJECT: use -I -S -B",file=sys.stderr);sys.exit(1)
import hashlib,json,subprocess,os
from pathlib import Path
HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parent/"diy-ver-015b"))
import isolate as iso
BASE="f8b63c67fc369f7aa36b8d9d9dafbcdd916ac14e"
TREE="790279f802ff30a95ccf98d9f49e08d50bea9c51"
SCOPES=("015","015b","015c")
PATHS={"research/diy-ver-015/isolate.py":"015","research/diy-ver-015b/isolate.py":"015b","research/diy-ver-015c/provenance.py":"015c"}
def need(ok,msg):
    if not ok:raise ValueError(msg)
def sha(b):return hashlib.sha256(b).hexdigest()
def parse(raw):
    def pairs(items):
        d={}
        for k,v in items:
            need(k not in d,"duplicate key");d[k]=v
        return d
    return json.loads(raw,object_pairs_hook=pairs)
def same(a,b):return json.dumps(a,sort_keys=True)==json.dumps(b,sort_keys=True)
def blob(repo,pin,path):return iso.git(repo,"show",pin+":"+path)
def classify(run,n):
    r=run.get("summary");rc=run.get("returncode")
    if type(r) is not dict or type(r.get("run")) is not int or r["run"]!=n:return "HARNESS_ERROR"
    if any(type(r.get(k)) is not int or r[k]!=0 for k in ("skipped","expected_failures","unexpected_successes")):return "HARNESS_ERROR"
    if any(type(r.get(k)) is not list or any(type(x) is not str for x in r[k]) for k in ("failures","errors")):return "HARNESS_ERROR"
    if rc==0 and r.get("successful") is True and not r["failures"] and not r["errors"]:return "SURVIVED"
    if rc==1 and r.get("successful") is False and r["failures"] and not r["errors"]:return "DETECTED"
    if rc==1 and r.get("successful") is False and r["errors"]:return "TEST_ERROR"
    return "HARNESS_ERROR"
def check_run(run,n,root,label):
    for stream in ("stdout","stderr"):
        raw=(root/(label+"."+stream)).read_bytes()
        need(sha(raw)==run[stream+"_sha256"],"log digest mismatch: "+label+" "+stream)
        if stream=="stdout":
            prefix=b"MUTATION_RESULT "
            lines=[l[len(prefix):] for l in raw.splitlines() if l.startswith(prefix)]
            need(len(lines)==1 and same(parse(lines[0]),run["summary"]),"log summary mismatch: "+label)
    status=classify(run,n)
    need(status==run["status"],"classification mismatch: "+label)
    return status
def check_stage(repo,stage,root,guards,guard_raw):
    name=stage["name"];pin=stage["commit"]
    need(iso.git(repo,"cat-file","-t",pin).strip()==b"commit","stage not commit")
    need(iso.git(repo,"rev-parse",pin+"^{tree}").decode().strip()==stage["tree"],"stage tree mismatch")
    raw=(root/"mutation.json").read_bytes()
    need(sha(raw)==stage["record_sha256"],"record digest mismatch: "+name)
    rec=parse(raw)
    need(rec["checkout"]==pin and rec["baseline_commit"]==BASE and rec["baseline_tree"]==TREE,"record source pin")
    need(rec["kind"]=="component_guard_mutation_analysis" and rec["acceptance"]=="PENDING" and rec["release_authority"] is False,"record scope")
    need(rec["guard_count"]==len(guards)==56 and rec["inventory_sha256"]==sha(guard_raw),"guard inventory digest")
    need(rec["runner_sha256"]==sha(blob(repo,pin,"research/diy-ver-"+name+"/mutate.py")),"runner digest")
    if name!="015d":
        overlays={s:{k:sha(blob(repo,pin,"research/diy-ver-"+name+"/"+k+s+".txt")) for k in ("test_extra_","replacement_")} for s in SCOPES}
        need(same(overlays,rec["test_overlay_sha256"]),"overlay digest mismatch")
    tests=stage["tests"];baseline=rec["baseline"]
    need([x["suite"] for x in baseline]==list(SCOPES),"baseline suite inventory")
    for run in baseline:
        s=run["suite"];need(check_run(run,tests[s],root,"baseline-"+s)=="SURVIVED","baseline failed")
    rows=rec["mutations"];need(len(rows)==len(guards),"mutation count")
    counts={k:0 for k in ("DETECTED","SURVIVED","INCONCLUSIVE")}
    for g,row in zip(guards,rows):
        need(all(same(row[k],v) for k,v in g.items()),"mutation identity mismatch")
        orig=blob(repo,BASE,g["path"])
        lines=orig.decode().splitlines(keepends=True);i=g["line"]-1
        need(lines[i].rstrip("\r\n")==g["original"],"mutation line mismatch")
        lines[i]=g["mutation"]+lines[i][len(g["original"]):]
        changed="".join(lines).encode()
        need(sha(orig)==row["original_sha256"] and sha(changed)==row["mutated_sha256"],"mutated bytes digest")
        scopes=[g["suite"]]+(["015c"] if g["suite"]=="015b" else [])
        need([x["suite"] for x in row["runs"]]==scopes,"mutation run scopes")
        statuses={check_run(x,tests[x["suite"]],root,g["id"]+"-"+x["suite"]) for x in row["runs"]}
        status="INCONCLUSIVE" if statuses & {"HARNESS_ERROR","TEST_ERROR","TIMEOUT"} else "DETECTED" if "DETECTED" in statuses else "SURVIVED"
        need(row["status"]==status,"aggregate classification mismatch")
        counts[status]+=1
    need(same(counts,rec["counts"]) and same(counts,stage["counts"]),"aggregate counts mismatch")
    need(rec["status"]==("MUTATION_ANALYSIS_INCONCLUSIVE" if counts["INCONCLUSIVE"] else "MUTATION_ANALYSIS_COMPLETE"),"aggregate status mismatch")
    return {"stage":name,"tests":sum(tests.values()),"counts":counts,"record_sha256":sha(raw)}
def run(repo,pin,roots,out):
    need(not any(k.startswith(("PYTHON","GIT_","LD_","DYLD_")) for k in os.environ),"unsafe inherited environment")
    before=iso.checkout(repo,pin)
    need(not out.exists() and not out.is_symlink() and repo not in (out.resolve(),*out.resolve().parents),"invalid output")
    reg=parse((HERE/"register.json").read_bytes())
    need(reg["implementation_commit"]==BASE and reg["implementation_tree"]==TREE,"register source")
    need(iso.git(repo,"rev-parse",BASE+"^{tree}").decode().strip()==TREE,"implementation tree")
    guard_raw=blob(repo,reg["stages"][0]["commit"],reg["guard_path"])
    guards=parse(guard_raw)
    rebuilt=[]
    for path,suite in PATHS.items():
        for n,line in enumerate(blob(repo,BASE,path).decode().splitlines(),1):
            if line.lstrip().startswith("need("):
                rebuilt.append(dict(id="M%03d"%(len(rebuilt)+1),path=path,line=n,original=line,mutation=line.replace("need(","need(True or ",1),suite=suite))
    need(same(guards,rebuilt) and len(guards)==56,"registered mutation mismatch")
    need([s["name"] for s in reg["stages"]]==["015d","015e","015f"],"stage inventory")
    results=[check_stage(repo,s,p,guards,guard_raw) for s,p in zip(reg["stages"],roots)]
    need(before==iso.checkout(repo,pin),"source checkout changed")
    record={"schema_version":1,"status":"COMPARATIVE_RECORDS_MATCH","results":results,"guard_count":56,"implementation_commit":BASE,"implementation_tree":TREE,"register_sha256":sha((HERE/"register.json").read_bytes()),"checker_sha256":sha(Path(__file__).read_bytes()),"checkout":pin,"acceptance":"PENDING","release_authority":False,"execution_replayed":False,"operator_authenticated":False,"independent_review":False}
    raw=(json.dumps(record,sort_keys=True,indent=2)+"\n").encode()
    with out.open("xb") as f:f.write(raw)
    return {"status":record["status"],"stages":len(results),"guard_count":56,"record_sha256":sha(raw),"acceptance":"PENDING","release_authority":False}
def main():
    if len(sys.argv)!=7:return 64
    try:
        print(json.dumps(run(Path(sys.argv[1]).resolve(),sys.argv[2],[Path(x).resolve() for x in sys.argv[3:6]],Path(sys.argv[6]).absolute()),sort_keys=True));return 2
    except (ValueError,OSError,KeyError,TypeError,subprocess.SubprocessError) as e:
        print("REJECT: "+str(e),file=sys.stderr);return 1
if __name__=="__main__":sys.exit(main())
