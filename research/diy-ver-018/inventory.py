"""Register all original audit guards; check source correspondence before mutation runs."""
import hashlib,json,sys
from pathlib import Path
HERE=Path(__file__).resolve().parent
ROOT=HERE.parents[1]
sys.path.insert(0,str(ROOT/"research/diy-ver-015b"))
import isolate as iso
OLD="fb8910a334b1d4ef7da0202683def9a5f93e8ad3"
NEW="6dd15e8389f78c1a05494a841ac12da7b4edc00b"
OLD_PATHS={"research/diy-ver-012/integrate.py":30,"research/diy-ver-011a/axis_review.py":49,"research/diy-ver-011b/claim.py":19}
def need(ok,msg):
    if not ok:raise ValueError(msg)
def sha(raw):return hashlib.sha256(raw).hexdigest()
def validate(repo,rows):
    old=[]
    for p,count in OLD_PATHS.items():
        raw=iso.git(repo,"show",OLD+":"+p)
        found=[(p,i,l) for i,l in enumerate(raw.decode().splitlines(),1) if "require(" in l and not l.lstrip().startswith("def ")]
        need(len(found)==count,"historical population mismatch")
        old.extend(found)
    need(len(rows)==98 and [x["id"] for x in rows]==["M%03d"%i for i in range(1,99)],"inventory IDs")
    need([(x["original_path"],x["original_line"],x["original_source"]) for x in rows]==old,"original source mismatch")
    targets={}
    for x in rows:
        p=x["target_path"]
        if p not in targets:targets[p]=iso.git(repo,"show",NEW+":"+p)
        raw=targets[p];lines=raw.decode().splitlines(keepends=True);i=x["target_line"]-1
        need(lines[i].rstrip("\r\n")==x["target_source"],"target source mismatch")
        if x["correspondence"]=="EXACT_LINE":
            need(x["original_source"].strip()==x["target_source"].strip(),"line correspondence")
            need(x["mutation"]==x["target_source"].replace("require(","require(True or ",1),"mutation mismatch")
        else:
            need(x["correspondence"]=="MOVED_BYTE_PREDICATE" and x["original_line"]==189 and x["original_path"].endswith("/axis_review.py") and p.endswith("/evidence017a.py"),"migration identity")
            need(x["mutation"]==x["target_source"].replace("if hashlib","if False and hashlib",1),"migration mutation")
        lines[i]=x["mutation"]+lines[i][len(x["target_source"]):]
        changed="".join(lines).encode()
        need(changed!=raw,"unchanged mutation")
        compile(changed,p,"exec")
    need(len({(x["target_path"],x["target_line"]) for x in rows})==98,"duplicate target")
    return {"status":"ORIGINAL_MUTATION_INVENTORY_MATCH","original_mutations":98,"exact_line":sum(x["correspondence"]=="EXACT_LINE" for x in rows),"moved":sum(x["correspondence"]=="MOVED_BYTE_PREDICATE" for x in rows),"source_sha256":{p:sha(b) for p,b in targets.items()},"acceptance":"PENDING","release_authority":False}
def main():
    if len(sys.argv)!=3:return 64
    try:
        repo=Path(sys.argv[1]).resolve();pin=sys.argv[2];before=iso.checkout(repo,pin)
        raw=(HERE/"inventory.json").read_bytes()
        result=validate(repo,json.loads(raw))
        need(before==iso.checkout(repo,pin),"checkout changed")
        print(json.dumps(dict(result,inventory_sha256=sha(raw)),sort_keys=True));return 2
    except (ValueError,OSError,KeyError,TypeError,SyntaxError) as e:
        print("REJECT: "+str(e),file=sys.stderr);return 1
if __name__=="__main__":sys.exit(main())
