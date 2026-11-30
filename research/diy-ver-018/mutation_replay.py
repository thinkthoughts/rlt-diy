"""Bounded mutation replay against current signed CLI controls; disposable source overlay."""
import sys
if __name__=="__main__" and not (sys.flags.isolated and sys.flags.no_site and sys.flags.dont_write_bytecode):
    print("REJECT: use -I -S -B",file=sys.stderr);sys.exit(1)
import json,os,subprocess,tempfile
from pathlib import Path
HERE=Path(__file__).resolve().parent
ROOT=HERE.parents[1]
sys.path.insert(0,str(HERE))
import inventory as inv
sys.path.insert(0,str(ROOT/"research/diy-ver-017f"))
import records as rec
STAGES=("016","016a","016b","016c","016d","017","017a","017b","017d","017e")
ENV={"PATH":"/usr/bin:/bin","LANG":"C.UTF-8","LC_ALL":"C.UTF-8"}
def need(ok,msg):inv.need(ok,msg)
def sha(raw):return inv.sha(raw)
def mutate(raw,g):
    lines=raw.decode().splitlines(keepends=True);i=g["target_line"]-1
    need(lines[i].rstrip("\r\n")==g["target_source"],"mutation source mismatch")
    lines[i]=g["mutation"]+lines[i][len(g["target_source"]):]
    changed="".join(lines).encode()
    need(changed!=raw,"unchanged mutation")
    compile(changed,g["target_path"],"exec")
    return changed
def adapter(raw,root,target):
    s=raw.decode()
    a="ROOT=HERE.parents[1]";b='TARGET=ROOT/"research/diy-ver-017e"'
    need(s.count(a)==1 and s.count(b)==1,"adapter source mismatch")
    return s.replace(a,"ROOT=Path("+repr(str(root))+")").replace(b,"TARGET=Path("+repr(str(target))+")").encode()
def classify(rc,row,expected,folder):
    try:
        need(row["acceptance"]=="PENDING" and row["release_authority"] is False,"authority")
        need(row["checkout"]==expected["checkout"] and row["evaluator"]==expected["evaluator"],"identity")
        need(rec.inventory(row)==rec.inventory(expected),"case inventory")
        need(row["controls"]==len(row["cases"])==expected["controls"],"counts")
        rec.check_logs(folder,row)
        failed=[]
        for x in row["cases"]:
            need(type(x["passed"]) is bool,"case boolean")
            stdout=(folder/(x["case"]+".stdout")).read_bytes()
            stderr=(folder/(x["case"]+".stderr")).read_bytes()
            need(b"Traceback (most recent call last)" not in stderr,"unexpected traceback")
            need(x["actual_exit"] in (0,1,2,3,64),"unexpected exit")
            if x["actual_exit"]==1:
                need(not stdout and stderr.startswith(b"REJECT: "),"unstructured rejection")
            elif x["actual_exit"]==64:
                need(x["expected_exit"]==64 and x["case"] in ("missing-reference-axis","missing-reference-integrated") and not stdout and stderr.startswith(b"usage: "),"unexpected usage exit")
            else:
                parsed=json.loads(stdout)
                need(isinstance(parsed,dict),"unstructured result")
            if x["passed"]:
                need(x["actual_exit"]==x["expected_exit"] and x["actual_status"]==x["expected_status"],"passed mismatch")
            else:failed.append(x["case"])
        need(row["passed"]==row["controls"]-len(failed),"passed count")
        if not failed and rc==2 and row["status"]==expected["status"]:return "SURVIVED",[]
        if failed and rc==1 and row["status"]=="CONTROLS_FAIL":return "DETECTED",failed
    except (ValueError,OSError,KeyError,TypeError) as e:
        print("classification rejected: "+str(e),file=sys.stderr)
    return "INCONCLUSIVE",[]
def load_reference(folder,pin):
    raw=(folder/"cumulative.json").read_bytes()
    need(sha(raw)=="44dcb0898fc83d7555637f27876f0fc4ebf03294bdc9d10aec9695f16308ab62","cumulative digest mismatch")
    summary=rec.parse(raw)
    need(summary["status"]=="CUMULATIVE_EVIDENCE_CONTROLS_MATCH" and summary["controls"]==summary["passed"]==127,"cumulative reference")
    entries={e["id"]:e for e in rec.parse((ROOT/"research/diy-ver-017f/register.json").read_bytes())}
    out={}
    for e in summary["results"]:
        id=e["id"]
        if id not in STAGES:continue
        data=(folder/id/"controls.json").read_bytes()
        need(sha(data)==e["replay_sha256"],"reference replay digest")
        row=rec.check(data,entries[id],summary["checkout"],True);rec.check_logs(folder/id,row)
        out[id]=dict(row,checkout=pin)
    need(set(out)==set(STAGES) and sum(x["controls"] for x in out.values())==122,"reference stage inventory")
    return out
def execute(root,pin,target,stage,out,args,expected):
    out.mkdir()
    src=root/"research/diy-ver-017f"/("replay_"+stage+".py")
    script=out/"adapter.py";script.write_bytes(adapter(src.read_bytes(),root,target))
    argv=args[:4]+(args[4:] if stage in ("016c","017b") else [])
    cmd=[sys.executable,"-I","-S","-B",str(script),pin,str(out/"controls"),*map(str,argv)]
    try:
        p=subprocess.run(cmd,cwd=root,env=ENV,capture_output=True,timeout=1800)
        stdout,stderr,rc=p.stdout,p.stderr,p.returncode
    except subprocess.TimeoutExpired as e:
        stdout,stderr,rc=e.stdout or b"",e.stderr or b"",None
    (out/"adapter.stdout").write_bytes(stdout);(out/"adapter.stderr").write_bytes(stderr)
    try:
        raw=(out/"controls/controls.json").read_bytes()
        status,failed=classify(rc,rec.parse(raw),expected,out/"controls")
    except (ValueError,OSError,KeyError,TypeError):
        raw=b"";status,failed="INCONCLUSIVE",[]
    return dict(stage=stage,status=status,failed=failed,exit=rc,controls_sha256=sha(raw),adapter_sha256=sha(script.read_bytes()),stdout_sha256=sha(stdout),stderr_sha256=sha(stderr))
def run(pin,out,reference,mode,args):
    need(not any(k.startswith(("PYTHON","GIT_","LD_","DYLD_")) for k in os.environ),"unsafe inherited environment")
    need(out.is_absolute() and not out.exists() and not out.is_symlink() and ROOT not in out.resolve().parents,"invalid output")
    before=inv.iso.checkout(ROOT,pin)
    raw=(HERE/"inventory.json").read_bytes();guards=json.loads(raw);inv.validate(ROOT,guards)
    expected=load_reference(reference,pin)
    need(mode in ("smoke","full"),"mode")
    selected=guards if mode=="full" else [g for g in guards if g["id"] in ("M019","M078","M091")]
    # Smoke runs three narrowly targeted stages; full runs every applicable current stage for every mutant.
    stages=STAGES if mode=="full" else ("016","017a","017b")
    out.mkdir();rows=[]
    with tempfile.TemporaryDirectory(prefix="diy018-") as t:
        overlay=Path(t);files={}
        for name,(modebits,oid) in before.items():
            if not name.startswith("research/"):continue
            p=overlay/name;p.parent.mkdir(parents=True,exist_ok=True);data=inv.iso.git(ROOT,"cat-file","blob",oid);p.write_bytes(data);files[name]=data
        target=overlay/"research/diy-ver-017e"
        for g in guards:need(files[g["target_path"]]==inv.iso.git(ROOT,"show",inv.NEW+":"+g["target_path"]),"candidate source changed")
        (out/"baseline").mkdir()
        baseline=[execute(ROOT,pin,target,s,out/"baseline"/s,args,expected[s]) for s in stages]
        need(all(x["status"]=="SURVIVED" for x in baseline),"unmutated baseline failed")
        for g in selected:
            p=overlay/g["target_path"];original=files[g["target_path"]];changed=mutate(original,g)
            dst=out/g["id"];dst.mkdir()
            try:
                p.write_bytes(changed)
                runs=[execute(ROOT,pin,target,s,dst/s,args,expected[s]) for s in stages]
                need(p.read_bytes()==changed,"mutant bytes changed")
            finally:p.write_bytes(original)
            statuses={x["status"] for x in runs}
            status="INCONCLUSIVE" if "INCONCLUSIVE" in statuses else "DETECTED" if "DETECTED" in statuses else "SURVIVED"
            rows.append(dict(id=g["id"],status=status,original_sha256=sha(original),mutated_sha256=sha(changed),runs=runs))
            print(g["id"]+": "+status,flush=True,file=sys.stderr)
        need(all((overlay/n).read_bytes()==data for n,data in files.items()),"overlay restore mismatch")
        need({str(p.relative_to(overlay)) for p in overlay.rglob("*") if p.is_file()}==set(files),"overlay inventory changed")
    need(before==inv.iso.checkout(ROOT,pin),"checkout changed")
    counts={s:sum(x["status"]==s for x in rows) for s in ("DETECTED","SURVIVED","INCONCLUSIVE")}
    result=dict(schema_version=1,status="MUTATION_REPLAY_INCONCLUSIVE" if counts["INCONCLUSIVE"] else "MUTATION_REPLAY_COMPLETE",mode=mode,checkout=pin,original_population=98,executed=len(rows),stages=list(stages),controls_per_mutant=sum(expected[s]["controls"] for s in stages),counts=counts,baseline=baseline,mutations=rows,inventory_sha256=sha(raw),acceptance="PENDING",release_authority=False)
    data=(json.dumps(result,sort_keys=True,indent=2)+"\n").encode();(out/"mutation.json").write_bytes(data)
    print(json.dumps({k:result[k] for k in ("status","mode","original_population","executed","controls_per_mutant","counts","acceptance","release_authority")}|{"record_sha256":sha(data)},sort_keys=True))
    return 1 if counts["INCONCLUSIVE"] else 2
def main():
    if len(sys.argv)!=11:return 64
    try:return run(sys.argv[1],Path(sys.argv[2]).absolute(),Path(sys.argv[3]).absolute(),sys.argv[4],[Path(x).absolute() for x in sys.argv[5:]])
    except (ValueError,OSError,KeyError,TypeError,subprocess.SubprocessError) as e:
        print("REJECT: "+str(e),file=sys.stderr);return 1
if __name__=="__main__":sys.exit(main())
