import tempfile,unittest
from pathlib import Path
import controls as c
class Checks(unittest.TestCase):
    def test_exact(self):self.assertTrue(c.verdict(1,b"",b"REJECT: bad\n","bad",False,False))
    def test_exit(self):self.assertFalse(c.verdict(2,b"",b"REJECT: bad","bad",False,False))
    def test_stdout(self):self.assertFalse(c.verdict(1,b"result",b"REJECT: bad","bad",False,False))
    def test_diagnostic(self):self.assertFalse(c.verdict(1,b"",b"REJECT: other","bad",False,False))
    def test_output(self):self.assertFalse(c.verdict(1,b"",b"REJECT: bad","bad",True,False))
    def test_sentinel(self):self.assertFalse(c.verdict(1,b"",b"REJECT: bad","bad",False,True))
    def test_inventory(self):self.assertEqual(len(c.CASES),19)
    def test_snapshot(self):
        with tempfile.TemporaryDirectory() as t:
            p=Path(t)/"out";self.assertIsNone(c.snapshot(p));p.mkdir()
            a=c.snapshot(p);(p/"x").write_text("a");self.assertNotEqual(a,c.snapshot(p))
    def test_dangling(self):
        with tempfile.TemporaryDirectory() as t:
            p=Path(t)/"out";p.symlink_to(Path(t)/"missing")
            self.assertIn("symlink",c.snapshot(p))
    def test_other_checkout_setup(self):
        with tempfile.TemporaryDirectory() as t:
            work=Path(t);target,output=c.other_checkout(work)
            self.assertTrue(target.is_dir())
            self.assertNotEqual(target,work/"repo")
            self.assertNotIn(target,(output.resolve(),*output.resolve().parents))
            self.assertFalse(output.exists())
if __name__=="__main__":unittest.main()
