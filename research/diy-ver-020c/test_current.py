"""DIY-VER-020c unit tests: pinned-module runner, launcher classification, inventory and entrypoint routes."""
import hashlib,importlib.util,json,subprocess,sys,tempfile,unittest
from pathlib import Path
HERE=Path(__file__).resolve().parent;ROOT=HERE.parents[1]
def load(name,path):
    spec=importlib.util.spec_from_file_location(name,path);m=importlib.util.module_from_spec(spec);spec.loader.exec_module(m);return m
v=load("supported_verify",ROOT/"scripts/verify.py")
c=load("current_launcher",HERE/"current.py")
INV=c.load_inventory((HERE/"inventory.json").read_bytes())
def sha(b):return hashlib.sha256(b).hexdigest()
def git(*a):return subprocess.run(["/usr/bin/git","-C",str(ROOT),*a],check=True,capture_output=True).stdout

class Runner(unittest.TestCase):
    """Real child processes: python3 -I -S -B runner.py with synthetic evaluators."""
    def setUp(self):
        t=tempfile.TemporaryDirectory();self.addCleanup(t.cleanup);self.t=Path(t.name).resolve()
        self.pinned=self.t/"pinned";self.pinned.mkdir();self.shadow=self.t/"shadow";self.shadow.mkdir()
        self.sentinel=self.t/"sentinel"
    def mod(self,d,name,body):p=d/(name+".py");p.write_text(body);return p
    def manifest(self,main,mods,tamper=None):
        def e(p):
            n=p.stem;h=sha(p.read_bytes())
            return {"name":n,"path":str(p),"sha256":("0"*64 if tamper==n else h)}
        m={"route":"test","main":e(main),"modules":[e(p) for p in mods]}
        mp=self.t/"manifest.json";mp.write_text(json.dumps(m));return mp
    def run_runner(self,main,mods,tamper=None):
        rec=self.t/"record.json"
        p=subprocess.run([sys.executable,"-I","-S","-B",str(HERE/"runner.py"),str(self.manifest(main,mods,tamper)),str(rec),"--","x"],
                         cwd=self.pinned,env={"PATH":"/usr/bin:/bin","LANG":"C.UTF-8"},capture_output=True,timeout=60)
        r=json.loads(rec.read_text()) if rec.exists() else None
        return p,r
    def shadow_body(self,name):
        return "open(%r,'a').write(%r)\ndef check(*a,**k):return 'SHADOW'\n"%(str(self.sentinel),name)
    def test_sys_path_shadow_of_approved_module_ignored(self):
        sep=self.mod(self.pinned,"separation","def check(*a,**k):return 'PINNED'\n")
        self.mod(self.shadow,"separation",self.shadow_body("separation"))
        main=self.mod(self.pinned,"evaluator","import sys\nsys.path.insert(0,%r)\nfrom separation import check\nprint(check())\nsys.exit(3)\n"%str(self.shadow))
        p,r=self.run_runner(main,[sep])
        self.assertEqual(p.returncode,3,p.stderr);self.assertEqual(p.stdout.strip(),b"PINNED")
        self.assertFalse(self.sentinel.exists())
        self.assertEqual(r["status"],"PINNED_MODULE_CORRESPONDENCE")
        self.assertEqual([x["name"] for x in r["shadows_ignored"]],["separation"])
    def test_unapproved_module_on_sys_path_refused(self):
        self.mod(self.shadow,"extra",self.shadow_body("extra"))
        main=self.mod(self.pinned,"evaluator","import sys\nsys.path.insert(0,%r)\ntry:\n import extra\nexcept ImportError:\n pass\nsys.exit(2)\n"%str(self.shadow))
        p,r=self.run_runner(main,[])
        self.assertEqual(p.returncode,70);self.assertFalse(self.sentinel.exists())
        self.assertEqual(r["status"],"MODULE_CORRESPONDENCE_VIOLATION");self.assertEqual(r["refused_imports"],["extra"])
    def test_stdlib_name_shadow_ignored(self):
        self.mod(self.shadow,"fractions",self.shadow_body("fractions"))
        main=self.mod(self.pinned,"evaluator","import sys\nsys.path.insert(0,%r)\nimport fractions\nprint(fractions.Fraction(1,2))\nsys.exit(2)\n"%str(self.shadow))
        p,r=self.run_runner(main,[])
        self.assertEqual(p.returncode,2,p.stderr);self.assertEqual(p.stdout.strip(),b"1/2");self.assertFalse(self.sentinel.exists())
        self.assertIn("fractions",[x["name"] for x in r["shadows_ignored"]])
    def test_module_identity_mismatch_before_execution(self):
        sep=self.mod(self.pinned,"separation","open(%r,'a').write('ran')\n"%str(self.sentinel))
        main=self.mod(self.pinned,"evaluator","import separation\n")
        p,r=self.run_runner(main,[sep],tamper="separation")
        self.assertEqual(p.returncode,70);self.assertIn(b"module identity mismatch: separation",p.stderr)
        self.assertFalse(self.sentinel.exists());self.assertIsNone(r)
    def test_main_identity_mismatch(self):
        main=self.mod(self.pinned,"evaluator","open(%r,'a').write('ran')\n"%str(self.sentinel))
        p,r=self.run_runner(main,[],tamper="evaluator")
        self.assertEqual(p.returncode,70);self.assertFalse(self.sentinel.exists())
    def test_pycache_ignored(self):
        sep=self.mod(self.pinned,"separation","VALUE='source'\n")
        evil=self.t/"evil.py";evil.write_text("VALUE='bytecode'\n")
        import py_compile,importlib.util as u
        target=Path(u.cache_from_source(str(sep)));target.parent.mkdir(exist_ok=True)
        py_compile.compile(str(evil),cfile=str(target),dfile=str(sep),invalidation_mode=py_compile.PycInvalidationMode.UNCHECKED_HASH)
        main=self.mod(self.pinned,"evaluator","import separation\nprint(separation.VALUE)\n")
        p,r=self.run_runner(main,[sep])
        self.assertEqual(p.returncode,0,p.stderr);self.assertEqual(p.stdout.strip(),b"source")
    def test_submodule_of_approved_never_loads(self):
        # Python rejects a submodule of a plain module before any finder runs; a planted file never loads.
        sep=self.mod(self.pinned,"separation","");(self.pinned/"separation").mkdir()
        self.mod(self.pinned/"separation","inner",self.shadow_body("inner"))
        main=self.mod(self.pinned,"evaluator","try:\n import separation.inner\nexcept ImportError:\n pass\n")
        p,r=self.run_runner(main,[sep])
        self.assertEqual(p.returncode,0,p.stderr);self.assertFalse(self.sentinel.exists())
        self.assertNotIn("separation.inner",r["loaded_modules"]);self.assertEqual(r["status"],"PINNED_MODULE_CORRESPONDENCE")
    def test_absent_platform_module_not_violation(self):
        main=self.mod(self.pinned,"evaluator","try:\n import nt_absent_probe\nexcept ImportError:\n pass\nimport sys\nsys.exit(2)\n")
        p,r=self.run_runner(main,[])
        self.assertEqual(p.returncode,2);self.assertEqual(r["absent_imports"],["nt_absent_probe"])
    def test_crash_is_violation_not_decision(self):
        main=self.mod(self.pinned,"evaluator","raise RuntimeError('boom')\n")
        p,r=self.run_runner(main,[])
        self.assertEqual(p.returncode,70);self.assertTrue(r["error"].startswith("RuntimeError"))
    def test_exit_codes_pass_through(self):
        for code in (0,1,2,3):
            with self.subTest(code=code):
                main=self.mod(self.pinned,"evaluator","import sys\nsys.exit(%d)\n"%code)
                rec=self.t/"record.json"
                if rec.exists():rec.unlink()
                p,r=self.run_runner(main,[])
                self.assertEqual(p.returncode,code);self.assertEqual(r["evaluator_exit"],code)
    def test_requires_isolated_flags(self):
        p=subprocess.run([sys.executable,str(HERE/"runner.py")],capture_output=True)
        self.assertEqual(p.returncode,1);self.assertIn(b"-I -S -B",p.stderr)

def result(action,status,code,**kw):
    nested={"status":status,"acceptance":"PENDING","release_authority":False,"human_independence_verified":False,
            "axis_vocabulary":{"software_execution":{"reported_evidence_status":"REPORTED_PASS","semantic_status_verified":False}},
            "reviewer_credential_assessment":{"distinct_human_reviewers_verified":False,"human_independence_verified":False,
            "independent_judgment_verified":False,"independent_acceptance_verified":False}}
    if action=="axis":r=nested
    else:
        r={"status":"BLOCKED_REPORTED_FAILURE" if code==3 else "INTEGRATED_RESEARCH_REPRODUCTION_MATCH","reviews":nested,
           "acceptance":"PENDING","release_authority":False,"human_independence_verified":False,
           "fresh_execution":{"checkout":{"commit":INV["evaluator_commit"],"tree":INV["evaluator_tree"]},
                              "runner_sha256":INV["modules"]["claim017b"]["sha256"],"acceptance":"PENDING","release_authority":False}}
    r.update(kw);return r

class Classify(unittest.TestCase):
    def cl(self,action,rc,r=None,stderr=b""):
        return c.classify(action,rc,b"" if r is None else (json.dumps(r)+"\n").encode(),stderr,INV)
    def test_four_decisions(self):
        for action in ("axis","integrated"):
            for status,code,d in (("REQUIRED_KEY_QUORUMS_RESOLVED",0,"RESOLVED"),("PENDING_REQUIRED_QUORUMS",2,"PENDING"),("BLOCKED_REPORTED_FAILURE",3,"BLOCKED")):
                with self.subTest(action=action,d=d):self.assertEqual(self.cl(action,code,result(action,status,code))[0],d)
            self.assertEqual(self.cl(action,1,stderr=b"REJECT: operator key absent from author keys\n")[:2],("REJECTED","operator key absent from author keys"))
    def bad(self,action,rc,r,msg,stderr=b""):
        with self.assertRaisesRegex(ValueError,msg):self.cl(action,rc,r,stderr)
    def test_release_authority_true_rejected(self):
        self.bad("axis",0,result("axis","REQUIRED_KEY_QUORUMS_RESOLVED",0,release_authority=True),"authority flag not false")
    def test_nested_release_authority_rejected(self):
        r=result("integrated","REQUIRED_KEY_QUORUMS_RESOLVED",0);r["fresh_execution"]["release_authority"]=True
        self.bad("integrated",0,r,"authority flag not false")
    def test_human_independence_true_rejected(self):
        r=result("axis","REQUIRED_KEY_QUORUMS_RESOLVED",0);r["reviewer_credential_assessment"]["human_independence_verified"]=True
        self.bad("axis",0,r,"authority flag not false")
    def test_physical_validation_claim_rejected(self):
        self.bad("axis",0,result("axis","REQUIRED_KEY_QUORUMS_RESOLVED",0,physical_validation_verified=True),"authority flag not false")
    def test_scoped_pass_rejected(self):
        r=result("axis","REQUIRED_KEY_QUORUMS_RESOLVED",0);r["axis_vocabulary"]["software_execution"]["reported_evidence_status"]="SCOPED_PASS"
        self.bad("axis",0,r,"unscoped evidence status")
    def test_acceptance_other_than_pending_rejected(self):
        self.bad("axis",0,result("axis","REQUIRED_KEY_QUORUMS_RESOLVED",0,acceptance="ACCEPTED"),"acceptance not pending")
    def test_exit_status_mismatch(self):
        self.bad("axis",0,result("axis","PENDING_REQUIRED_QUORUMS",2),"decision exit mismatch")
        r=result("integrated","BLOCKED_REPORTED_FAILURE",3);r["status"]="INTEGRATED_RESEARCH_REPRODUCTION_MATCH"
        self.bad("integrated",3,r,"integrated status mismatch")
    def test_fresh_checkout_must_be_materialized_commit(self):
        r=result("integrated","PENDING_REQUIRED_QUORUMS",2);r["fresh_execution"]["checkout"]["commit"]="0"*40
        self.bad("integrated",2,r,"fresh execution checkout mismatch")
    def test_violation_usage_unknown(self):
        self.bad("axis",70,None,"outside pinned module inventory");self.bad("axis",64,None,"usage");self.bad("axis",5,None,"unexpected evaluator exit")
    def test_reject_shape(self):
        self.bad("axis",1,None,"rejection diagnostic",b"Traceback\nboom\n")
        with self.assertRaisesRegex(ValueError,"rejected evaluation wrote stdout"):c.classify("axis",1,b"{}",b"REJECT: x\n",INV)
    def test_duplicate_rows_and_keys(self):
        raw=(json.dumps(result("axis","PENDING_REQUIRED_QUORUMS",2))+"\n").encode()
        with self.assertRaisesRegex(ValueError,"result inventory"):c.classify("axis",2,raw+raw,b"",INV)
        with self.assertRaisesRegex(ValueError,"duplicate JSON key"):c.classify("axis",2,b'{"status":"x","status":"y"}',b"",INV)

class Inventory(unittest.TestCase):
    def test_pins_match_git_objects(self):
        ev=INV["evaluator_commit"]
        self.assertEqual(ev,"41caeb93c627b9fda8eb1660f1fe528e193961ec")
        self.assertEqual(git("rev-parse",ev+"^{tree}").decode().strip(),INV["evaluator_tree"])
        for n,m in INV["modules"].items():
            with self.subTest(n=n):
                self.assertEqual(git("rev-parse",ev+":"+m["path"]).decode().strip(),m["blob"])
                self.assertEqual(sha(git("cat-file","blob",m["blob"])),m["sha256"])
                self.assertEqual(sha((ROOT/m["path"]).read_bytes()),m["sha256"])
    def test_observed_graph(self):
        self.assertEqual(len(INV["routes"]["integrated"]["modules"]),19)
        self.assertEqual(INV["routes"]["axis"]["modules"],["decision","evidence017a","freshness","independence017e","lifecycle","profile_check","review","vocabulary017d"])
        self.assertEqual((INV["routes"]["integrated"]["main"],INV["routes"]["axis"]["main"]),("integrate017e","axis017e"))
    def test_schema_strict(self):
        raw=json.loads((HERE/"inventory.json").read_text())
        for mutate,msg in ((lambda x:x.pop("derivation"),"inventory schema"),(lambda x:x["modules"]["review"].__setitem__("path","research/../x.py"),"inventory module path"),
                           (lambda x:x["routes"]["axis"]["modules"].append("nonexistent"),"inventory route modules"),(lambda x:x["fetch_pins"].remove(x["evaluator_commit"]),"inventory pins")):
            y=json.loads(json.dumps(raw));mutate(y)
            with self.subTest(msg=msg),self.assertRaisesRegex(ValueError,msg):c.load_inventory(json.dumps(y).encode())

class Entrypoint(unittest.TestCase):
    def setUp(self):
        t=tempfile.TemporaryDirectory();self.addCleanup(t.cleanup);self.root=Path(t.name);self.repo=self.root/"repo";self.repo.mkdir();self.out=self.root/"out";self.pin="a"*40
    def test_routes_added_existing_unchanged(self):
        self.assertEqual(v.ROUTES["integrated"][:2],("research/diy-ver-020c/current.py",14))
        self.assertEqual(v.ROUTES["axis"][:2],("research/diy-ver-020c/current.py",11))
        self.assertEqual(v.PIN,"f8b63c67fc369f7aa36b8d9d9dafbcdd916ac14e");self.assertEqual(v.TREE,"790279f802ff30a95ccf98d9f49e08d50bea9c51")
        self.assertEqual(v.DEPENDENCIES,("research/diy-ver-015b/isolate.py","research/diy-ver-015c/provenance.py","research/diy-ver-015c/driver.py","research/diy-ver-015c/inventory.json"))
    def test_preflight_bytes_unchanged_from_020b(self):
        def seg(s):i=s.index("# DIY-VER-020b");return s[i:s.index("    return fingerprint\n",i)]
        old=git("show","59b2d9c07fe6df8f0bae14d42594f0966e12b6fb:scripts/verify.py").decode()
        self.assertEqual(seg(old),seg((ROOT/"scripts/verify.py").read_text()))
    def test_current_pin_bytes(self):
        self.assertEqual(git("rev-parse",v.CURRENT_PIN+"^{tree}").decode().strip(),v.CURRENT_TREE)
        for n in v.CURRENT_DEPENDENCIES:self.assertEqual((ROOT/n).read_bytes(),git("show",v.CURRENT_PIN+":"+n))
        self.assertEqual((v.EVALUATOR,v.EVALUATOR_TREE),(INV["evaluator_commit"],INV["evaluator_tree"]))
    def test_plan(self):
        a=["/p"]*14;cmd=v.plan(self.repo,self.pin,"integrated",self.out,a)
        self.assertEqual(cmd[4:9],[str(self.repo/"research/diy-ver-020c/current.py"),str(self.repo),self.pin,"integrated",str(self.out)])
        with self.assertRaisesRegex(ValueError,"argument count"):v.plan(self.repo,self.pin,"axis",self.out,a)
        b=["/p"]*11;b[1]="relative"
        with self.assertRaisesRegex(ValueError,"absolute input"):v.plan(self.repo,self.pin,"axis",self.out,b)
        b=["/p"]*11;b[2]="anchor-not-a-path";v.plan(self.repo,self.pin,"axis",self.out,b)
    def record(self,d,**kw):
        self.out.mkdir()
        rec={"kind":"current_evaluator_supported_execution","decision":d,"evaluator_exit":v.EVALUATOR_EXIT[d],"action":"axis",
             "evaluator_commit":v.EVALUATOR,"evaluator_tree":v.EVALUATOR_TREE,"acceptance":"PENDING",
             "resolution_scope":"REQUIRED_KEY_QUORUMS_ONLY" if d=="RESOLVED" else None,**{k:False for k in v.FALSE_FLAGS}}
        rec.update(kw);raw=json.dumps(rec).encode();(self.out/"current.json").write_bytes(raw)
        return dict(status="CURRENT_EVALUATOR_EXECUTION_MATCH",action="axis",decision=d,evaluator_exit=v.EVALUATOR_EXIT[d],
                    acceptance="PENDING",release_authority=False,record_sha256=v.sha(raw))
    def test_validate_each_decision(self):
        for d in ("RESOLVED","PENDING","BLOCKED","REJECTED"):
            with self.subTest(d=d):
                if self.out.exists():
                    for p in self.out.iterdir():p.unlink()
                    self.out.rmdir()
                r=self.record(d);v.validate_result("axis",json.dumps(r).encode(),self.out)
    def test_validate_rejects_authority(self):
        for k in v.FALSE_FLAGS:
            with self.subTest(k=k):
                if self.out.exists():
                    for p in self.out.iterdir():p.unlink()
                    self.out.rmdir()
                r=self.record("RESOLVED",**{k:True})
                with self.assertRaisesRegex(ValueError,"evaluation authority"):v.validate_result("axis",json.dumps(r).encode(),self.out)
    def test_validate_rejects_decision_exit_mismatch(self):
        r=self.record("RESOLVED");r["evaluator_exit"]=2
        with self.assertRaisesRegex(ValueError,"evaluation exit mismatch"):v.validate_result("axis",json.dumps(r).encode(),self.out)
    def test_validate_rejects_other_evaluator(self):
        r=self.record("PENDING",evaluator_commit="0"*40)
        with self.assertRaisesRegex(ValueError,"evaluation identity mismatch"):v.validate_result("axis",json.dumps(r).encode(),self.out)
    def test_validate_rejects_scope(self):
        r=self.record("RESOLVED",resolution_scope=None)
        with self.assertRaisesRegex(ValueError,"resolution scope"):v.validate_result("axis",json.dumps(r).encode(),self.out)
    def test_decision_exit_mapping(self):
        self.assertEqual(v.DECISION_EXIT,{"RESOLVED":0,"PENDING":2,"BLOCKED":3,"REJECTED":1})

if __name__=="__main__":unittest.main()
