import unittest
from category import check,CATEGORIES
class Checks(unittest.TestCase):
    def test_d1(self):check("DIY-D1-002",dict(category="software",required_axes=[]))
    def test_s1(self):check("DIY-S1-002",dict(category="sustainability",required_axes=["software_execution"]))
    def test_downgrade(self):
        with self.assertRaisesRegex(ValueError,"category mismatch"):check("DIY-S1-002",dict(category="software",required_axes=["software_execution"]))
    def test_d1_substitution(self):
        with self.assertRaisesRegex(ValueError,"category mismatch"):check("DIY-D1-002",dict(category="sustainability",required_axes=["software_execution"]))
    def test_unknown(self):
        with self.assertRaisesRegex(ValueError,"unknown registered"):check("other",dict(category="software"))
    def test_missing_software(self):
        with self.assertRaisesRegex(ValueError,"software execution omitted"):check("DIY-S1-002",dict(category="sustainability",required_axes=[]))
    def test_registry_immutable(self):
        with self.assertRaises(TypeError):CATEGORIES["DIY-S1-002"]="software"
if __name__=="__main__":unittest.main()
