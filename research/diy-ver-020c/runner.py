"""DIY-VER-020c pinned-module runner for the current 017e evaluators.

Invoked only by current.py:  python3 -I -S -B runner.py MANIFEST RECORD -- EVALUATOR_ARGS...

Before any evaluator byte runs, every approved module file is read once, checked against its
SHA-256 and held in memory. The import system is replaced: approved names resolve only to those
in-memory bytes (compiled directly, never from __pycache__); every other top-level name resolves
only from the interpreter's own standard-library path captured at start-up. sys.path edits made by
the evaluators therefore cannot select a module. After the evaluator returns, every entry in
sys.modules must correspond to an approved module or the standard library, otherwise exit 70.
The evaluator's stdout and stderr pass through unchanged; this runner writes only RECORD.
"""
import sys
if __name__=="__main__" and not (sys.flags.isolated and sys.flags.no_site and sys.flags.dont_write_bytecode):
    print("REJECT: invoke with python3 -I -S -B",file=sys.stderr);sys.exit(1)
import builtins,hashlib,json,os,types
import importlib.machinery as machinery
import importlib.util as iutil

VIOLATION=70
# Captured before any evaluator code: in -I -S mode these are standard-library locations only.
STDLIB_PATH=tuple(p for p in sys.path if p)
STDLIB_ROOTS=tuple(os.path.realpath(p) for p in STDLIB_PATH)

class Violation(Exception):pass

def need(ok,msg):
    if not ok:raise Violation(msg)

def sha(b):return hashlib.sha256(b).hexdigest()

def under_stdlib(origin):
    if type(origin) is not str or not os.path.isabs(origin):return False
    real=os.path.realpath(origin)
    return any(real==r or real.startswith(r+os.sep) for r in STDLIB_ROOTS)

class PinnedLoader:
    def __init__(self,name,path,raw):self.name,self.path,self.raw=name,path,raw
    def create_module(self,spec):return None
    def exec_module(self,module):
        module.__file__=self.path
        exec(compile(self.raw,self.path,"exec",dont_inherit=True),module.__dict__)

class PinnedFinder:
    """Approved names from verified bytes; everything else from the standard library or nowhere.

    A name that the evaluator's own (modified) sys.path would resolve to a file outside the approved
    set and outside the standard library is refused and recorded as a violation. A name that exists
    nowhere is reported absent, exactly as the default import system would (stdlib probes such as
    nt or msvcrt). Where the default path would have chosen a different file for an approved or
    standard-library name, the ignored file is recorded as evidence.
    """
    def __init__(self,modules):
        self.modules=modules
        self.refused=[];self.absent=[];self.shadows_ignored=[]
    def default(self,name,path):
        try:spec=machinery.PathFinder.find_spec(name,list(sys.path) if path is None else path)
        except (ImportError,ValueError):return None
        return None if spec is None else (spec.origin or "namespace:"+name)
    def find_spec(self,name,path=None,target=None):
        if name in self.modules:
            p,raw=self.modules[name]
            d=self.default(name,None)
            if d is not None and os.path.realpath(d)!=os.path.realpath(p):self.shadows_ignored.append({"name":name,"ignored":d})
            return iutil.spec_from_loader(name,PinnedLoader(name,p,raw),origin=p)
        top=name.partition(".")[0]
        if top in self.modules:
            self.refused.append(name);raise ModuleNotFoundError("submodule of approved module refused: "+name,name=name)
        spec=machinery.PathFinder.find_spec(name,list(STDLIB_PATH) if path is None else path)
        if spec is not None and spec.origin is not None and under_stdlib(spec.origin):
            d=self.default(name,path)
            if d is not None and not under_stdlib(d):self.shadows_ignored.append({"name":name,"ignored":d})
            return spec
        d=self.default(name,path)
        if d is None and spec is None:
            self.absent.append(name)
            raise ModuleNotFoundError("No module named "+repr(name),name=name)
        self.refused.append(name)
        raise ModuleNotFoundError("module outside approved inventory: "+name,name=name)

def load_manifest(path):
    def pairs(xs):
        d={}
        for k,v in xs:
            need(k not in d,"duplicate manifest key");d[k]=v
        return d
    with open(path,"rb") as f:m=json.loads(f.read(),object_pairs_hook=pairs)
    need(type(m) is dict and set(m)=={"route","main","modules"},"manifest schema")
    def entry(e):
        need(type(e) is dict and set(e)=={"name","path","sha256"},"manifest entry")
        p=e["path"];need(type(p) is str and os.path.isabs(p),"manifest path")
        need(not os.path.islink(p) and os.path.isfile(p),"nonregular module file: "+e["name"])
        with open(p,"rb") as f:raw=f.read()
        need(sha(raw)==e["sha256"],"module identity mismatch: "+e["name"])
        return e["name"],p,raw
    main=entry(m["main"])
    need(type(m["modules"]) is list,"manifest modules")
    mods={}
    for e in m["modules"]:
        n,p,raw=entry(e);need(n not in mods and n!=main[0],"duplicate module name");mods[n]=(p,raw)
    return m["route"],main,mods

def correspondence(finder,main):
    loaded={};outside=[]
    for n,mod in sorted(sys.modules.items()):
        if n=="__main__":
            ok=getattr(mod,"__file__",None)==main[1];loaded[n]={"name":main[0],"path":main[1],"sha256":sha(main[2])}
            if not ok:outside.append(n)
            continue
        spec=getattr(mod,"__spec__",None);loader=getattr(spec,"loader",None)
        if n in finder.modules:
            p,raw=finder.modules[n]
            if isinstance(loader,PinnedLoader) and loader.path==p and getattr(mod,"__file__",None)==p:
                loaded[n]={"path":p,"sha256":sha(raw)}
            else:outside.append(n)
            continue
        origin=getattr(spec,"origin",None)
        if n in sys.builtin_module_names or origin in ("built-in","frozen") or under_stdlib(origin):continue
        # Aliases such as os.path refer to standard-library module objects.
        if under_stdlib(getattr(mod,"__file__",None)):continue
        outside.append(n)
    return loaded,outside

def run(manifest,record,args):
    route,main,mods=load_manifest(manifest)
    finder=PinnedFinder(mods)
    # Replace the import system before any evaluator byte executes.
    sys.meta_path[:]=[machinery.BuiltinImporter,machinery.FrozenImporter,finder]
    sys.path_importer_cache.clear()
    module=types.ModuleType("__main__");module.__file__=main[1];module.__builtins__=builtins
    module.__spec__=None
    sys.modules["__main__"]=module
    sys.argv=[main[1],*args]
    code=None;error=None
    try:
        exec(compile(main[2],main[1],"exec",dont_inherit=True),module.__dict__)
        code=0
    except SystemExit as e:
        code=e.code if type(e.code) is int else (0 if e.code is None else 1)
    except BaseException as e:  # import refusals and evaluator crashes are recorded, never reinterpreted
        error=type(e).__name__+": "+str(e)
    try:sys.stdout.flush();sys.stderr.flush()
    except Exception:pass
    loaded,outside=correspondence(finder,main)
    ok=error is None and not outside and not finder.refused
    rec={"schema_version":1,"kind":"pinned_module_correspondence","route":route,
         "status":"PINNED_MODULE_CORRESPONDENCE" if ok else "MODULE_CORRESPONDENCE_VIOLATION",
         "main":{"name":main[0],"path":main[1],"sha256":sha(main[2])},
         "approved_modules":sorted(mods),"loaded_modules":loaded,"outside_modules":outside,
         "refused_imports":finder.refused,"absent_imports":sorted(set(finder.absent)),
         "shadows_ignored":finder.shadows_ignored,"error":error,"evaluator_exit":code,
         "stdlib_path":list(STDLIB_PATH),"python":sys.version,"flags":repr(sys.flags)}
    with open(record,"xb") as f:f.write((json.dumps(rec,sort_keys=True,indent=2)+"\n").encode())
    return code if ok else VIOLATION

def main(argv):
    if len(argv)<4 or argv[3]!="--":
        print("usage: runner.py MANIFEST RECORD -- ARGS...",file=sys.stderr);return 64
    try:return run(argv[1],argv[2],argv[4:])
    except (Violation,OSError,ValueError) as e:
        print("RUNNER_REJECT: "+str(e),file=sys.stderr);return VIOLATION

if __name__=="__main__":
    code=main(list(sys.argv))
    try:sys.stdout.flush();sys.stderr.flush()
    except Exception:pass
    os._exit(code)
