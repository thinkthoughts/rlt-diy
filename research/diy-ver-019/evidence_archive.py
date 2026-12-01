"""Package pinned VPS evidence; verify raw records and referenced logs, not execution authenticity."""
import sys
if not (sys.flags.isolated and sys.flags.no_site and sys.flags.dont_write_bytecode):
    sys.exit("REJECT: use -I -S -B")
import hashlib,json,os,tarfile,tempfile,subprocess
from pathlib import Path
HERE=Path(__file__).resolve().parent
ROOT=HERE.parents[1]
CANDIDATE="41caeb93c627b9fda8eb1660f1fe528e193961ec"
TREE="c59c7f94bb602766d7453916e737b9d2f9bc31b9"
SOURCES={
"baseline":("diy-ver018e-components","components.json","c5374a710fdf6d76fef70d52569fb7ddafef3965e13b7be1ccf7f80b11164db4"),
"cli":("diy-ver018d-full2","mutation.json","aeb5d19a2a961467147a313b07af37aea5fd34c714d7051ae519bbefeccf9ca2"),
"cumulative":("diy-ver018f-cumulative","mutation.json","0ce779f83541aef591d4e485607839acae5085632ccfc8d41a178a5c430682e5"),
"s1":("diy-ver018f1-s1","mutation.json","b1b5cb1b6263ce394b3749ce097a8a223b8eda591dee7c6aae6b3343dc4e6e0b"),
"final":("diy-ver018f1-cumulative","mutation.json","770baf03a230a516d746a025ab011d91b28ba3563349e464f7732633e5b0808d")}
def need(ok,msg):
    if not ok:raise ValueError(msg)
def sha(b):return hashlib.sha256(b).hexdigest()
def read(p):
    need(p.is_file() and not p.is_symlink() and not any(q.is_symlink() for q in p.parents),"nonregular evidence: "+str(p))
    return p.read_bytes()
def check(p,d):
    b=read(p);need(sha(b)==d,"digest mismatch: "+str(p));return b
def safe(s):
    need(isinstance(s,str) and s not in ("",".","..") and "/" not in s and "\\" not in s,"unsafe label")
    return s
def logs(folder,row,label):
    for ext in ("stdout","stderr"):check(folder/(safe(label)+"."+ext),row[ext+"_sha256"])
def verify_record(folder,kind):
    selected=set()
    def bound(p,d):
        raw=check(p,d)
        need(not any(b"-----BEGIN "+tag in raw for tag in (b"PRIVATE KEY-----",b"ENCRYPTED PRIVATE KEY-----",b"RSA PRIVATE KEY-----",b"EC PRIVATE KEY-----",b"OPENSSH PRIVATE KEY-----",b"DSA PRIVATE KEY-----")),"private key marker in record-bound file: "+str(p))
        selected.add(p.relative_to(folder).as_posix());return raw
    def bound_logs(p,row,label):
        for ext in ("stdout","stderr"):bound(p/(safe(label)+"."+ext),row[ext+"_sha256"])
    _,name,d=SOURCES[kind];r=json.loads(bound(folder/name,d))
    need(r["acceptance"]=="PENDING" and r["release_authority"] is False,"authority")
    if kind=="baseline":
        for s,x in r["suites"].items():bound_logs(folder,x,s)
        return selected
    for label,runs in [("baseline",r["baseline"])]+[(x["id"],x["runs"]) for x in r["mutations"]]:
        for x in runs:
            if kind=="cli":
                p=folder/safe(label)/safe(x["stage"])
                bound(p/"adapter.py",x["adapter_sha256"]);bound_logs(p,x,"adapter")
                c=p/"controls";row=json.loads(bound(c/"controls.json",x["controls_sha256"]))
                for case in row["cases"]:bound_logs(c,case,case["case"])
            else:bound_logs(folder/safe(label),x,x["suite"])
    if kind=="final":
        need(r["component_counts"]=={"DETECTED":98,"SURVIVED":0,"INCONCLUSIVE":0} and r["executed_tests"]==13365,"final result")
    return selected
def snapshot(folder):
    need(folder.is_dir() and not folder.is_symlink(),"missing directory: "+str(folder))
    result={}
    for p in sorted(folder.rglob("*")):
        need(not p.is_symlink(),"symlink: "+str(p))
        if p.is_dir():continue
        need(p.is_file(),"special file: "+str(p))
        need(p.suffix not in (".key",".pem"),"unexpected key material: "+str(p))
        result[p.relative_to(folder).as_posix()]=sha(read(p))
    return result
def validate(root):
    result={}
    for k in SOURCES:
        expected=verify_record(root/k,k)
        result[k]=snapshot(root/k)
        need(set(result[k])==expected,"unexpected or missing record-bound file")
    return result
def dump(x):return (json.dumps(x,sort_keys=True,indent=2)+"\n").encode()
def pack(src,out):
    need(out.is_absolute() and not out.exists() and not out.is_symlink() and ROOT not in (out,*out.parents),"fresh external output required")
    need(not any(k.startswith(("PYTHON","GIT_","LD_","DYLD_")) for k in os.environ),"unsafe environment")
    def git(*args):
        return subprocess.check_output(["/usr/bin/git","--no-replace-objects","-C",str(ROOT),*args],env={"PATH":"/usr/bin:/bin","GIT_CONFIG_NOSYSTEM":"1","GIT_CONFIG_GLOBAL":"/dev/null"}).decode().strip()
    need(git("rev-parse",CANDIDATE+"^{tree}")==TREE,"candidate identity")
    need(not git("status","--porcelain=v1","--untracked-files=all","--ignored"),"dirty checkout")
    need(all(x.startswith("H ") for x in git("ls-files","-v").splitlines()),"flagged index")
    with tempfile.TemporaryDirectory(prefix="diy019a-") as tmp:
        root=Path(tmp)
        for k,(dirname,_,_) in SOURCES.items():
            original=src/dirname;selected=verify_record(original,k)
            before={n:sha(read(original/n)) for n in sorted(selected)}
            for n,d in before.items():
                p=root/k/n;p.parent.mkdir(parents=True,exist_ok=True);p.write_bytes(check(original/n,d))
            need(selected==verify_record(original,k) and before=={n:sha(read(original/n)) for n in selected},"source changed")
        inventory=validate(root)
        index=dict(schema_version=2,scope="RECORD_BOUND_FILES_ONLY",candidate_commit=CANDIDATE,candidate_tree=TREE,files=inventory,acceptance="PENDING",release_authority=False,historical_execution_authenticity_verified=False)
        (root/"inventory.json").write_bytes(dump(index))
        with os.fdopen(os.open(out,os.O_WRONLY|os.O_CREAT|os.O_EXCL,0o600),"wb") as f:
            with tarfile.open(fileobj=f,mode="w:gz") as t:
                for p in sorted(root.rglob("*")):
                    if p.is_file():t.add(p,arcname=p.relative_to(root).as_posix(),recursive=False)
    print(json.dumps(dict(status="EVIDENCE_ARCHIVE_CREATED",archive_sha256=sha(read(out)),inventory_sha256=sha(dump(index)),files=sum(map(len,inventory.values())),acceptance="PENDING",release_authority=False),sort_keys=True))
def verify(archive,expected):
    need(sha(read(archive))==expected,"archive digest mismatch")
    with tempfile.TemporaryDirectory(prefix="diy019v-") as tmp:
        root=Path(tmp);seen=set()
        with tarfile.open(archive,"r:gz") as t:
            for m in t:
                parts=m.name.split("/")
                need(m.isfile() and all(safe(s) for s in parts) and m.name not in seen,"unsafe archive member")
                need(parts[0] in SOURCES or m.name=="inventory.json","unexpected member")
                seen.add(m.name);p=root.joinpath(*parts);p.parent.mkdir(parents=True,exist_ok=True)
                with p.open("xb") as f:f.write(t.extractfile(m).read())
        index=json.loads(read(root/"inventory.json"))
        need(index["schema_version"]==2 and index["scope"]=="RECORD_BOUND_FILES_ONLY","archive scope")
        need(index["candidate_commit"]==CANDIDATE and index["candidate_tree"]==TREE and index["acceptance"]=="PENDING" and index["release_authority"] is False and index["historical_execution_authenticity_verified"] is False,"index identity")
        need(index["files"]==validate(root),"archive inventory mismatch")
        need(seen=={"inventory.json"}|{k+"/"+n for k,rows in index["files"].items() for n in rows},"member inventory")
        print(json.dumps(dict(status="EVIDENCE_ARCHIVE_INTEGRITY_MATCH",archive_sha256=expected,files=len(seen)-1,acceptance="PENDING",release_authority=False),sort_keys=True))
def main():
    try:
        need(len(sys.argv)==4,"usage: evidence_archive.py pack SOURCE_PARENT ARCHIVE | verify ARCHIVE SHA256")
        if sys.argv[1]=="pack":pack(Path(sys.argv[2]).absolute(),Path(sys.argv[3]).absolute())
        elif sys.argv[1]=="verify":verify(Path(sys.argv[2]).absolute(),sys.argv[3])
        else:raise ValueError("unknown action")
        return 2
    except (ValueError,OSError,KeyError,TypeError,tarfile.TarError,subprocess.SubprocessError) as e:
        print("REJECT: "+str(e),file=sys.stderr);return 1
if __name__=="__main__":sys.exit(main())
