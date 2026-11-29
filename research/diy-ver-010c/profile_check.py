"""Explicit applicability and runtime preflight; pending-only research prototype."""
import hashlib
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

HERE=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(HERE/"diy-ver-005"))
import review

AXES=("statement_identity","source_fidelity","analytical_proof","lean_check",
      "rlt_check","software_execution","implementation_correspondence",
      "external_observation","physical_validation","independent_review")
# Minimum requirements, not an assertion that every claim in a category is alike.
MINIMUM={
    "mathematics":{"statement_identity","analytical_proof","independent_review"},
    "software":{"statement_identity","source_fidelity","software_execution",
                "implementation_correspondence","independent_review"},
    "simulation":{"statement_identity","source_fidelity","analytical_proof","software_execution",
                  "implementation_correspondence","independent_review"},
    "physical_experiment":{"statement_identity","external_observation","physical_validation","independent_review"},
    "sustainability":{"statement_identity","source_fidelity","implementation_correspondence",
                      "external_observation","physical_validation","independent_review"},
}
# A mathematical/software/simulation-only profile cannot imply physical applicability.
PHYSICAL={"external_observation","physical_validation"}

def require(ok,msg):
    if not ok:
        raise ValueError(msg)

def applicability(raw,anchor):
    require(review.hex64(anchor) and review.digest(raw)==anchor,"policy anchor mismatch")
    p=review.obj(review.parse(raw),("schema_version","subject","category","obligations"))
    require(type(p["schema_version"]) is int and p["schema_version"]==1,"schema version")
    s=review.obj(p["subject"],("repository","commit","artifact_anchor_sha256"))
    require(type(s["repository"]) is str and 1<=len(s["repository"].strip())<=512
            and type(s["commit"]) is str and re.fullmatch("[0-9a-f]{40}",s["commit"])
            and review.hex64(s["artifact_anchor_sha256"]),"subject identity")
    c=p["category"]
    require(type(c) is str and c in MINIMUM,"unknown research category")
    rows=review.obj(p["obligations"],AXES)
    counts={"REQUIRED":0,"DEFERRED":0,"INAPPLICABLE":0}
    for axis,r in rows.items():
        review.obj(r,("classification","rationale","revisit_condition"))
        k=r["classification"]
        require(type(k) is str and k in counts,"classification")
        require(type(r["rationale"]) is str and 1<=len(r["rationale"].strip())<=2000,"missing rationale")
        require(axis not in MINIMUM[c] or k=="REQUIRED","mandatory obligation omitted: "+axis)
        if k=="DEFERRED":
            require(type(r["revisit_condition"]) is str and 1<=len(r["revisit_condition"].strip())<=2000,
                    "deferred obligation requires revisit condition")
        else:
            require(r["revisit_condition"] is None,"unexpected revisit condition")
        counts[k]+=1
    return {"status":"APPLICABILITY_POLICY_MATCH","subject":s,"category":c,
            "counts":counts,"required_axes":sorted(a for a,r in rows.items() if r["classification"]=="REQUIRED"),
            "deferred_axes":sorted(a for a,r in rows.items() if r["classification"]=="DEFERRED"),
            "inapplicable_axes":sorted(a for a,r in rows.items() if r["classification"]=="INAPPLICABLE"),
            "rationale_validated":False,"obligations_satisfied":False,
            "acceptance":"PENDING","release_authority":False}

def filehash(path):
    h=hashlib.sha256()
    with Path(path).open("rb") as f:
        for b in iter(lambda:f.read(65536),b""):
            h.update(b)
    return h.hexdigest()

def tool(name):
    p=shutil.which(name)
    require(p is not None,"missing executable: "+name)
    p=str(Path(p).resolve())
    before=filehash(p)
    r=subprocess.run([p,"--version"] if name=="git" else [p,"version"],
                     stdout=subprocess.PIPE,stderr=subprocess.PIPE,timeout=30,check=True)
    require(before==filehash(p),"executable changed: "+name)
    return {"path":p,"sha256":before,"version":r.stdout.decode("utf-8",errors="strict").strip()}

def preflight():
    require(sys.version_info[:2]>=(3,8),"Python 3.8+ required")
    py=str(Path(sys.executable).resolve())
    tools={name:tool(name) for name in ("git","openssl")}
    require(re.match(r"OpenSSL 3\.",tools["openssl"]["version"]),"OpenSSL 3.x required")
    # Exercise the required algorithm, not just the version string.
    openssl=tools["openssl"]["path"]
    with tempfile.TemporaryDirectory() as tmp:
        root=Path(tmp); key=root/"key.pem"; pub=root/"public.pem"
        msg=root/"message"; sig=root/"signature";msg.write_bytes(b"DIY-VER-010c preflight")
        for args in (["genpkey","-algorithm","ED25519","-out",key],
                     ["pkey","-in",key,"-pubout","-out",pub],
                     ["pkeyutl","-sign","-rawin","-inkey",key,"-in",msg,"-out",sig],
                     ["pkeyutl","-verify","-rawin","-pubin","-inkey",pub,"-in",msg,"-sigfile",sig]):
            subprocess.run([openssl,*map(str,args)],stdout=subprocess.PIPE,
                           stderr=subprocess.PIPE,timeout=30,check=True)
    require(filehash(openssl)==tools["openssl"]["sha256"],"OpenSSL changed during preflight")
    return {"status":"ENVIRONMENT_PREFLIGHT_PASS","python":{"path":py,"sha256":filehash(py),
            "version":sys.version},"tools":tools,"ed25519_roundtrip":True,
            "platform":sys.platform,"runtime_isolation_verified":False,
            "dependencies_fully_pinned":False,"acceptance":"PENDING","release_authority":False}

def main(argv):
    try:
        if len(argv)==4 and argv[1]=="applicability":
            result=applicability(review.read(argv[2]),argv[3])
        elif len(argv)==2 and argv[1]=="preflight":
            result=preflight()
        else:
            print("usage: profile.py applicability POLICY TRUSTED_SHA256 | preflight",file=sys.stderr)
            return 64
        print(json.dumps(result,sort_keys=True))
        return 2
    except (ValueError,OSError,TypeError,KeyError,RecursionError,subprocess.SubprocessError) as e:
        print("REJECT: "+str(e),file=sys.stderr)
        return 1

if __name__=="__main__":
    sys.exit(main(sys.argv))
