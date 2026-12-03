"""DIY-VER-020b actual CLI controls: N2 repository-local execution boundary plus original F1 (015i) controls.

Every case runs the real scripts/verify.py of the pinned implementation commit in a disposable clone.
A case passes only with exit 1, empty stdout, the exact rejection diagnostic, no output directory and
no sentinel bytes. Calibration replays the same setup against the pre-remediation baseline entrypoint
to show that the sentinel is live (would execute) where the configuration is execution-capable.
"""
import sys
if __name__=="__main__" and not (sys.flags.isolated and sys.flags.no_site and sys.flags.dont_write_bytecode):
    print("REJECT: use -I -S -B",file=sys.stderr);sys.exit(1)
import hashlib,json,os,shutil,subprocess,tempfile
from pathlib import Path
HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parent/"diy-ver-015b"));sys.path.insert(0,str(HERE.parent/"diy-ver-015i"))
import isolate as iso
import controls as f1
IMPL="29f08ab6f48b0212baf6536f963020be3cb4bbaf"
IMPL_TREE="66a5711625d1c337cc9bdfec14a128ad7fea4ee1"
BASELINE="d0f7b6b2541c449020c8cfe6908e7e8371d19b1c"
CHILD_ENV={"PATH":"/usr/bin:/bin","LANG":"C.UTF-8","LC_ALL":"C.UTF-8"}
# case -> (exact expected rejection, sentinel required to be live on the baseline calibration)
CASES={
 "N2-01-original-info-attributes-clean-filter":("repository metadata: info/attributes",True),
 "N2-02-clean-filter-untracked-gitattributes":("repository config key: filter.n2b.clean",True),
 "N2-03-process-filter":("repository config key: filter.proc.process",True),
 "N2-04-config-include":("repository config key: include.path",True),
 "N2-05-config-includeif":("repository config key: includeif.gitdir:**.path",True),
 "N2-06-config-worktree-extension":("repository metadata: config.worktree",True),
 "N2-07-gitfile-redirection":("repository metadata: .git must be a directory",True),
 "N2-08-core-worktree":("repository config key: core.worktree",False),
 "N2-09-commondir":("repository metadata: commondir",False),
 "N2-10-alternates":("repository metadata: objects/info/alternates",False),
 "N2-11-grafts":("repository metadata: info/grafts",False),
 "N2-12-shallow":("repository metadata: shallow",False),
 "N2-13-config-symlink":("repository metadata: symlink in .git",False),
 "N2-14-index-gitlink":("index gitlink or unmerged entry",False),
 "N2-15-fsmonitor-config":("repository config key: core.fsmonitor",False),
 "N2-16-hookspath-config":("repository config key: core.hookspath",False),
 "N2-17-partial-clone-promisor":("repository config key: remote.origin.promisor",False),
 "N2-18-inert-attributes-but-checkstat":("repository config key: core.checkstat",False),
}
def need(ok,msg):
    if not ok:raise ValueError(msg)
def sha(b):return hashlib.sha256(b).hexdigest()
def clone(repo,dest,commit):
    iso.git(repo,"clone","-q","--no-local","--no-checkout",str(repo),str(dest))
    iso.git(dest,"checkout","-q","--detach",commit)
    # Historical pinned commits may only be reachable from the source's remote-tracking refs.
    iso.git(dest,"fetch","-q","--no-tags",str(repo),*iso.PINS)
    iso.checkout(dest,commit)
def cfg(dest,key,value):iso.git(dest,"config","--file",str(dest/".git"/"config"),key,value)
def touch_all(dest):
    # Invalidate index stat data so status re-reads every tracked file (worst case for filters).
    for p in dest.rglob("*"):
        if ".git" not in p.relative_to(dest).parts and p.is_file() and not p.is_symlink():os.utime(p,None)
def setup(case,work,dest,sentinel):
    clean="sh -c 'printf x >> "+str(sentinel)+"; cat'"
    if case=="N2-01-original-info-attributes-clean-filter":
        cfg(dest,"filter.n2.clean",clean);cfg(dest,"filter.n2.smudge","cat")
        (dest/".git/info/attributes").write_text("* filter=n2\n")
    elif case=="N2-02-clean-filter-untracked-gitattributes":
        cfg(dest,"filter.n2b.clean",clean);(dest/".gitattributes").write_text("* filter=n2b\n")
    elif case=="N2-03-process-filter":
        cfg(dest,"filter.proc.process","sh -c 'printf x >> "+str(sentinel)+"'")
        (dest/".git/info/attributes").write_text("")
        (dest/".gitattributes").write_text("* filter=proc\n")
    elif case=="N2-04-config-include":
        inc=work/"include.cfg";inc.write_text("[filter \"inc\"]\n\tclean = \""+clean+"\"\n")
        cfg(dest,"include.path",str(inc));(dest/".gitattributes").write_text("* filter=inc\n")
    elif case=="N2-05-config-includeif":
        inc=work/"include.cfg";inc.write_text("[filter \"incif\"]\n\tclean = \""+clean+"\"\n")
        cfg(dest,"includeIf.gitdir:**.path",str(inc));(dest/".gitattributes").write_text("* filter=incif\n")
    elif case=="N2-06-config-worktree-extension":
        cfg(dest,"core.repositoryformatversion","1");cfg(dest,"extensions.worktreeConfig","true")
        (dest/".git/config.worktree").write_text("[filter \"wt\"]\n\tclean = \""+clean+"\"\n")
        (dest/".gitattributes").write_text("* filter=wt\n")
    elif case=="N2-07-gitfile-redirection":
        real=work/"redirected-gitdir";os.rename(dest/".git",real);(dest/".git").write_text("gitdir: "+str(real)+"\n")
        iso.git(dest,"config","filter.gf.clean",clean);(real/"info/attributes").write_text("* filter=gf\n")
    elif case=="N2-08-core-worktree":
        other=work/"other-worktree";other.mkdir();cfg(dest,"core.worktree",str(other))
    elif case=="N2-09-commondir":(dest/".git/commondir").write_text(str(work/"elsewhere")+"\n")
    elif case=="N2-10-alternates":(dest/".git/objects/info").mkdir(exist_ok=True);(dest/".git/objects/info/alternates").write_text(str(work/"elsewhere")+"\n")
    elif case=="N2-11-grafts":(dest/".git/info/grafts").write_text("")
    elif case=="N2-12-shallow":(dest/".git/shallow").write_text("")
    elif case=="N2-13-config-symlink":
        os.rename(dest/".git/config",work/"config");(dest/".git/config").symlink_to(work/"config")
    elif case=="N2-14-index-gitlink":
        head=iso.git(dest,"rev-parse","HEAD").decode().strip()
        iso.git(dest,"update-index","--add","--cacheinfo","160000,"+head+",gitlink-control")
    elif case=="N2-15-fsmonitor-config":cfg(dest,"core.fsmonitor","sh -c 'printf x >> "+str(sentinel)+"'")
    elif case=="N2-16-hookspath-config":
        hooks=work/"hooks";hooks.mkdir()
        for h in ("post-index-change","reference-transaction"):
            (hooks/h).write_text("#!/bin/sh\nprintf x >> "+str(sentinel)+"\n");(hooks/h).chmod(0o755)
        cfg(dest,"core.hooksPath",str(hooks))
    elif case=="N2-17-partial-clone-promisor":
        cfg(dest,"remote.origin.promisor","true");cfg(dest,"core.repositoryformatversion","1");cfg(dest,"extensions.partialClone","origin")
    elif case=="N2-18-inert-attributes-but-checkstat":
        (dest/".git/info/attributes").write_text("# inert comment\n\n");cfg(dest,"core.checkStat","minimal")
    else:need(False,"unknown case")
    touch_all(dest)
def execute(repo,out,case,commit):
    with tempfile.TemporaryDirectory() as t:
        work=Path(t).resolve();dest=work/"repo";clone(repo,dest,commit)
        sentinel=work/"sentinel";output=work/"output"
        setup(case,work,dest,sentinel)
        expected=CASES[case][0]
        cmd=[sys.executable,"-I","-S","-B",str(dest/"scripts/verify.py"),str(dest),commit,"regression",str(output)]
        p=subprocess.run(cmd,cwd=dest,env=CHILD_ENV,capture_output=True,timeout=1500)
        count=len(sentinel.read_bytes()) if sentinel.exists() else 0
        tag=case+("" if commit==IMPL else ".baseline")
        (out/(tag+".stdout")).write_bytes(p.stdout);(out/(tag+".stderr")).write_bytes(p.stderr)
        return {"case":case,"commit":commit,"returncode":p.returncode,"expected_rejection":expected,
                "stderr_exact":p.stderr.strip()==("REJECT: "+expected).encode(),"stdout_empty":p.stdout==b"",
                "output_created":output.exists() or output.is_symlink(),"sentinel_executions":count,
                "stdout_sha256":sha(p.stdout),"stderr_sha256":sha(p.stderr),"stdout_text":p.stdout.decode("utf-8","replace").strip()}
def run(repo,pin,out):
    need(sys.flags.isolated and sys.flags.no_site and sys.flags.dont_write_bytecode,"isolated invocation required")
    need(not any(k.startswith(("PYTHON","GIT_","LD_","DYLD_")) for k in os.environ),"unsafe inherited environment")
    need(out.is_absolute() and not out.exists() and not out.is_symlink(),"new absolute output required")
    need(repo not in (out.resolve(),*out.resolve().parents),"output inside repository")
    before=iso.checkout(repo,pin)
    need(iso.git(repo,"rev-parse",IMPL+"^{tree}").decode().strip()==IMPL_TREE,"implementation tree mismatch")
    out.mkdir();(out/"f1").mkdir();rows=[];f1rows=[]
    for case in CASES:
        r=execute(repo,out,case,IMPL)
        r["passed"]=r["returncode"]==1 and r["stderr_exact"] and r["stdout_empty"] and not r["output_created"] and r["sentinel_executions"]==0
        c=execute(repo,out,case,BASELINE)
        r["calibration"]={k:c[k] for k in ("returncode","sentinel_executions","stdout_sha256","stderr_sha256","stdout_text")}
        r["calibration_expected_live"]=CASES[case][1]
        r["calibration_ok"]=(c["sentinel_executions"]>0) if CASES[case][1] else True
        rows.append(r)
        print(case+": "+("PASS" if r["passed"] else "FAIL")+" (baseline rc="+str(c["returncode"])+", sentinel="+str(c["sentinel_executions"])+")",file=sys.stderr,flush=True)
    f1.PIN=IMPL;f1.TREE=IMPL_TREE
    for case in f1.CASES:
        row=f1.case_run(repo,out/"f1",case);f1rows.append(row)
        print("F1 "+case+": "+("PASS" if row["passed"] else "FAIL"),file=sys.stderr,flush=True)
    need(before==iso.checkout(repo,pin),"source checkout changed")
    passed=sum(r["passed"] for r in rows);calibrated=sum(r["calibration_ok"] for r in rows);f1passed=sum(r["passed"] for r in f1rows)
    ok=passed==len(rows) and calibrated==len(rows) and f1passed==len(f1rows)
    record={"schema_version":1,"kind":"n2_repository_local_execution_boundary_controls","checkout":pin,
            "implementation_commit":IMPL,"implementation_tree":IMPL_TREE,"calibration_baseline_commit":BASELINE,
            "git":iso.git(repo,"--version").decode().strip(),"python":sys.version,"interpreter":sys.executable,
            "n2_cases":rows,"n2_passed":passed,"n2_controls":len(rows),"calibration_ok":calibrated,
            "f1_cases":f1rows,"f1_passed":f1passed,"f1_controls":len(f1rows),
            "status":"N2_BOUNDARY_CONTROLS_MATCH" if ok else "CONTROLS_FAIL",
            "harness_sha256":sha(Path(__file__).read_bytes()),"f1_harness_sha256":sha(Path(f1.__file__).read_bytes()),
            "acceptance":"PENDING","release_authority":False,"operator_authenticated":False}
    raw=(json.dumps(record,sort_keys=True,indent=2)+"\n").encode();(out/"controls.json").write_bytes(raw)
    return {k:record[k] for k in ("status","n2_passed","n2_controls","calibration_ok","f1_passed","f1_controls","acceptance","release_authority")}|{"record_sha256":sha(raw)}
def main():
    if len(sys.argv)!=4:return 64
    try:
        r=run(Path(sys.argv[1]).resolve(),sys.argv[2],Path(sys.argv[3]))
        print(json.dumps(r,sort_keys=True));return 2 if r["status"]=="N2_BOUNDARY_CONTROLS_MATCH" else 1
    except (ValueError,OSError,TypeError,KeyError,subprocess.SubprocessError) as e:
        print("REJECT: "+str(e),file=sys.stderr);return 1
if __name__=="__main__":sys.exit(main())
