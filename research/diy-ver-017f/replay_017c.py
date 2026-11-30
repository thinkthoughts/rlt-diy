"""Actual pinned-package reproduction controls with a caller-supplied expected digest."""
import sys
if not (sys.flags.isolated and sys.flags.no_site and sys.flags.dont_write_bytecode):
    print("REJECT: use -I -S -B",file=sys.stderr);sys.exit(1)
import os,json,hashlib,subprocess
from pathlib import Path
HERE=Path(__file__).resolve().parent;ROOT=HERE.parents[1]
TARGET=ROOT/"research/diy-ver-017c"
sys.path.insert(0,str(ROOT/"research/diy-ver-015b"));import isolate as iso
def need(ok,msg):
    if not ok:raise ValueError(msg)
def sha(b):return hashlib.sha256(b).hexdigest()
def run(pin,out,anchor):
    need(not any(k.startswith(("PYTHON","GIT_","LD_","DYLD_")) for k in os.environ),"unsafe inherited environment")
    need(out.is_absolute() and not out.exists() and not out.is_symlink() and ROOT not in out.resolve().parents,"invalid output")
    need(len(anchor)==64 and all(x in "0123456789abcdef" for x in anchor),"expected anchor syntax")
    before=iso.checkout(ROOT,pin);out.mkdir();rows=[]
    wrong=("0" if anchor[0]!="0" else "1")+anchor[1:]
    cases=[("published-anchor",[anchor],2,None),("wrong-anchor",[wrong],1,"external anchor mismatch"),("missing-anchor",[],64,None),("malformed-anchor",["bad"],1,"external anchor syntax"),("uppercase-anchor",[anchor.upper()],1,"external anchor syntax")]
    for name,args,exit,diag in cases:
        dst=out/name
        p=subprocess.run([sys.executable,"-I","-S","-B",str(TARGET/"reproduce017c.py"),"reproduce",str(ROOT),str(dst),*args],cwd=ROOT,env={"PATH":"/usr/bin:/bin","LANG":"C.UTF-8","LC_ALL":"C.UTF-8"},capture_output=True,timeout=300)
        (out/(name+".stdout")).write_bytes(p.stdout);(out/(name+".stderr")).write_bytes(p.stderr)
        ok=p.returncode==exit
        status=None
        if exit==2:
            x=json.loads(p.stdout);inv=x["invariant"];status=x["status"]
            ok=ok and status=="TEST_EXECUTION_PASS" and x["acceptance"]=="PENDING" and x["release_authority"] is False and inv["external_anchor_match"] is True and inv["anchor_independence_verified"] is False and inv["issuer_authenticated"] is False and inv["anchor_sha256"]==inv["generated_commitment_sha256"]==anchor and sha((dst/"commitment.json").read_bytes())==anchor and len(x["executions"])==2
            for row,scope in zip(x["executions"],("d1","s1")):
                ok=ok and row["scope"]==scope and row["returncode"]==0 and sha((dst/(scope+".log")).read_bytes())==row["log_sha256"]
        else:
            ok=ok and not p.stdout and not (dst/"execution.json").exists() and not (dst/"d1.log").exists() and not (dst/"s1.log").exists()
            if diag:ok=ok and p.stderr.decode().strip()=="REJECT: "+diag
            else:ok=ok and p.stderr.startswith(b"usage:")
        rows.append(dict(case=name,expected_exit=exit,actual_exit=p.returncode,expected_status="TEST_EXECUTION_PASS" if exit==2 else None,actual_status=status,passed=bool(ok),stdout_sha256=sha(p.stdout),stderr_sha256=sha(p.stderr)))
        print(name+": "+("PASS" if ok else "FAIL"),file=sys.stderr,flush=True)
    need(before==iso.checkout(ROOT,pin),"checkout changed")
    result=dict(schema_version=1,evaluator="diy-ver-017c",status="EXTERNAL_ANCHOR_CONTROLS_MATCH" if all(x["passed"] for x in rows) else "CONTROLS_FAIL",checkout=pin,cases=rows,passed=sum(x["passed"] for x in rows),controls=len(rows),expected_anchor=anchor,anchor_independence_verified=False,acceptance="PENDING",release_authority=False)
    raw=(json.dumps(result,sort_keys=True,indent=2)+"\n").encode();(out/"controls.json").write_bytes(raw)
    print(json.dumps({k:result[k] for k in ("status","passed","controls","acceptance","release_authority")}|{"record_sha256":sha(raw)},sort_keys=True));return 2 if result["status"]=="EXTERNAL_ANCHOR_CONTROLS_MATCH" else 1
if __name__=="__main__":
    if len(sys.argv)!=4:sys.exit(64)
    try:sys.exit(run(sys.argv[1],Path(sys.argv[2]).absolute(),sys.argv[3]))
    except (ValueError,OSError,TypeError,KeyError,subprocess.SubprocessError) as e:
        print("REJECT: "+str(e),file=sys.stderr);sys.exit(1)
