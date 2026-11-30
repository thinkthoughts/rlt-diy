import unittest,json
from claim017b import validate_gate
def valid():
    return dict(status="SYNTHETIC_ACCOUNTING",acceptance="PENDING",comparability_verified=False,physical_validation=False,comparison={"emissions_per_work":"STRICTLY_LOWER","energy_per_work":"STRICTLY_LOWER"},baseline={"energy_kwh":["9","11"]},candidate={"energy_kwh":["5","7"]})
def run(x):return validate_gate(json.dumps(x).encode(),"DIY-S1-002",2)
class Checks(unittest.TestCase):
    def test_valid(self):self.assertEqual(run(valid()),valid())
    def test_baseline_types(self):
        for v in (1,True,None,[], "x"):
            with self.subTest(v=v),self.assertRaisesRegex(ValueError,"S1 baseline schema"):
                x=valid();x["baseline"]=v;run(x)
    def test_candidate_types(self):
        for v in (1,True,None,[], "x"):
            with self.subTest(v=v),self.assertRaisesRegex(ValueError,"S1 candidate schema"):
                x=valid();x["candidate"]=v;run(x)
    def test_missing_baseline(self):
        x=valid();del x["baseline"]
        with self.assertRaisesRegex(ValueError,"S1 baseline schema"):run(x)
    def test_missing_candidate(self):
        x=valid();del x["candidate"]
        with self.assertRaisesRegex(ValueError,"S1 candidate schema"):run(x)
    def test_wrong_energy(self):
        x=valid();x["baseline"]={"energy_kwh":[9,11]}
        with self.assertRaisesRegex(ValueError,"S1 fixture mismatch"):run(x)
    def test_d1(self):
        x=dict(status="SYNTHETIC_MATCH",acceptance="PENDING",rows=3,outputs=2,total_base_units=23,chain_verified=False,signature_verified=False)
        self.assertEqual(validate_gate(json.dumps(x).encode(),"DIY-D1-002",2),x)
    def test_wrong_exit(self):
        with self.assertRaisesRegex(ValueError,"unexpected gate exit"):validate_gate(json.dumps(valid()).encode(),"DIY-S1-002",1)
if __name__=="__main__":unittest.main()
