"""Targeted integrated survivor tests; exact test inventory and mutation bytes."""
import sys
if not (sys.flags.isolated and sys.flags.no_site and sys.flags.dont_write_bytecode):
    print("REJECT: use -I -S -B",file=sys.stderr);sys.exit(1)
import json,os,tempfile,subprocess
from pathlib import Path
HERE=Path(__file__).resolve().parent
ROOT=HERE.parents[1]
sys.path.insert(0,str(HERE))
import run_components as c
sys.path.insert(0,str(ROOT/"research/diy-ver-018"))
import inventory as inv
from mutation_replay import mutate
need=inv.need
sha=inv.sha
BASELINE="c5374a710fdf6d76fef70d52569fb7ddafef3965e13b7be1ccf7f80b11164db4"
CLI="aeb5d19a2a961467147a313b07af37aea5fd34c714d7051ae519bbefeccf9ca2"
def read_record(path,digest):
    raw=path.read_bytes();need(sha(raw)==digest,"record digest mismatch")
    obj=json.loads(raw);need(obj["acceptance"]=="PENDING" and obj["release_authority"] is False,"authority mismatch")
    return obj
def classify(row,expected):
    need(row["tests"]==expected["tests"] and row["run"]==expected["run"],"test ID inventory changed")
    need(all(x in row["tests"] for x in row["failures"]+row["errors"]),"unknown failing test")
    if row["exit"]==0 and not row["failures"] and not row["errors"]:return "SURVIVED"
    if row["exit"]==1 and row["failures"] and not row["errors"]:return "DETECTED"
    return "INCONCLUSIVE"
def execute(target,suite,out,expected):
    try:
        row=c.execute(target,HERE,suite,out)
        status=classify(row,expected)
        return dict(row,suite=suite,status=status)
    except (ValueError,OSError,KeyError,TypeError,subprocess.SubprocessError) as e:
        return dict(suite=suite,status="INCONCLUSIVE",diagnostic=str(e),log_sha256={p.name:sha(p.read_bytes()) for p in out.glob(suite+".*")})
def run(pin,out,reference,cli_path):
    need(not any(k.startswith(("PYTHON","GIT_","LD_","DYLD_")) for k in os.environ),"unsafe inherited environment")
    need(not out.exists() and not out.is_symlink() and ROOT not in out.resolve().parents,"invalid output")
    before=inv.iso.checkout(ROOT,pin)
    raw=(ROOT/"research/diy-ver-018/inventory.json").read_bytes();guards=json.loads(raw);inv.validate(ROOT,guards)
    old=read_record(reference,BASELINE)
    need(old["status"]=="MIGRATED_COMPONENT_BASELINE_MATCH" and old["tests"]==47 and old["checkout"]=="e12d49f1b30ade82297f6ffb5838a08da9d8ea76","baseline identity")
    for s,r in old["suites"].items():
        need(r["exit"]==0 and not r["failures"] and not r["errors"],"historical baseline failure")
        for ext in ("stdout","stderr"):need(sha((reference.parent/(s+"."+ext)).read_bytes())==r[ext+"_sha256"],"baseline log digest")
    cli=read_record(cli_path,CLI)
    need(cli["status"]=="MUTATION_REPLAY_COMPLETE" and cli["mode"]=="full" and cli["executed"]==98 and cli["inventory_sha256"]==sha(raw),"CLI inventory mismatch")
    need([x["id"] for x in cli["mutations"]]==[g["id"] for g in guards],"CLI mutation IDs")
    need(cli["counts"]=={"DETECTED":3,"SURVIVED":95,"INCONCLUSIVE":0},"CLI counts")
    selected={"M002","M004","M005","M007","M011","M012","M013","M014","M015","M017","M019","M020","M021","M022","M023","M024","M025","M026","M027","M028","M029","M030"}
    need(len([g for g in guards if g["id"] in selected])==22,"target inventory")
    c.SUITES={"integrate_guards":23}
    c.MODULES={"integrate_guards":"integrate017e"}
    expected={"tests":["test_integrate_guards_migrated.Guards."+n for n in sorted(["test_M002","test_M004","test_M005","test_M007","test_M011","test_M012","test_M013","test_M014","test_M015","test_M017","test_M019","test_M020","test_M021","test_M022","test_M023","test_M024","test_M025","test_M026","test_M027","test_M028","test_M029","test_M030","test_positive_evaluate"])],"run":23}
    out.mkdir();rows=[]
    with tempfile.TemporaryDirectory(prefix="diy018e-") as t:
        overlay=Path(t);files={}
        for name,(mode,oid) in before.items():
            if name.startswith("research/"):
                p=overlay/name;p.parent.mkdir(parents=True,exist_ok=True)
                files[name]=inv.iso.git(ROOT,"cat-file","blob",oid);p.write_bytes(files[name])
        target=overlay/"research/diy-ver-017e"
        baseline_dir=out/"baseline";baseline_dir.mkdir()
        baseline=[execute(target,s,baseline_dir,expected) for s in c.SUITES]
        need(all(x["status"]=="SURVIVED" for x in baseline),"overlay baseline failed")
        for g,prior in zip(guards,cli["mutations"]):
            if g["id"] not in selected:continue
            p=overlay/g["target_path"];original=files[g["target_path"]]
            need(original==inv.iso.git(ROOT,"show",inv.NEW+":"+g["target_path"]),"candidate source changed")
            changed=mutate(original,g)
            need(sha(original)==prior["original_sha256"] and sha(changed)==prior["mutated_sha256"],"CLI mutation bytes mismatch")
            dst=out/g["id"];dst.mkdir()
            # All three suites for every mutant, including cross-module dependencies.
            try:
                p.write_bytes(changed)
                runs=[execute(target,s,dst,expected) for s in c.SUITES]
                need(p.read_bytes()==changed,"mutant changed")
            finally:p.write_bytes(original)
            statuses={x["status"] for x in runs}
            status="INCONCLUSIVE" if "INCONCLUSIVE" in statuses else "DETECTED" if "DETECTED" in statuses else "SURVIVED"
            combined="DETECTED" if prior["status"]=="DETECTED" or status=="DETECTED" else status
            rows.append(dict(id=g["id"],status=status,cli_status=prior["status"],combined_status=combined,original_sha256=sha(original),mutated_sha256=sha(changed),runs=runs))
            print(g["id"]+": "+status+" combined="+combined,flush=True,file=sys.stderr)
        need(all((overlay/n).read_bytes()==data for n,data in files.items()),"overlay restore mismatch")
        need({str(p.relative_to(overlay)) for p in overlay.rglob("*") if p.is_file()}==set(files),"overlay inventory changed")
    need(before==inv.iso.checkout(ROOT,pin),"checkout changed")
    counts=lambda key:{s:sum(x[key]==s for x in rows) for s in ("DETECTED","SURVIVED","INCONCLUSIVE")}
    component=counts("status");combined=counts("combined_status")
    result=dict(schema_version=1,status="TARGETED_COMPONENT_MUTATION_INCONCLUSIVE" if component["INCONCLUSIVE"] else "TARGETED_COMPONENT_MUTATION_COMPLETE",scope="TWENTYTWO_INTEGRATED_SURVIVORS_ONLY",checkout=pin,original_population=98,executed=len(rows),tests_per_mutant=23,component_counts=component,combined_counts=combined,baseline=baseline,mutations=rows,inventory_sha256=sha(raw),historical_component_sha256=BASELINE,cli_record_sha256=CLI,acceptance="PENDING",release_authority=False)
    data=(json.dumps(result,sort_keys=True,indent=2)+"\n").encode();(out/"mutation.json").write_bytes(data)
    print(json.dumps({k:result[k] for k in ("status","executed","tests_per_mutant","component_counts","combined_counts","acceptance","release_authority")}|{"record_sha256":sha(data)},sort_keys=True))
    return 1 if component["INCONCLUSIVE"] else 2
def main():
    if len(sys.argv)!=5:return 64
    try:return run(sys.argv[1],*(Path(x).absolute() for x in sys.argv[2:]))
    except (ValueError,OSError,KeyError,TypeError,subprocess.SubprocessError) as e:
        print("REJECT: "+str(e),file=sys.stderr);return 1
if __name__=="__main__":sys.exit(main())
