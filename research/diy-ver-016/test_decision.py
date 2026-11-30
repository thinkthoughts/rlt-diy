import unittest
import decision as d
def axis(s):return dict(status=s,acceptance="PENDING",release_authority=False)
def integration(s):return dict(status=d.BLOCKED if s==d.BLOCKED else "INTEGRATED_RESEARCH_REPRODUCTION_MATCH",reviews=axis(s),acceptance="PENDING",release_authority=False)
class Checks(unittest.TestCase):
    def test_axis_pending(self):self.assertEqual(d.axis_exit(axis(d.PENDING)),2)
    def test_axis_blocked(self):self.assertEqual(d.axis_exit(axis(d.BLOCKED)),3)
    def test_axis_resolved(self):self.assertEqual(d.axis_exit(axis(d.RESOLVED)),0)
    def test_integrated_pending(self):self.assertEqual(d.integration_exit(integration(d.PENDING)),2)
    def test_integrated_blocked(self):self.assertEqual(d.integration_exit(integration(d.BLOCKED)),3)
    def test_integrated_resolved(self):self.assertEqual(d.integration_exit(integration(d.RESOLVED)),0)
    def test_unknown(self):
        with self.assertRaises(ValueError):d.axis_exit(axis("UNKNOWN"))
    def test_authority(self):
        r=axis(d.RESOLVED);r["release_authority"]=True
        with self.assertRaises(ValueError):d.axis_exit(r)
    def test_nested_authority(self):
        r=integration(d.RESOLVED);r["reviews"]["release_authority"]=True
        with self.assertRaises(ValueError):d.integration_exit(r)
    def test_mismatch(self):
        r=integration(d.BLOCKED);r["status"]="INTEGRATED_RESEARCH_REPRODUCTION_MATCH"
        with self.assertRaises(ValueError):d.integration_exit(r)
    def test_missing_nested(self):
        with self.assertRaises(ValueError):d.integration_exit(axis(d.RESOLVED))
    def test_sign(self):self.assertEqual(d.signing_exit(dict(status="SIGNED_AXIS_REVIEW",acceptance="PENDING",release_authority=False),"SIGNED_AXIS_REVIEW"),2)
if __name__=="__main__":unittest.main()
