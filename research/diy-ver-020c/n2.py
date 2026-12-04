"""DIY-VER-020c: rerun the unchanged VER-020b N2 and 015i F1 CLI controls against the 020c entrypoint.

Loads research/diy-ver-020b/controls.py by explicit file path and changes only its implementation
target (IMPL, IMPL_TREE) to the 020c implementation commit. Cases, expected diagnostics, sentinel
rules and the d0f7b6b baseline calibration are the 020b harness's own.

    n2.py REPO EXPECTED_COMMIT NEW_OUTPUT
"""
import sys
if __name__=="__main__" and not (sys.flags.isolated and sys.flags.no_site and sys.flags.dont_write_bytecode):
    print("REJECT: use -I -S -B",file=sys.stderr);sys.exit(1)
import importlib.util,json
from pathlib import Path
HERE=Path(__file__).resolve().parent;ROOT=HERE.parents[1]
IMPL="aaf8439cccca509db9384189966ead816a1fa42c"
IMPL_TREE="e9071d7d6357cffa7d3978cb287c8421ce5e5be1"
def main(argv):
    if len(argv)!=4:print("usage: n2.py REPO EXPECTED_COMMIT NEW_OUTPUT",file=sys.stderr);return 64
    spec=importlib.util.spec_from_file_location("ver020b_controls",ROOT/"research/diy-ver-020b/controls.py")
    m=importlib.util.module_from_spec(spec);spec.loader.exec_module(m)
    m.IMPL=IMPL;m.IMPL_TREE=IMPL_TREE
    try:
        r=m.run(Path(argv[1]).resolve(),argv[2],Path(argv[3]))
        print(json.dumps(r,sort_keys=True));return 2 if r["status"]=="N2_BOUNDARY_CONTROLS_MATCH" else 1
    except (ValueError,OSError,TypeError,KeyError,m.subprocess.SubprocessError) as e:
        print("REJECT: "+str(e),file=sys.stderr);return 1
if __name__=="__main__":sys.exit(main(sys.argv))
