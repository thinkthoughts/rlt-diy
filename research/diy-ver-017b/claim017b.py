"""Fixed D1/S1 claim-to-source and fresh local execution correspondence."""
import json
import re
import sys
import tempfile
from pathlib import Path
HERE=Path(__file__).resolve().parents[1]
for n in ("005","007","010a","011a"):
    sys.path.insert(0,str(HERE/("diy-ver-"+n)))
import review
import lifecycle
import reproduce
import axis_review

REPOSITORY="https://github.com/thinkthoughts/rlt-diy"
CLAIMS={
    "DIY-D1-002":{"prefix":"d1","commit":"8c1eff6df4dcdec7007449e6b8704de12b4d9f66",
        "spec":"specifications/DIY-D1-001.md","tests":11,
        "args":["batch.json","fixture.json"],"result":"SYNTHETIC_MATCH"},
    "DIY-S1-002":{"prefix":"s1","commit":"5099cf7cabb073fb6fb60a2e086f78087aa366f7",
        "spec":"specifications/DIY-S1-001.md","tests":12,
        "args":["fixture.json"],"result":"SYNTHETIC_ACCOUNTING"},
}

def require(ok,msg):
    if not ok:raise ValueError(msg)

def expected_claim(repo,claim,anchor):
    require(type(claim) is str and claim in CLAIMS,"unknown claim")
    require(review.hex64(anchor),"package anchor")
    c=CLAIMS[claim];p=c["prefix"]
    names=sorted(n for n in reproduce.pack.PROFILE if n.startswith(p+"/") or n==c["spec"])
    sources={}
    for n in names:
        pin,path=reproduce.pack.PROFILE[n]
        raw=reproduce.pack.blob(repo,pin,path)
        sources[n]={"commit":pin,"path":path,"sha256":review.digest(raw)}
    return {"schema_version":1,"claim_id":claim,"subject":{"repository":REPOSITORY,
             "commit":c["commit"],"artifact_anchor_sha256":anchor},
             "claim_document":p+"/README.md","specification":c["spec"],
             "sources":sources,"expected_test_count":c["tests"],
             "scope":"SYNTHETIC_FIXTURE_ONLY"}

def bind(repo,pkg,commitment,anchor,claim,registration_raw,registration_anchor):
    require(review.hex64(registration_anchor) and review.digest(registration_raw)==registration_anchor,
            "registration anchor mismatch")
    expected=expected_claim(repo,claim,anchor)
    require(review.canonical(review.parse(registration_raw))==review.canonical(expected),
            "claim registration differs from pinned source profile")
    result=reproduce.source_check(repo,pkg,commitment,anchor)
    require(result["status"]=="PINNED_SOURCE_AND_INTEGRITY_MATCH","source result")
    return expected

def validate_test_summary(raw,count,rc):
    require(type(rc) is int and rc==0,"test process failed")
    text=raw.decode("utf-8")
    # Harness emits a reserved summary after its own unittest run.
    lines=[x for x in text.splitlines() if x.startswith("DIY_TEST_RESULT ")]
    require(len(lines)==1,"test summary inventory")
    obj=review.parse(lines[0][len("DIY_TEST_RESULT "):].encode())
    require(review.canonical(obj)==review.canonical({"run":count,"failures":0,"errors":0,"skipped":0,
                 "expected_failures":0,"unexpected_successes":0,"successful":True}),"test summary mismatch")
    return obj

TEST_DRIVER="""import json,sys,unittest
sys.path.insert(0,'.')
r=unittest.TextTestRunner(verbosity=2).run(unittest.defaultTestLoader.discover('.'))
d={'run':r.testsRun,'failures':len(r.failures),'errors':len(r.errors),'skipped':len(r.skipped),
   'expected_failures':len(r.expectedFailures),'unexpected_successes':len(r.unexpectedSuccesses),
   'successful':r.wasSuccessful()}
print('DIY_TEST_RESULT '+json.dumps(d,sort_keys=True))
sys.exit(0 if r.wasSuccessful() else 1)
"""

def validate_gate(raw,claim,rc):
    require(type(rc) is int and rc==2,"unexpected gate exit")
    x=review.parse(raw)
    require(type(x) is dict and x.get("status")==CLAIMS[claim]["result"] and
            x.get("acceptance")=="PENDING","gate verdict mismatch")
    if claim=="DIY-D1-002":
        require(x.get("rows")==3 and x.get("outputs")==2 and x.get("total_base_units")==23
                and x.get("chain_verified") is False and x.get("signature_verified") is False,"D1 fixture mismatch")
    else:
        require(type(x.get("baseline")) is dict,"S1 baseline schema")
        require(type(x.get("candidate")) is dict,"S1 candidate schema")
        require(x.get("comparability_verified") is False and x.get("physical_validation") is False
                and x.get("comparison")=={"emissions_per_work":"STRICTLY_LOWER","energy_per_work":"STRICTLY_LOWER"}
                and x["baseline"].get("energy_kwh")==["9","11"]
                and x["candidate"].get("energy_kwh")==["5","7"],"S1 fixture mismatch")
    return x

def run(repo,pkg,commitment,anchor,claim,registration_raw,registration_anchor,out):
    registration=bind(repo,pkg,commitment,anchor,claim,registration_raw,registration_anchor)
    require(not out.exists() and not out.is_symlink(),"output exists")
    require(repo.resolve() not in (out.resolve(),*out.resolve().parents),"output inside repository")
    c=CLAIMS[claim];before=reproduce.identity(repo)
    require(not reproduce.git(repo,"status","--porcelain","--untracked-files=no").strip(),"dirty checkout")
    out.mkdir()
    # Execute only independently pinned Git blob bytes, never supplied package code.
    with tempfile.TemporaryDirectory() as t:
        dst=Path(t)
        for n,s in registration["sources"].items():
            if not n.startswith(c["prefix"]+"/"):continue
            raw=reproduce.pack.blob(repo,s["commit"],s["path"])
            require(review.digest(raw)==s["sha256"],"source changed")
            (dst/Path(n).name).write_bytes(raw)
        cmds=[[sys.executable,"-I","-c",TEST_DRIVER],
              [sys.executable,"-I","verify.py",*c["args"]]]
        records=[]
        for name,cmd in zip(("tests","gate"),cmds):
            proc=review.subprocess.run(cmd,cwd=dst,stdout=review.subprocess.PIPE,
                stderr=review.subprocess.PIPE,timeout=120)
            for suffix,raw in (("stdout",proc.stdout),("stderr",proc.stderr)):
                (out/(name+"."+suffix)).write_bytes(raw)
            result=(validate_test_summary(proc.stdout,c["tests"],proc.returncode) if name=="tests"
                    else validate_gate(proc.stdout,claim,proc.returncode))
            records.append({"stage":name,"argv":cmd,"returncode":proc.returncode,
                "stdout_sha256":review.digest(proc.stdout),"stderr_sha256":review.digest(proc.stderr),
                "result":result})
    require(before==reproduce.identity(repo) and not reproduce.git(repo,"status","--porcelain","--untracked-files=no").strip(),"checkout changed")
    record={"schema_version":1,"kind":"local_claim_execution","registration_sha256":registration_anchor,
            "claim_id":claim,"subject":registration["subject"],"checkout":before,
            "python":sys.version,"runner_sha256":review.digest(Path(__file__).read_bytes()),
            "executions":records,"status":"PINNED_CLAIM_EXECUTION_MATCH",
            "acceptance":"PENDING","release_authority":False,"operator_authenticated":False,
            "semantic_validity_verified":False}
    raw=review.canonical(record)+b"\n"
    (out/"execution.json").write_bytes(raw)
    return dict(record,execution_sha256=review.digest(raw))

def bind_review(review_raw,key_raw,key_digest,execution_raw,registration_raw):
    # This checks a signed reference to exact records, not lifecycle authorization.
    b=axis_review.verify_signature(review_raw,key_raw,key_digest)
    e=review.parse(execution_raw);r=review.parse(registration_raw)
    require(e["registration_sha256"]==review.digest(registration_raw) and
            e["claim_id"]==r["claim_id"] and e["subject"]==r["subject"]==b["subject"],
            "review/record identity mismatch")
    require(b["axis"]=="software_execution" and set(b["evidence_sha256"])==
            {review.digest(execution_raw),review.digest(registration_raw)},"review evidence binding")
    return {"status":"SIGNED_EXECUTION_REFERENCE_MATCH","reported_decision":b["decision"],
            "signature_verified":True,"execution_authenticity_verified":False,
            "lifecycle_currentness_verified":False,"acceptance":"PENDING","release_authority":False}

def main(argv):
    try:
        if len(argv)==6 and argv[1]=="register":
            repo,claim,anchor,out=argv[2:]
            r=expected_claim(Path(repo),claim,anchor)
            raw=review.canonical(r)+b"\n"
            with Path(out).open("xb") as f:f.write(raw)
            result={"status":"CLAIM_REGISTRATION_CREATED","registration_sha256":review.digest(raw),
                    "acceptance":"PENDING","release_authority":False}
        elif len(argv)==10 and argv[1]=="run":
            repo,pkg,cm,anchor,claim,reg,ra,out=argv[2:]
            result=run(Path(repo).resolve(),Path(pkg),Path(cm),anchor,claim,lifecycle.read(Path(reg)),ra,Path(out).absolute())
        else:
            print("usage: claim.py register REPO CLAIM PACKAGE_ANCHOR OUTPUT | run REPO PACKAGE COMMITMENT PACKAGE_ANCHOR CLAIM REGISTRATION REGISTRATION_ANCHOR OUTPUT",file=sys.stderr)
            return 64
        print(json.dumps(result,sort_keys=True));return 2
    except (ValueError,OSError,KeyError,TypeError,RecursionError,review.subprocess.SubprocessError) as e:
        print("REJECT: "+str(e),file=sys.stderr);return 1

if __name__=="__main__":sys.exit(main(sys.argv))
