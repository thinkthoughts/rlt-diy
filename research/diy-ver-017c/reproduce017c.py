"""Source-backed package reproduction and execution record; pending only."""
import sys
if __name__=="__main__" and not (sys.flags.isolated and sys.flags.no_site and sys.flags.dont_write_bytecode):
    print("REJECT: use -I -S -B",file=sys.stderr);sys.exit(1)
import hashlib
import json
import os
import subprocess
import tempfile
from pathlib import Path

HERE=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(HERE/"diy-ver-003"))
import package as pack
sys.path.insert(0,str(HERE/"diy-ver-004"))
import offline

BASE="87c66477c51d3e33adee74c03ebace8bb2a136ff"
PENDING=2
REJECT=1
USAGE=64

def require(ok,msg):
    if not ok:
        raise ValueError(msg)

def sha(raw):
    return hashlib.sha256(raw).hexdigest()

def git(repo,*args):
    env={k:v for k,v in os.environ.items() if not k.startswith("GIT_")}
    env["GIT_NO_REPLACE_OBJECTS"]="1"
    return subprocess.run(["git","--no-replace-objects","-C",str(repo),*args],
        check=True,stdout=subprocess.PIPE,stderr=subprocess.PIPE,env=env,timeout=30).stdout

def identity(repo):
    return {k:git(repo,"rev-parse",v).decode("ascii").strip()
            for k,v in (("commit","HEAD"),("tree","HEAD^{tree}"))}

def source_check(repo,pkg,commitment,anchor):
    a=pack.verify(repo,pkg)
    b=offline.verify(pkg,commitment,anchor)
    require(a["status"]=="PINNED_PACKAGE_MATCH" and b["status"]=="OFFLINE_INTEGRITY_MATCH",
            "unexpected layer verdict")
    return {"status":"PINNED_SOURCE_AND_INTEGRITY_MATCH","payload_files":a["payload_files"],
            "package_files":b["files"],"anchor_sha256":anchor,
            "profile_sources":sorted({pin for pin,path in pack.PROFILE.values()}),
            "source_blob_correspondence":True,"semantic_validity_verified":False,
            "acceptance":"PENDING","release_authority":False}

def reproduce(repo,out,expected_anchor):
    require(offline.ishash(expected_anchor),"external anchor syntax")
    # Do not run code from a caller-provided package. Build from known Git blobs.
    require(not out.exists() and not out.is_symlink(),"output already exists")
    require(repo.resolve() not in (out.resolve(),*out.resolve().parents),
            "output must be outside repository")
    before=identity(repo)
    require(not git(repo,"status","--porcelain","--untracked-files=no").strip(),
            "tracked checkout is dirty")
    out.mkdir()
    pkg=out/"package"
    pack.build(repo,pkg)
    commitment=out/"commitment.json"
    issued=offline.issue(pkg,commitment)["anchor_sha256"]
    require(issued==expected_anchor,"external anchor mismatch")
    invariant=source_check(repo,pkg,commitment,expected_anchor)
    invariant.update(generated_commitment_sha256=issued,external_anchor_match=True,anchor_independence_verified=False,issuer_authenticated=False)
    # Exercise the pinned D1/S1 tests in disposable directories.
    # Test exit is distinct from a pending verifier exit.
    executions=[]
    for scope in ("d1","s1"):
        with tempfile.TemporaryDirectory() as tmp:
            dst=Path(tmp)
            for p in (pkg/scope).iterdir():
                (dst/p.name).write_bytes(p.read_bytes())
            cmd=[sys.executable,"-I","-c",
                "import sys,unittest; sys.path.insert(0,'.'); "
                "sys.exit(not unittest.TextTestRunner(verbosity=2).run("
                "unittest.defaultTestLoader.discover('.')).wasSuccessful())"]
            r=subprocess.run(cmd,cwd=dst,stdout=subprocess.PIPE,stderr=subprocess.STDOUT,
                timeout=120)
            log=out/(scope+".log")
            log.write_bytes(r.stdout)
            executions.append({"scope":scope,"argv":cmd,"returncode":r.returncode,
                               "log":log.name,"log_sha256":sha(r.stdout)})
    after=identity(repo)
    require(before==after and not git(repo,"status","--porcelain","--untracked-files=no").strip(),
            "checkout changed during execution")
    # Environment-specific record, not part of the invariant commitment.
    record={"schema_version":1,"kind":"local_execution_record",
        "checkout":before,"checker_baseline":BASE,
        "python":sys.version,"git":git(repo,"--version").decode().strip(),
        "runner_sha256":sha(Path(__file__).read_bytes()),
        "invariant":invariant,"executions":executions,
        "status":"TEST_EXECUTION_PASS" if all(e["returncode"]==0 for e in executions)
                 else "TEST_EXECUTION_FAIL",
        "acceptance":"PENDING","release_authority":False,
        "operator_authenticated":False}
    (out/"execution.json").write_text(json.dumps(record,sort_keys=True,indent=2)+"\n",encoding="utf-8")
    return record

def main(argv):
    if len(argv)!=5 or argv[1]!="reproduce":
        print("usage: reproduce.py reproduce REPOSITORY OUTPUT_DIRECTORY EXPECTED_ANCHOR",file=sys.stderr)
        return USAGE
    try:
        r=reproduce(Path(argv[2]).resolve(),Path(argv[3]).absolute(),argv[4])
        print(json.dumps(r,sort_keys=True))
        return PENDING if r["status"]=="TEST_EXECUTION_PASS" else REJECT
    except (ValueError,OSError,subprocess.SubprocessError,TypeError,KeyError,RecursionError) as e:
        print("REJECT: "+str(e),file=sys.stderr)
        return REJECT

if __name__=="__main__":
    sys.exit(main(sys.argv))
