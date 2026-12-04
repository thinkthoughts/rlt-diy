"""DIY-VER-020d entrypoint registration tests: successor pins, unchanged VER-020b boundary, inventory correspondence."""
import hashlib,importlib.util,json,subprocess,unittest
from pathlib import Path
HERE=Path(__file__).resolve().parent;ROOT=HERE.parents[1]
spec=importlib.util.spec_from_file_location("supported_verify",ROOT/"scripts/verify.py");v=importlib.util.module_from_spec(spec);spec.loader.exec_module(v)
def git(*a):return subprocess.run(["/usr/bin/git","-C",str(ROOT),*a],check=True,capture_output=True).stdout
def sha(b):return hashlib.sha256(b).hexdigest()
INV=json.loads((HERE/"inventory.json").read_text())
class Registration(unittest.TestCase):
    def test_routes_use_020d_launcher(self):
        self.assertEqual(v.ROUTES["integrated"][:2],("research/diy-ver-020d/current.py",14))
        self.assertEqual(v.ROUTES["axis"][:2],("research/diy-ver-020d/current.py",11))
    def test_020b_boundary_unchanged(self):
        self.assertEqual((v.PIN,v.TREE),("f8b63c67fc369f7aa36b8d9d9dafbcdd916ac14e","790279f802ff30a95ccf98d9f49e08d50bea9c51"))
        def seg(s):i=s.index("# DIY-VER-020b");return s[i:s.index("    return fingerprint\n",i)]
        self.assertEqual(seg(git("show","59b2d9c07fe6df8f0bae14d42594f0966e12b6fb:scripts/verify.py").decode()),seg((ROOT/"scripts/verify.py").read_text()))
    def test_existing_routes_unchanged(self):
        old=git("show","7d152f77555c182225867ef5f1faa154c3585601:scripts/verify.py").decode()
        for r in ("regression","claim","fixture","provenance"):self.assertIn('"'+r+'":('+repr(v.ROUTES[r][0]).replace("'",'"')+','+str(v.ROUTES[r][1])+',',old)
        self.assertEqual(v.DEPENDENCIES,("research/diy-ver-015b/isolate.py","research/diy-ver-015c/provenance.py","research/diy-ver-015c/driver.py","research/diy-ver-015c/inventory.json"))
    def test_current_pin_bytes_and_tree(self):
        self.assertEqual(git("rev-parse",v.CURRENT_PIN+"^{tree}").decode().strip(),v.CURRENT_TREE)
        for n in v.CURRENT_DEPENDENCIES:self.assertEqual((ROOT/n).read_bytes(),git("show",v.CURRENT_PIN+":"+n))
    def test_launcher_bytes_equal_020c(self):
        for n in ("current.py","runner.py"):self.assertEqual((HERE/n).read_bytes(),(ROOT/"research/diy-ver-020c"/n).read_bytes())
    def test_evaluator_pin(self):
        self.assertEqual((v.EVALUATOR,v.EVALUATOR_TREE),(INV["evaluator_commit"],INV["evaluator_tree"]))
        self.assertEqual(git("rev-parse",v.EVALUATOR+"^{tree}").decode().strip(),v.EVALUATOR_TREE)
    def test_inventory_blobs(self):
        old=json.loads((ROOT/"research/diy-ver-020c/inventory.json").read_text())
        for n,m in INV["modules"].items():
            with self.subTest(n=n):
                self.assertEqual(git("rev-parse",INV["evaluator_commit"]+":"+m["path"]).decode().strip(),m["blob"])
                self.assertEqual(sha((ROOT/m["path"]).read_bytes()),m["sha256"])
                if n in old["modules"]:self.assertEqual(old["modules"][n]["blob"],m["blob"])
        self.assertEqual((INV["routes"]["integrated"]["main"],INV["routes"]["axis"]["main"]),("integrate020d","axis020d"))
        self.assertIn("axis020d",INV["routes"]["integrated"]["modules"]);self.assertNotIn("axis017e",INV["modules"])
    def test_020c_registration_preserved_in_history(self):
        c=git("show","7d152f77555c182225867ef5f1faa154c3585601:scripts/verify.py").decode()
        self.assertIn('CURRENT_PIN="c672e83d2141def453ee2bf10168ac13fe533cbe"',c);self.assertIn('EVALUATOR="41caeb93c627b9fda8eb1660f1fe528e193961ec"',c)
        for n in ("current.py","runner.py","inventory.json"):
            self.assertEqual((ROOT/"research/diy-ver-020c"/n).read_bytes(),git("show","c672e83d2141def453ee2bf10168ac13fe533cbe:research/diy-ver-020c/"+n))
if __name__=="__main__":unittest.main()
