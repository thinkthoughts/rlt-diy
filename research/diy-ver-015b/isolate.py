"""Isolated launcher for the frozen implementation. Trust the host, not checkout imports."""
import sys
# Before any non-builtin imports. Invoke with python3 -I -S -B.
if __name__=="__main__" and not (sys.flags.isolated and sys.flags.no_site and sys.flags.dont_write_bytecode):
    print("REJECT: invoke with python3 -I -S -B",file=sys.stderr)
    sys.exit(1)
import hashlib
import json
import os
import subprocess
import tempfile
from pathlib import Path

PIN="fb8910a334b1d4ef7da0202683def9a5f93e8ad3"
TREE="29d6a6cd1dffd23ba92b1258924b7a1a92c2a261"
PINS=(PIN,"8c1eff6df4dcdec7007449e6b8704de12b4d9f66","5099cf7cabb073fb6fb60a2e086f78087aa366f7")
ENV={"PATH":"/usr/bin:/bin","LANG":"C.UTF-8","LC_ALL":"C.UTF-8",
     "GIT_CONFIG_NOSYSTEM":"1","GIT_CONFIG_GLOBAL":"/dev/null","GIT_NO_REPLACE_OBJECTS":"1"}
GIT="/usr/bin/git"
def need(ok,msg):
    if not ok:raise ValueError(msg)
def sha(b):return hashlib.sha256(b).hexdigest()
def git(repo,*args):
    return subprocess.run([GIT,"--no-replace-objects","-c","core.fsmonitor=false","-c","core.hooksPath=/dev/null","-C",str(repo),*args],
        env=ENV,stdout=subprocess.PIPE,stderr=subprocess.PIPE,check=True,timeout=120).stdout
def inventory(repo,pin):
    need(git(repo,"cat-file","-t",pin).strip()==b"commit","not a commit")
    out={}
    for row in git(repo,"ls-tree","-rz",pin).split(b"\0"):
        if not row:continue
        meta,name=row.split(b"\t",1);mode,kind,oid=meta.split()
        p=name.decode("utf-8")
        need(mode in (b"100644",b"100755") and kind==b"blob","nonregular tracked path")
        need(all(x not in ("",".","..",".git") for x in p.split("/")),"unsafe path")
        out[p]=(mode,oid.decode())
    return out
def checkout(repo,pin):
    need(git(repo,"rev-parse","HEAD").decode().strip()==pin,"checkout pin mismatch")
    need(not git(repo,"status","--porcelain=v1","-z","--untracked-files=all","--ignored"),"dirty or ignored checkout")
    for row in git(repo,"ls-files","-v","-z").split(b"\0"):
        if row:need(row[:2]==b"H ","flagged index entry")
    files=inventory(repo,pin)
    for name,(mode,oid) in files.items():
        p=repo/name
        need(p.is_file() and not p.is_symlink() and all(not q.is_symlink() for q in p.parents if q!=repo.parent),"nonregular checkout path")
        raw=p.read_bytes()
        need(raw==git(repo,"cat-file","blob",oid),"checkout bytes differ: "+name)
    return files
def materialize(repo,dest):
    # New Git object store; no source index, config, excludes, hooks or worktree.
    dest.mkdir()
    git(dest,"init","-q")
    for pin in PINS:
        git(dest,"fetch","-q","--no-tags",str(repo),pin)
    need(git(dest,"rev-parse",PIN+"^{tree}").decode().strip()==TREE,"frozen tree mismatch")
    git(dest,"checkout","-q","--detach",PIN)
    checkout(dest,PIN)
def launch(repo,pin,action,args,out):
    need(sys.flags.isolated and sys.flags.no_site and sys.flags.dont_write_bytecode,"isolated launcher required")
    need(not any(k.startswith(("PYTHON","GIT_","LD_","DYLD_")) for k in os.environ),"unsafe inherited environment")
    need(not out.exists() and not out.is_symlink(),"output exists")
    need(repo not in (out.resolve(),*out.resolve().parents),"output inside repository")
    before=checkout(repo,pin)
    need(action in ("regression","claim","fixture"),"unknown action")
    scripts={"regression":"diy-ver-013/regression.py","claim":"diy-ver-011b/claim.py","fixture":"diy-ver-012a/fixture.py"}
    # Older scripts insert explicitly named, now verified directories for local imports.
    with tempfile.TemporaryDirectory() as t:
        dst=Path(t)/"frozen"
        materialize(repo,dst)
        script=dst/"research"/scripts[action]
        if action=="regression":
            need(not args,"regression takes no extra arguments")
            cmdargs=[str(dst),str(out)]
        else:
            need(len(args)==(6 if action=="claim" else 5),"argument count")
            indices=(0,1,4) if action=="claim" else (0,1,3,4)
            need(all(Path(args[i]).is_absolute() for i in indices),"absolute input paths required")
            cmdargs=(["run",str(dst),*args,str(out)] if action=="claim" else [str(dst),*args,str(out)])
        cmd=[sys.executable,"-I","-S","-B",str(script),*cmdargs]
        p=subprocess.run(cmd,cwd=dst,env=ENV,stdout=subprocess.PIPE,stderr=subprocess.PIPE,timeout=900)
        sys.stdout.buffer.write(p.stdout);sys.stderr.buffer.write(p.stderr)
        checkout(dst,PIN);need(before==checkout(repo,pin),"source checkout changed")
        need(p.returncode==2,"inner execution rejected")
        rows=[x for x in p.stdout.splitlines() if x.startswith(b"{")]
        need(len(rows)==1,"inner verdict inventory")
        result=json.loads(rows[0])
        expected={"regression":"REGRESSION_MATCH","claim":"PINNED_CLAIM_EXECUTION_MATCH","fixture":"INTEGRATED_RESEARCH_REPRODUCTION_MATCH"}
        need(result.get("status")==expected[action] and result.get("acceptance")=="PENDING" and result.get("release_authority") is False,"inner verdict mismatch")
        record={"schema_version":1,"kind":"isolated_frozen_execution","input_commit":pin,
                "implementation_commit":PIN,"implementation_tree":TREE,"action":action,
                "launcher_sha256":sha(Path(__file__).read_bytes()),"interpreter":sys.executable,
                "python":sys.version,"flags":repr(sys.flags),"sys_path":sys.path,"environment":ENV,
                "source_inventory":{n:sha((dst/n).read_bytes()) for n in inventory(dst,PIN)},
                "inner_stdout_sha256":sha(p.stdout),"inner_stderr_sha256":sha(p.stderr),"inner_result":result,
                "acceptance":"PENDING","release_authority":False,"operator_authenticated":False}
        raw=(json.dumps(record,sort_keys=True,indent=2)+"\n").encode()
        with (out/"isolation.json").open("xb") as f:f.write(raw)
        return {"status":"ISOLATED_EXECUTION_MATCH","action":action,"record_sha256":sha(raw),"acceptance":"PENDING","release_authority":False}
def main(argv):
    if len(argv)<5:
        print("usage: isolate.py REPO EXPECTED_CHECKOUT_COMMIT ACTION OUTPUT [INNER_ARGS...]",file=sys.stderr);return 64
    try:
        repo,pin,action,out,*args=argv[1:]
        result=launch(Path(repo).resolve(),pin,action,args,Path(out).absolute())
        print(json.dumps(result,sort_keys=True));return 2
    except (ValueError,OSError,subprocess.SubprocessError,TypeError,KeyError) as e:
        print("REJECT: "+str(e),file=sys.stderr);return 1
if __name__=="__main__":sys.exit(main(sys.argv))
