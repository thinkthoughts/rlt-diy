"""DIY-VER-020d: rerun the unchanged VER-020c N1 controls and VER-020b N2/F1 controls against the 020d routes.

Both harnesses are loaded by explicit file path. Only their targets change:
  * IMPL/IMPL_TREE -> the 020d implementation commit (both harnesses);
  * 020c N1 PINS gain the 020d evaluator and launcher commits;
  * 020c N1 case paths and expected diagnostics naming research/diy-ver-020c/ (launcher dependencies)
    become research/diy-ver-020d/, and the inventory-redirect setup edits the 020d inventory.
Cases, sentinels, calibrations and pass rules are the harnesses' own.

    boundary020d.py n1 REPO EXPECTED_COMMIT NEW_OUTPUT PACKAGE COMMITMENT D1_REG D1_EXEC
    boundary020d.py n2 REPO EXPECTED_COMMIT NEW_OUTPUT
"""
import sys
if __name__=="__main__" and not (sys.flags.isolated and sys.flags.no_site and sys.flags.dont_write_bytecode):
    print("REJECT: use -I -S -B",file=sys.stderr);sys.exit(1)
import importlib.util,json
from pathlib import Path
HERE=Path(__file__).resolve().parent;ROOT=HERE.parents[1]
IMPL="282029bad83de01652e306126f226dd62bf39f13";IMPL_TREE="c50dfb0beac48d6db3099a7875f3bf69acf04919"
NEW_PINS=("a7f59bb5952ed9bc0df432758e4f095de19f38cf","1aa2991e81623eb4b81a2c7f26a0700491de519f")
def load(name,rel):
    spec=importlib.util.spec_from_file_location(name,ROOT/rel);m=importlib.util.module_from_spec(spec);spec.loader.exec_module(m);return m
def retarget(x):
    if isinstance(x,str):return x.replace("research/diy-ver-020c/","research/diy-ver-020d/")
    if isinstance(x,tuple):return tuple(retarget(y) for y in x)
    return x
def n1(argv):
    m=load("ver020c_controls","research/diy-ver-020c/controls.py")
    m.IMPL=IMPL;m.IMPL_TREE=IMPL_TREE;m.PINS=tuple(m.PINS)+NEW_PINS
    m.CASES={k:retarget(v) for k,v in m.CASES.items()}
    original=m.setup
    def setup(spec,dest,work,sentinel):
        if spec is not None and spec[0]=="inventory":
            p=dest/"research/diy-ver-020d/inventory.json";x=json.loads(p.read_text())
            x["modules"]["separation"]["path"]="research/diy-ver-011a/separation.py";p.write_text(json.dumps(x,indent=2,sort_keys=True)+"\n")
            (dest/"research/diy-ver-011a/separation.py").write_bytes(m.body(dest,"stub",sentinel,"separation"));m.commit(dest,"control: inventory redirect")
            return {}
        return original(spec,dest,work,sentinel)
    m.setup=setup
    r=m.run(Path(argv[0]).resolve(),argv[1],*(Path(x).absolute() for x in argv[2:]))
    print(json.dumps(r,sort_keys=True));return 2 if r["status"]=="N1_BOUNDARY_CONTROLS_MATCH" else 1
def n2(argv):
    m=load("ver020b_controls","research/diy-ver-020b/controls.py")
    m.IMPL=IMPL;m.IMPL_TREE=IMPL_TREE
    r=m.run(Path(argv[0]).resolve(),argv[1],Path(argv[2]))
    print(json.dumps(r,sort_keys=True));return 2 if r["status"]=="N2_BOUNDARY_CONTROLS_MATCH" else 1
def main(argv):
    try:
        if len(argv)==9 and argv[1]=="n1":return n1(argv[2:])
        if len(argv)==5 and argv[1]=="n2":return n2(argv[2:])
        print("usage: boundary020d.py n1 REPO COMMIT OUT PKG CM D1_REG D1_EXEC | n2 REPO COMMIT OUT",file=sys.stderr);return 64
    except (ValueError,OSError,TypeError,KeyError) as e:
        print("REJECT: "+str(e),file=sys.stderr);return 1
if __name__=="__main__":sys.exit(main(sys.argv))
