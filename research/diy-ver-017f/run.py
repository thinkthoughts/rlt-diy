"""Reproduce all 127 registered CLI controls against latest applicable candidates."""
import sys
if not (sys.flags.isolated and sys.flags.no_site and sys.flags.dont_write_bytecode):
    print("REJECT: use -I -S -B",file=sys.stderr);sys.exit(1)
import os,subprocess,json
from pathlib import Path
HERE=Path(__file__).resolve().parent;ROOT=HERE.parents[1]
sys.path.insert(0,str(HERE));from records import need,sha,parse,check,check_logs,inventory
sys.path.insert(0,str(ROOT/"research/diy-ver-015b"));import isolate as iso
def run(pin,out,history,pkg,cm,dreg,dexec,sreg,sexec):
    need(not any(k.startswith(("PYTHON","GIT_","LD_","DYLD_")) for k in os.environ),"unsafe inherited environment")
    need(not out.exists() and not out.is_symlink() and ROOT not in out.resolve().parents,"invalid output")
    before=iso.checkout(ROOT,pin)
    raw=(HERE/"register.json").read_bytes();reg=parse(raw)
    need([e["id"] for e in reg]==["016","016a","016b","016c","016d","017","017a","017b","017c","017d","017e"],"stage inventory")
    need(sum(e["controls"] for e in reg)==127,"total inventory")
    old={}
    for e in reg:
        need(iso.git(ROOT,"cat-file","-t",e["commit"]).strip()==b"commit","stage not commit")
        need(iso.git(ROOT,"rev-parse",e["commit"]+"^{tree}").decode().strip()==e["tree"],"stage tree mismatch")
        p=history/e["path"];old[e["id"]]=check(p.read_bytes(),e,e["commit"]);check_logs(p.parent,old[e["id"]])
    out.mkdir();results=[]
    for e in reg:
        id=e["id"];dst=out/id
        args=[str(pkg),str(cm),str(dreg),str(dexec)]
        if id in ("016c","017b"):args.extend((str(sreg),str(sexec)))
        if id=="017c":args=["c5dfd2a937b520ae1d0e692568eb3e8539ecbc2434612c72f8d2b319d2b9d74b"]
        p=subprocess.run([sys.executable,"-I","-S","-B",str(HERE/("replay_"+id+".py")),pin,str(dst),*args],cwd=ROOT,env={"PATH":"/usr/bin:/bin","LANG":"C.UTF-8","LC_ALL":"C.UTF-8"},stdout=subprocess.PIPE,stderr=None,timeout=1800)
        (out/(id+".stdout")).write_bytes(p.stdout)
        need(p.returncode==2,"replay failed: "+id)
        rr=(dst/"controls.json").read_bytes();rec=check(rr,e,pin,True);check_logs(dst,rec)
        need(inventory(rec)==inventory(old[id]),"scenario inventory changed: "+id)
        results.append(dict(id=id,evaluator=e["evaluator"],controls=e["controls"],historical_sha256=e["sha256"],replay_sha256=sha(rr)))
        print(id+": "+str(e["controls"])+"/"+str(e["controls"])+" PASS",file=sys.stderr,flush=True)
    need(before==iso.checkout(ROOT,pin),"checkout changed")
    record=dict(schema_version=1,status="CUMULATIVE_EVIDENCE_CONTROLS_MATCH",checkout=pin,evaluator_commit=reg[-1]["commit"],reproducer_commit=reg[8]["commit"],register_sha256=sha(raw),historical_records=11,controls=sum(x["controls"] for x in results),passed=sum(x["controls"] for x in results),results=results,acceptance="PENDING",release_authority=False,independent_review=False,checkpoint_freshness_verified=False,human_independence_verified=False,anchor_independence_verified=False)
    data=(json.dumps(record,sort_keys=True,indent=2)+"\n").encode();(out/"cumulative.json").write_bytes(data)
    print(json.dumps({k:record[k] for k in ("status","historical_records","controls","passed","acceptance","release_authority")}|{"record_sha256":sha(data)},sort_keys=True))
def main():
    if len(sys.argv)!=10:return 64
    try:run(sys.argv[1],*(Path(x).absolute() for x in sys.argv[2:]));return 2
    except (ValueError,OSError,TypeError,KeyError,subprocess.SubprocessError) as e:
        print("REJECT: "+str(e),file=sys.stderr);return 1
if __name__=="__main__":sys.exit(main())
