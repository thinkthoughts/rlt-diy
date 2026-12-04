"""DIY-VER-020d: replay F3-F10 (and F13, F14) 017f stage controls through the supported routes.

Successor of research/diy-ver-020c/route_replay.py (unchanged). The supported routes now run the 020d
successor evaluators. The VER-020c usage translation is removed: verify.py itself returns usage exit 64
for wrong argument counts, which is passed through unchanged and logged as USAGE_DIRECT.


Each 017f replay file runs unchanged (its scenarios and stage-specific assertions are not edited).
Inside the replay process, only the evaluator invocations
    [python, -I, -S, -B, research/diy-ver-017e/integrate017e.py|axis017e.py, evaluate, ...]
are redirected to  python3 -I -S -B scripts/verify.py ROOT PIN integrated|axis NEW_OUTPUT ARGS
(the integrated REPO argument is dropped; the launcher supplies its materialized repository).
The replay then sees the evaluator's own stdout, stderr and exit, read back from the supported
execution record after their SHA-256 digests are checked against current.json. Every other
subprocess call (OpenSSL, Git) passes through. A boundary rejection is returned unchanged.

    route_replay.py REPO EXPECTED_COMMIT NEW_OUTPUT PACKAGE COMMITMENT D1_REG D1_EXEC S1_REG S1_EXEC
"""
import sys
if __name__=="__main__" and not (sys.flags.isolated and sys.flags.no_site and sys.flags.dont_write_bytecode):
    print("REJECT: use -I -S -B",file=sys.stderr);sys.exit(1)
import hashlib,json,os,runpy,subprocess
from pathlib import Path
HERE=Path(__file__).resolve().parent;ROOT=HERE.parents[1]
REPLAYS=ROOT/"research/diy-ver-017f";TARGET=ROOT/"research/diy-ver-017e"
CHILD_ENV={"PATH":"/usr/bin:/bin","LANG":"C.UTF-8","LC_ALL":"C.UTF-8"}
# stage -> (finding, expected stage status, controls)
STAGES={"016":("F3","DECISION_EXIT_CONTROLS_MATCH",6),"016a":("F4","DISSENT_CONTROLS_MATCH",16),
        "016b":("F5","OPERATOR_SEPARATION_CONTROLS_MATCH",8),"016c":("F6","CLAIM_CATEGORY_CONTROLS_MATCH",8),
        "016d":("F7","CURRENT_REFERENCE_CONTROLS_MATCH",18),"017":("F8","HISTORICAL_CHECKER_CONTROLS_MATCH",7),
        "017a":("F9","POLICY_EVIDENCE_CONTROLS_MATCH",18),"017b":("F10","SUSTAINABILITY_GATE_CONTROLS_MATCH",15),
        "017d":("F13","VOCABULARY_CONTROLS_MATCH",14),"017e":("F14","CREDENTIAL_BOUNDARY_CONTROLS_MATCH",12)}
S1_STAGES=("016c","017b")
EXIT={"RESOLVED":0,"PENDING":2,"BLOCKED":3,"REJECTED":1}
EVALUATOR="a7f59bb5952ed9bc0df432758e4f095de19f38cf"
def need(ok,msg):
    if not ok:raise ValueError(msg)
def sha(b):return hashlib.sha256(b).hexdigest()

def routed(pin,work,log,original):
    counter=[0]
    evaluators={str(TARGET/"integrate017e.py"):"integrated",str(TARGET/"axis017e.py"):"axis"}
    def run(cmd,*a,**kw):
        if not (type(cmd) is list and len(cmd)>=6 and cmd[1:4]==["-I","-S","-B"] and cmd[4] in evaluators and cmd[5]=="evaluate"):
            return original(cmd,*a,**kw)
        action=evaluators[cmd[4]];args=list(cmd[6:]);counter[0]+=1;n=counter[0]
        entry={"call":n,"action":action}
        if action=="integrated":
            if not args or args[0]!=str(ROOT):
                entry["translation"]="FOREIGN_REPOSITORY_REFUSED";log.append(entry)
                return subprocess.CompletedProcess(cmd,1,b"",b"REJECT: adapter: integrated repository argument is not the checkout\n")
            args=args[1:]
        out=work/("call-%04d"%n)
        v=[sys.executable,"-I","-S","-B",str(ROOT/"scripts/verify.py"),str(ROOT),pin,action,str(out),*args]
        p=original(v,cwd=ROOT,env=CHILD_ENV,capture_output=True,timeout=1800)
        entry.update(verify_exit=p.returncode,verify_stdout_sha256=sha(p.stdout),verify_stderr_sha256=sha(p.stderr))
        last=p.stderr.decode("utf-8","replace").strip().splitlines()[-1:] or [""]
        if p.returncode==64 and p.stdout==b"" and not out.exists():
            entry["translation"]="USAGE_DIRECT";log.append(entry)
            return subprocess.CompletedProcess(cmd,64,p.stdout,p.stderr)
        if p.returncode==1 and p.stdout==b"":
            entry["translation"]="BOUNDARY_REJECTION";entry["diagnostic"]=last[0];log.append(entry)
            return subprocess.CompletedProcess(cmd,p.returncode,p.stdout,p.stderr)
        r=json.loads(p.stdout)
        rec_raw=(out/"current.json").read_bytes();rec=json.loads(rec_raw);ep=json.loads((out/"entrypoint.json").read_bytes())
        eo=(out/"evaluator.stdout").read_bytes();ee=(out/"evaluator.stderr").read_bytes()
        need(r.get("status")=="SUPPORTED_EXECUTION_MATCH" and ep.get("status")=="SUPPORTED_EXECUTION_MATCH","adapter: supported status")
        need(sha(eo)==rec["stdout_sha256"] and sha(ee)==rec["stderr_sha256"],"adapter: evaluator log digest")
        need(sha(rec_raw)==ep["boundary_record_sha256"],"adapter: record digest")
        need(p.returncode==EXIT[rec["decision"]]==rec["evaluator_exit"] and r["decision"]==rec["decision"],"adapter: decision exit")
        need(rec["release_authority"] is False and rec["acceptance"]=="PENDING" and rec["human_independence_verified"] is False
             and rec["physical_validation_verified"] is False and ep["release_authority"] is False,"adapter: authority")
        mods=json.loads((out/"modules.json").read_bytes())
        need(mods["status"]=="PINNED_MODULE_CORRESPONDENCE" and mods["outside_modules"]==[],"adapter: module correspondence")
        need(rec["evaluator_commit"]==EVALUATOR,"adapter: evaluator commit")
        entry.update(translation="SUPPORTED_EXECUTION",evaluator_commit_checked=True,evaluator_commit=rec["evaluator_commit"],decision=rec["decision"],evaluator_exit=rec["evaluator_exit"],
                     evaluator_status=rec["evaluator_status"],diagnostic=rec["diagnostic"],record_sha256=sha(rec_raw),
                     loaded_modules=len(mods["loaded_modules"]))
        log.append(entry)
        return subprocess.CompletedProcess(cmd,rec["evaluator_exit"],eo,ee)
    return run

def stage(argv):
    sid,pin,work,*rest=argv
    need(sid in STAGES,"unknown stage")
    work=Path(work);log=[]
    original=subprocess.run
    subprocess.run=routed(pin,work,log,original)
    script=REPLAYS/("replay_"+sid+".py")
    sys.argv=[str(script),pin,*rest]
    code=0
    try:runpy.run_path(str(script),run_name="__main__")
    except SystemExit as e:code=e.code
    finally:
        subprocess.run=original
        (work/"route-log.json").write_text(json.dumps(log,indent=2,sort_keys=True)+"\n")
    return code

def run(repo,pin,out,pkg,cm,dreg,dexec,sreg,sexec):
    need(repo==ROOT,"invoke from intended checkout")
    need(not any(k.startswith(("PYTHON","GIT_","LD_","DYLD_")) for k in os.environ),"unsafe inherited environment")
    need(out.is_absolute() and not out.exists() and not out.is_symlink() and ROOT not in out.resolve().parents,"invalid output")
    out.mkdir();results=[]
    for sid,(finding,status,controls) in STAGES.items():
        work=out/("route-"+sid);work.mkdir()
        args=[str(pkg),str(cm),str(dreg),str(dexec)]+([str(sreg),str(sexec)] if sid in S1_STAGES else [])
        p=subprocess.run([sys.executable,"-I","-S","-B",str(Path(__file__).resolve()),"--stage",sid,pin,str(work),str(out/sid),*args],
                         cwd=ROOT,env=CHILD_ENV,stdout=subprocess.PIPE,stderr=None,timeout=7200)
        (out/(sid+".stdout")).write_bytes(p.stdout)
        rec_raw=(out/sid/"controls.json").read_bytes() if (out/sid/"controls.json").is_file() else b"{}"
        rec=json.loads(rec_raw);log=json.loads((work/"route-log.json").read_text())
        routed_calls=[x for x in log if x["translation"]=="SUPPORTED_EXECUTION"]
        ok=(p.returncode==2 and rec.get("status")==status and rec.get("passed")==rec.get("controls")==controls
            and rec.get("acceptance")=="PENDING" and rec.get("release_authority") is False and len(log)>=controls
            and all(x["translation"] in ("SUPPORTED_EXECUTION","USAGE_DIRECT") for x in log)
            and all(x.get("evaluator_commit_checked") for x in log if x["translation"]=="SUPPORTED_EXECUTION"))
        decisions={}
        for x in routed_calls:decisions[x["decision"]]=decisions.get(x["decision"],0)+1
        results.append(dict(stage=sid,finding=finding,expected_status=status,status=rec.get("status"),controls=controls,
            passed=rec.get("passed"),exit=p.returncode,routed_calls=len(log),supported_executions=len(routed_calls),
            usage_translations=sum(x["translation"]=="USAGE_BOUNDARY" for x in log),usage_direct=sum(x["translation"]=="USAGE_DIRECT" for x in log),decisions=decisions,
            controls_sha256=sha(rec_raw),route_log_sha256=sha((work/"route-log.json").read_bytes()),ok=ok))
        print(sid+" "+finding+": "+str(rec.get("passed"))+"/"+str(controls)+(" PASS" if ok else " FAIL")+" decisions="+json.dumps(decisions,sort_keys=True),file=sys.stderr,flush=True)
    total=sum(r["controls"] for r in results);ok=all(r["ok"] for r in results)
    record=dict(schema_version=1,kind="supported_route_stage_replay",checkout=pin,stages=results,controls=total,
        passed=sum(r["passed"] or 0 for r in results if r["ok"]),
        supported_executions=sum(r["supported_executions"] for r in results),
        status="SUPPORTED_ROUTE_REPLAY_MATCH" if ok else "REPLAY_FAIL",adapter_sha256=sha(Path(__file__).read_bytes()),
        replay_files={("replay_"+s+".py"):sha((REPLAYS/("replay_"+s+".py")).read_bytes()) for s in STAGES},
        synthetic_keys=True,acceptance="PENDING",release_authority=False,human_independence_verified=False,physical_validation_verified=False)
    raw=(json.dumps(record,sort_keys=True,indent=2)+"\n").encode();(out/"replay.json").write_bytes(raw)
    return {k:record[k] for k in ("status","controls","passed","supported_executions","acceptance","release_authority")}|{"record_sha256":sha(raw)}

def main(argv):
    try:
        if len(argv)>=2 and argv[1]=="--stage":return stage(argv[2:])
        if len(argv)!=10:print("usage: route_replay.py REPO EXPECTED_COMMIT NEW_OUTPUT PACKAGE COMMITMENT D1_REG D1_EXEC S1_REG S1_EXEC",file=sys.stderr);return 64
        r=run(Path(argv[1]).resolve(),argv[2],*(Path(x).absolute() for x in argv[3:]))
        print(json.dumps(r,sort_keys=True));return 2 if r["status"]=="SUPPORTED_ROUTE_REPLAY_MATCH" else 1
    except (ValueError,OSError,TypeError,KeyError,subprocess.SubprocessError) as e:
        print("REJECT: "+str(e),file=sys.stderr);return 1
if __name__=="__main__":sys.exit(main(sys.argv))
