import unittest
from pathlib import Path
import provenance as p
class Checks(unittest.TestCase):
    def row(self):
        return dict(discovered=["a","b"],started=["a","b"],passed=["a","b"],run=2,successful=True,failures=0,errors=0,skipped=0,expected_failures=0,unexpected_successes=0)
    def test_valid(self):p.validate_ids(self.row(),["a","b"])
    def test_substitution(self):
        r=self.row();r["passed"]=["a","c"]
        with self.assertRaises(ValueError):p.validate_ids(r,["a","b"])
    def test_duplicate(self):
        r=self.row();r["started"]=["a","a"]
        with self.assertRaises(ValueError):p.validate_ids(r,["a","b"])
    def test_missing(self):
        r=self.row();r["discovered"]=["a"]
        with self.assertRaises(ValueError):p.validate_ids(r,["a","b"])
    def test_skip(self):
        r=self.row();r["skipped"]=1
        with self.assertRaises(ValueError):p.validate_ids(r,["a","b"])
    def test_module_match(self):
        m={"x":{"path":"/root/a.py","sha256":"x"}}
        p.verify_modules({"modules_before":m,"modules_after":m},{"/root/a.py":"x"},(Path("/root"),))
    def test_module_substitution(self):
        m={"x":{"path":"/root/a.py","sha256":"bad"}}
        with self.assertRaises(ValueError):p.verify_modules({"modules_before":m,"modules_after":m},{"/root/a.py":"x"},(Path("/root"),))
    def test_unknown_module(self):
        m={"x":{"path":"/root/b.py","sha256":"x"}}
        with self.assertRaises(ValueError):p.verify_modules({"modules_before":m,"modules_after":m},{"/root/a.py":"x"},(Path("/root"),))
    def test_mixed_stdout(self):
        self.assertEqual(p.parse_result(b'{"gate":"pending"}\nPROVENANCE_RESULT {"run":2}\n'),{"run":2})
    def test_missing_result(self):
        with self.assertRaises(ValueError):p.parse_result(b'{"run":2}\n')
    def test_duplicate_result(self):
        with self.assertRaises(ValueError):p.parse_result(b'PROVENANCE_RESULT {}\nPROVENANCE_RESULT {}\n')
    def test_duplicate_result_key(self):
        with self.assertRaises(ValueError):p.parse_result(b'PROVENANCE_RESULT {"run":1,"run":2}\n')
if __name__=="__main__":unittest.main()
