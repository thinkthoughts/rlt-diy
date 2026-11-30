"""Complete AST correspondence for the original 98 mutation identities."""
import sys
if __name__=="__main__" and not (sys.flags.isolated and sys.flags.no_site and sys.flags.dont_write_bytecode):
    print("REJECT: use -I -S -B",file=sys.stderr);sys.exit(1)
import ast,json,copy
from pathlib import Path
HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
import inventory as inv
def dump(node):return ast.dump(node,include_attributes=False)
def require_at(tree,line):
    nodes=[n for n in ast.walk(tree) if isinstance(n,ast.Call) and isinstance(n.func,ast.Name) and n.func.id=="require" and n.lineno==line]
    inv.need(len(nodes)==1 and len(nodes[0].args)==2 and not nodes[0].keywords,"guard AST inventory")
    return nodes[0]
def decision_constant(tree):
    matches=[n.value for n in tree.body if isinstance(n,ast.Assign) and any(isinstance(t,ast.Name) and t.id=="REVIEW" for t in n.targets)]
    inv.need(len(matches)==1 and ast.literal_eval(matches[0])==("PASS","FAIL","PENDING"),"review constant mismatch")
    return matches[0]
class InlineReview(ast.NodeTransformer):
    def __init__(self,value):self.value=value;self.count=0
    def visit_Attribute(self,node):
        if isinstance(node.value,ast.Name) and node.value.id=="vocabulary" and node.attr=="REVIEW":
            self.count+=1;return copy.deepcopy(self.value)
        return self.generic_visit(node)
def moved(old,new,line):
    expected=ast.parse('require(review.digest(read(h+".evidence"))==h,"evidence bytes mismatch")').body[0].value
    inv.need(dump(old)==dump(expected),"original moved predicate mismatch")
    nodes=[n for n in ast.walk(new) if isinstance(n,ast.If) and n.lineno==line]
    inv.need(len(nodes)==1,"moved predicate AST inventory")
    expected_if=ast.parse('if hashlib.sha256(raw).hexdigest()!=h:raise ValueError("policy evidence bytes mismatch: "+h)').body[0]
    inv.need(dump(nodes[0])==dump(expected_if),"moved predicate mismatch")
    # Check local dataflow context, without claiming whole-program equivalence.
    reads=[n for n in ast.walk(new) if isinstance(n,ast.Assign) and dump(n)==dump(ast.parse('raw=read(h+".evidence")').body[0])]
    inv.need(len(reads)==1 and reads[0].lineno<line,"moved read correspondence")
    return nodes[0]
def schema_guarded(old,new,tree):
    # Locate the exact enclosing statement list, and require both immediate predecessors.
    matches=[]
    for n in ast.walk(tree):
        for _,seq in ast.iter_fields(n):
            if not isinstance(seq,list):continue
            for i,stmt in enumerate(seq):
                if isinstance(stmt,ast.Expr) and stmt.value is new:
                    matches.append(seq[max(0,i-2):i])
    expected=ast.parse('require(type(x.get("baseline")) is dict,"S1 baseline schema")\nrequire(type(x.get("candidate")) is dict,"S1 candidate schema")').body
    inv.need(len(matches)==1 and [dump(n) for n in matches[0]]==[dump(n) for n in expected],"S1 preceding schema guards mismatch")
    class Normalize(ast.NodeTransformer):
        def __init__(self):self.keys=[]
        def visit_Subscript(self,node):
            if isinstance(node.value,ast.Name) and node.value.id=="x" and isinstance(node.slice,ast.Constant) and node.slice.value in ("baseline","candidate"):
                self.keys.append(node.slice.value)
                return ast.Call(func=ast.Attribute(value=ast.Name(id="x",ctx=ast.Load()),attr="get",ctx=ast.Load()),args=[copy.deepcopy(node.slice),ast.Dict(keys=[],values=[])],keywords=[])
            return self.generic_visit(node)
    normal=Normalize()
    normalized=normal.visit(copy.deepcopy(new))
    inv.need(sorted(normal.keys)==["baseline","candidate"] and dump(old)==dump(normalized),"S1 normalized predicate mismatch")
def compare(repo,rows):
    inv.validate(repo,rows)
    cache={}
    def tree(pin,path):
        key=(pin,path)
        if key not in cache:cache[key]=ast.parse(inv.iso.git(repo,"show",pin+":"+path).decode())
        return cache[key]
    const=decision_constant(tree(inv.NEW,"research/diy-ver-017e/vocabulary017d.py"))
    result=[]
    for x in rows:
        old=require_at(tree(inv.OLD,x["original_path"]),x["original_line"])
        current=tree(inv.NEW,x["target_path"])
        if x["correspondence"]=="MOVED_BYTE_PREDICATE":
            new=moved(old,current,x["target_line"]);status="RELOCATED_STRUCTURAL_MATCH"
        else:
            new=require_at(current,x["target_line"])
            if dump(old)==dump(new):status="EXACT_AST"
            elif x["id"]=="M053":
                normal=InlineReview(const);normalized=normal.visit(copy.deepcopy(new))
                inv.need(normal.count==1 and dump(old)==dump(normalized),"normalized decision predicate mismatch")
                status="CONSTANT_NORMALIZED_AST"
            elif x["id"]=="M091":
                schema_guarded(old,new,current);status="SCHEMA_GUARDED_AST"
            else:status="CHANGED_AST_REVIEW_REQUIRED"
        result.append(dict(id=x["id"],status=status,original_ast=dump(old),target_ast=dump(new)))
    counts={s:sum(x["status"]==s for x in result) for s in ("EXACT_AST","CONSTANT_NORMALIZED_AST","RELOCATED_STRUCTURAL_MATCH","SCHEMA_GUARDED_AST","CHANGED_AST_REVIEW_REQUIRED")}
    return dict(schema_version=1,status="PREDICATE_CORRESPONDENCE_MATCH" if not counts["CHANGED_AST_REVIEW_REQUIRED"] else "PREDICATE_REVIEW_REQUIRED",counts=counts,original_mutations=len(result),rows=result,semantic_equivalence_verified=False,acceptance="PENDING",release_authority=False)
def main():
    if len(sys.argv)!=4:return 64
    try:
        repo=Path(sys.argv[1]).resolve();pin=sys.argv[2];out=Path(sys.argv[3]).absolute()
        before=inv.iso.checkout(repo,pin)
        inv.need(not out.exists() and not out.is_symlink() and repo not in out.resolve().parents,"invalid output")
        raw=(HERE/"inventory.json").read_bytes();result=compare(repo,json.loads(raw))
        inv.need(before==inv.iso.checkout(repo,pin),"checkout changed")
        result.update(checkout=pin,inventory_sha256=inv.sha(raw))
        data=(json.dumps(result,sort_keys=True,indent=2)+"\n").encode()
        with out.open("xb") as f:f.write(data)
        print(json.dumps({k:result[k] for k in ("status","counts","original_mutations","semantic_equivalence_verified","acceptance","release_authority")}|{"record_sha256":inv.sha(data)},sort_keys=True))
        return 2 if result["status"]=="PREDICATE_CORRESPONDENCE_MATCH" else 1
    except (ValueError,OSError,KeyError,TypeError,SyntaxError) as e:
        print("REJECT: "+str(e),file=sys.stderr);return 1
if __name__=="__main__":sys.exit(main())
