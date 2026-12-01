"""Direct S1 synthetic fixture correspondence controls; no external mocks."""
import unittest
import claim017b as c
from claim017b import review

class Guards(unittest.TestCase):
    def fixture(self):
        return dict(status="SYNTHETIC_ACCOUNTING",acceptance="PENDING",
                    comparability_verified=False,physical_validation=False,
                    comparison=dict(emissions_per_work="STRICTLY_LOWER",energy_per_work="STRICTLY_LOWER"),
                    baseline=dict(energy_kwh=["9","11"]),candidate=dict(energy_kwh=["5","7"]))
    def check(self,x):
        return c.validate_gate(review.canonical(x),"DIY-S1-002",2)
    def reject(self,x):
        with self.assertRaisesRegex(ValueError,"^S1 fixture mismatch$"):self.check(x)
    def test_comparability(self):
        self.reject(dict(self.fixture(),comparability_verified=True))
    def test_physical(self):
        self.reject(dict(self.fixture(),physical_validation=True))
    def test_comparison(self):
        x=self.fixture();x["comparison"]["energy_per_work"]="OVERLAP";self.reject(x)
    def test_baseline(self):
        x=self.fixture();x["baseline"]["energy_kwh"]=["9","12"];self.reject(x)
    def test_candidate(self):
        x=self.fixture();x["candidate"]["energy_kwh"]=["5","8"];self.reject(x)
    def test_positive(self):
        x=self.fixture();self.assertEqual(self.check(x),x)
