"""Actual CLI rejection controls against the unchanged supported entrypoint."""
import sys
if __name__=="__main__" and not (sys.flags.isolated and sys.flags.no_site and sys.flags.dont_write_bytecode):
    print("REJECT: use -I -S -B",file=sys.stderr);sys.exit(1)
import hashlib,json,os,subprocess,tempfile
from pathlib import Path
HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parent/"diy-ver-015b"))
import isolate as iso
PIN="a8107151e9edeeeca8dd8fb0a5f83807d3934010"
TREE="cdda36a88cfe6a6d9f3d32961feddc7bcf539aad"
CHILD_ENV={"PATH":"/usr/bin:/bin","LANG":"C.UTF-8","LC_ALL":"C.UTF-8"}
CASES={
    "C01-no-isolation":"invoke with python3 -I -S -B",
    "C02-pythonpath":"unsafe inherited environment",
    "C03-git-env":"unsafe inherited environment",
    "C04-wrong-pin":"checkout pin mismatch",
    "C05-symbolic-pin":"full checkout commit required",
    "C06-unsupported":"unsupported action",
    "C07-claim-arity":"argument count",
    "C08-fixture-arity":"argument count",
    "C09-relative-input":"absolute input paths required",
    "C10-relative-output":"new absolute output required",
    "C11-existing-output":"new absolute output required",
    "C12-inside-output":"output inside repository",
    "C13-dangling-output":"new absolute output required",
    "C14-untracked":"dirty or ignored checkout",
    "C15-ignored":"dirty or ignored checkout",
    "C16-skip-worktree":"flagged index",
    "C17-dirty-dependency":"dirty or ignored checkout",
    "C18-committed-dependency":"boundary bytes mismatch: research/diy-ver-015c/driver.py",
    "C19-other-checkout":"invoke from intended checkout",
}
def need(ok,msg):
    if not ok:raise ValueError(msg)
def sha(b):return hashlib.sha256(b).hexdigest()
def clone(repo,dest):
    iso.git(repo,"clone","-q","--no-local","--no-checkout",str(repo),str(dest))
    iso.git(dest,"checkout","-q","--detach",PIN)
    iso.checkout(dest,PIN)
def verdict(rc,stdout,stderr,expected,output_changed,sentinel_created):
    return (rc==1 and stdout==b"" and stderr.strip()==("REJECT: "+expected).encode()
            and not output_changed and not sentinel_created)
def snapshot(p):
    if p.is_symlink():return {"symlink":os.readlink(p)}
    if not p.exists():return None
    if p.is_dir():
        return {"directory":{str(x.relative_to(p)):("symlink:"+os.readlink(x) if x.is_symlink() else sha(x.read_bytes()) if x.is_file() else "directory") for x in sorted(p.rglob("*"))}}
    return {"file":sha(p.read_bytes())}
def other_checkout(work):
    target=work/"other-checkout";target.mkdir()
    output=work/"output"
    need(target not in (output.resolve(),*output.resolve().parents),"C19 setup: output overlaps supplied repository")
    return target,output
def case_run(repo,out,case):
    with tempfile.TemporaryDirectory() as t:
        work=Path(t);dest=work/"repo";clone(repo,dest)
        env=dict(CHILD_ENV);flags=["-I","-S","-B"];pin=PIN;action="provenance";args=[];target=dest
        output=work/"output";sentinel=work/"sentinel"
        dependency="research/diy-ver-015c/driver.py"
        marker="\nopen("+repr(str(sentinel))+", 'w').write('executed')\n"
        if case=="C01-no-isolation":flags=["-B"]
        elif case=="C02-pythonpath":
            shadow=work/"shadow";shadow.mkdir();(shadow/"tempfile.py").write_text(marker)
            env["PYTHONPATH"]=str(shadow)
        elif case=="C03-git-env":env["GIT_NO_REPLACE_OBJECTS"]="1"
        elif case=="C04-wrong-pin":pin=iso.git(dest,"rev-parse","HEAD^").decode().strip()
        elif case=="C05-symbolic-pin":pin="HEAD"
        elif case=="C06-unsupported":action="legacy"
        elif case=="C07-claim-arity":action="claim"
        elif case=="C08-fixture-arity":action="fixture"
        elif case=="C09-relative-input":
            action="claim";args=["relative",str(work/"cm"),"a"*64,"DIY-D1-002",str(work/"reg"),"b"*64]
        elif case=="C10-relative-output":output=Path("relative-output")
        elif case=="C11-existing-output":output.mkdir();(output/"retain").write_text("unchanged")
        elif case=="C12-inside-output":output=dest/"new-output"
        elif case=="C13-dangling-output":output.symlink_to(work/"missing")
        elif case in ("C14-untracked","C15-ignored"):
            n="research/diy-ver-015c/tempfile.py"
            if case=="C15-ignored":
                with (dest/".git/info/exclude").open("a") as f:f.write("\n/"+n+"\n")
            (dest/n).write_text(marker)
        elif case in ("C16-skip-worktree","C17-dirty-dependency","C18-committed-dependency"):
            p=dest/dependency;p.write_text(p.read_text()+marker)
            if case=="C16-skip-worktree":iso.git(dest,"update-index","--skip-worktree",dependency)
            if case=="C18-committed-dependency":
                iso.git(dest,"add",dependency)
                iso.git(dest,"-c","user.name=Control","-c","user.email=control@example.invalid","-c","commit.gpgsign=false","commit","-qm","Synthetic dependency modification")
                pin=iso.git(dest,"rev-parse","HEAD").decode().strip()
        elif case=="C19-other-checkout":target,output=other_checkout(work)
        else:need(False,"unknown case")
        actual=output if output.is_absolute() else dest/output
        before=snapshot(actual)
        cmd=[sys.executable,*flags,str(dest/"scripts/verify.py"),str(target),pin,action,str(output),*args]
        p=subprocess.run(cmd,cwd=dest,env=env,capture_output=True,timeout=180)
        after=snapshot(actual);changed=before!=after;executed=sentinel.exists()
        expected=CASES[case]
        ok=verdict(p.returncode,p.stdout,p.stderr,expected,changed,executed)
        (out/(case+".stdout")).write_bytes(p.stdout);(out/(case+".stderr")).write_bytes(p.stderr)
        return {"case":case,"expected_rejection":expected,"returncode":p.returncode,"passed":ok,
                "stdout_sha256":sha(p.stdout),"stderr_sha256":sha(p.stderr),
                "output_changed":changed,"sentinel_created":executed,"checkout":pin,
                "entrypoint_sha256":sha((dest/"scripts/verify.py").read_bytes())}
def run(repo,pin,out):
    need(sys.flags.isolated and sys.flags.no_site and sys.flags.dont_write_bytecode,"isolated invocation required")
    need(not any(k.startswith(("PYTHON","GIT_","LD_","DYLD_")) for k in os.environ),"unsafe inherited environment")
    need(out.is_absolute() and not out.exists() and not out.is_symlink(),"new absolute output required")
    need(repo not in (out.resolve(),*out.resolve().parents),"output inside repository")
    before=iso.checkout(repo,pin)
    need(iso.git(repo,"rev-parse",PIN+"^{tree}").decode().strip()==TREE,"entrypoint tree mismatch")
    out.mkdir();rows=[]
    for case in CASES:
        row=case_run(repo,out,case);rows.append(row)
        print(case+": "+("PASS" if row["passed"] else "FAIL"),file=sys.stderr,flush=True)
    need(before==iso.checkout(repo,pin),"source checkout changed")
    passed=sum(x["passed"] for x in rows)
    record={"schema_version":1,"kind":"supported_entrypoint_cli_negative_controls","checkout":pin,
            "entrypoint_commit":PIN,"entrypoint_tree":TREE,"cases":rows,"passed":passed,"controls":len(rows),
            "status":"SUPPORTED_ENTRYPOINT_CONTROLS_MATCH" if passed==len(rows) else "CONTROLS_FAIL",
            "harness_sha256":sha(Path(__file__).read_bytes()),"acceptance":"PENDING","release_authority":False}
    raw=(json.dumps(record,sort_keys=True,indent=2)+"\n").encode()
    (out/"controls.json").write_bytes(raw)
    return {k:record[k] for k in ("status","passed","controls","acceptance","release_authority")}|{"record_sha256":sha(raw)}
def main():
    if len(sys.argv)!=4:return 64
    try:
        r=run(Path(sys.argv[1]).resolve(),sys.argv[2],Path(sys.argv[3]))
        print(json.dumps(r,sort_keys=True));return 2 if r["status"]=="SUPPORTED_ENTRYPOINT_CONTROLS_MATCH" else 1
    except (ValueError,OSError,TypeError,KeyError,subprocess.SubprocessError) as e:
        print("REJECT: "+str(e),file=sys.stderr);return 1
if __name__=="__main__":sys.exit(main())
