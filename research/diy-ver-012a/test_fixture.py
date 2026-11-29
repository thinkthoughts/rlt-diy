import tempfile
import unittest
from pathlib import Path
import fixture as f

class Checks(unittest.TestCase):
    def test_usage(self):self.assertEqual(f.main(["fixture.py"]),64)
    def test_unknown_claim(self):
        with self.assertRaises(ValueError):f.fixture(None,None,None,"unknown",None,None,None)
    def test_existing_output(self):
        with tempfile.TemporaryDirectory() as t:
            p=Path(t)
            with self.assertRaises(ValueError):f.fixture(p,p,p,"DIY-D1-002",p,p,p)
    def test_inside_repo(self):
        with tempfile.TemporaryDirectory() as t:
            p=Path(t)
            with self.assertRaises(ValueError):f.fixture(p,p,p,"DIY-D1-002",p,p,p/"out")
    def test_keypair(self):
        with tempfile.TemporaryDirectory() as t:
            k,p,h=f.keypair(Path(t),"test")
            self.assertTrue(k.is_file());self.assertEqual(h,f.review.digest(f.review.public_der(p)))
    def test_write(self):
        with tempfile.TemporaryDirectory() as t:
            p=Path(t)/"out";raw=f.write(p,{"x":1})
            self.assertEqual(p.read_bytes(),raw)
if __name__=="__main__":unittest.main()
