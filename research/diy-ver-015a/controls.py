"""CLI-level negative controls adapted from preserved CE-1..4; disposable clones only."""
import hashlib
import json
import os
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path
ROOT=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(ROOT/"research/diy-ver-015"))
import isolate as iso
PIN="3e42ebbc4fb4b112773523f919b462a84da6920b"
TREE="d7bcc25682b931fc7709aa12d49f2df1418ea866"
AUDIT="research/diy-ver-014-audit/ce"
def require(ok,msg):
    if not ok:raise ValueError(msg)
def git(repo,*args):return iso.git(repo,*args)
def digest(raw):return hashlib.sha256(raw).hexdigest()
def clone(repo,dest):
    git(repo,"clone","-q","--no-local","--no-checkout",str(repo),str(dest))
    git(dest,"checkout","-q","--detach",PIN)
    iso.checkout(dest,PIN)
def run(repo,out):
    require(sys.flags.isolated and sys.flags.no_site and sys.flags.dont_write_bytecode,"use -I -S -B")
    require(not out.exists() and not out.is_symlink(),"output exists")
    require(repo not in (out.resolve(),*out.resolve().parents),"output inside repository")
    head=git(repo,"rev-parse","HEAD").decode().strip()
    before=iso.checkout(repo,head)
    require(git(repo,"rev-parse",PIN+"^{tree}").decode().strip()==TREE,"stage A tree mismatch")
    out.mkdir()
    rows=[]
    for case in ("CE-1","CE-2","CE-3","CE-4","CONTROL"):
        with tempfile.TemporaryDirectory() as tmp:
            work=Path(tmp);dest=work/"repo";clone(repo,dest)
            env=dict(os.environ)
            for k in list(env):
                if k.startswith(("PYTHON","GIT_","LD_","DYLD_")):del env[k]
            output=out/(case+"-output")
            sentinel=work/"sentinel"
            action="regression";args=[]
            if case=="CE-1":
                p=dest/"research/diy-ver-005/review.py"
                old="def digest(raw):\n    return hashlib.sha256(raw).hexdigest()"
                text=p.read_text()
                require(text.count(old)==1,"CE-1 source mismatch")
                p.write_text(text.replace(old,"def digest(raw):\n    open("+repr(str(sentinel))+",'a').write('executed\\n')\n    return hashlib.sha256(raw).hexdigest()",1))
                git(dest,"update-index","--skip-worktree","research/diy-ver-005/review.py")
                expected="flagged index entry"
            elif case=="CE-2":
                p="research/diy-ver-013/tempfile.py"
                with (dest/".git/info/exclude").open("a") as f:f.write("\n"+p+"\n")
                shutil.copyfile(dest/AUDIT/"tempfile_shadow_forge.py",dest/p)
                expected="dirty or ignored checkout"
            elif case=="CE-3":
                shadow=work/"shadow";shadow.mkdir()
                shutil.copyfile(dest/AUDIT/"tempfile_shadow_forge.py",shadow/"tempfile.py")
                env["PYTHONPATH"]=str(shadow)
                expected="unsafe inherited environment"
            elif case=="CE-4":
                shutil.copyfile(dest/AUDIT/"tempfile_shadow_sentinel.py",dest/"research/diy-ver-011b/tempfile.py")
                env["CE4_SENTINEL"]=str(sentinel)
                action="claim"
                # Paths need not exist: rejection must precede any claim processing.
                args=[str(work/"package"),str(work/"commitment.json"),"c5dfd2a937b520ae1d0e692568eb3e8539ecbc2434612c72f8d2b319d2b9d74b","DIY-D1-002",str(work/"registration.json"),"a"*64]
                expected="dirty or ignored checkout"
            else:
                # Non-attack positive boundary control: clean checkout reaches action validation.
                action="unknown";expected="unknown action"
            cmd=[sys.executable,"-I","-S","-B",str(dest/"research/diy-ver-015/isolate.py"),str(dest),PIN,action,str(output),*args]
            p=subprocess.run(cmd,cwd=dest,env=env,capture_output=True,timeout=180)
            (out/(case+".stdout")).write_bytes(p.stdout)
            (out/(case+".stderr")).write_bytes(p.stderr)
            ok=p.returncode==1 and p.stderr.strip()==("REJECT: "+expected).encode() and not output.exists() and not sentinel.exists() and not p.stdout
            rows.append({"case":case,"returncode":p.returncode,"expected_rejection":expected,"passed":ok,"stdout_sha256":digest(p.stdout),"stderr_sha256":digest(p.stderr),"output_created":output.exists(),"sentinel_created":sentinel.exists()})
            print(case+": "+("PASS" if ok else "FAIL"),flush=True,file=sys.stderr)
    require(before==iso.checkout(repo,head),"source checkout changed")
    result={"schema_version":1,"kind":"adapted_cli_negative_controls","stage_a_commit":PIN,"stage_a_tree":TREE,"harness_checkout":head,"cases":rows,"status":"EXECUTION_BOUNDARY_CONTROLS_MATCH" if all(x["passed"] for x in rows) else "CONTROLS_FAIL","acceptance":"PENDING","release_authority":False}
    raw=(json.dumps(result,sort_keys=True,indent=2)+"\n").encode()
    (out/"controls.json").write_bytes(raw)
    return {"status":result["status"],"passed":sum(x["passed"] for x in rows),"controls":len(rows),"record_sha256":digest(raw),"acceptance":"PENDING","release_authority":False}
def main(argv):
    if len(argv)!=3:print("usage: controls.py REPO NEW_OUTPUT",file=sys.stderr);return 64
    try:
        r=run(Path(argv[1]).resolve(),Path(argv[2]).absolute())
        print(json.dumps(r,sort_keys=True));return 2 if r["status"]=="EXECUTION_BOUNDARY_CONTROLS_MATCH" else 1
    except (ValueError,OSError,subprocess.SubprocessError,KeyError,TypeError) as e:
        print("REJECT: "+str(e),file=sys.stderr);return 1
if __name__=="__main__":sys.exit(main(sys.argv))
