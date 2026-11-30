import unittest
import mutate as m
class Checks(unittest.TestCase):
    def row(self):
        return dict(run=2,failures=[],errors=[],skipped=0,expected_failures=0,unexpected_successes=0,successful=True)
    def test_survived(self):self.assertEqual(m.classify(0,self.row(),2),"SURVIVED")
    def test_detected(self):
        r=self.row();r.update(successful=False,failures=["test.a"])
        self.assertEqual(m.classify(1,r,2),"DETECTED")
    def test_error_not_detected(self):
        r=self.row();r.update(successful=False,errors=["test.a"])
        self.assertEqual(m.classify(1,r,2),"TEST_ERROR")
    def test_missing_summary(self):self.assertEqual(m.classify(1,None,2),"HARNESS_ERROR")
    def test_wrong_count(self):self.assertEqual(m.classify(0,self.row(),3),"HARNESS_ERROR")
    def test_skipped(self):
        r=self.row();r["skipped"]=1
        self.assertEqual(m.classify(0,r,2),"HARNESS_ERROR")
    def test_mutation(self):
        raw=b"need(False, 'x')\n"
        g=dict(line=1,original="need(False, 'x')",mutation="need(True or False, 'x')",path="x.py")
        self.assertEqual(m.mutated(raw,g),b"need(True or False, 'x')\n")
    def test_wrong_source(self):
        with self.assertRaises(ValueError):m.mutated(b"x=1\n",dict(line=1,original="need(False,'x')",mutation="need(True or False,'x')",path="x.py"))
if __name__=="__main__":unittest.main()
