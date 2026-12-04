"""Permanent regression, adversarial and differential tests for DIY-S1-003."""
import copy
import hashlib
import importlib.util
import json
import random
import tempfile
import unittest
from pathlib import Path

import verify as v3
from verify import verify, load, main, Rejected

ROOT = Path(__file__).resolve().parent
PINNED = ROOT.parent / "diy-s1-002"
PINNED_SHA256 = {
    "verify.py": "070b17980e4e9588a266840c0f507fed427c5943061d531f8889dd83e6d61c7f",
    "fixture.json": "627fae9f8760c4de80294a951979bc46ecb6d8e2318795c1239fcc13e2122d67",
    "test_verify.py": "e4118dfa1fec5cb716ce019bfefdb32127cd6018ddea038e9f810366c7e9d2ab",
    "README.md": "35e8bbc50abdd50c26e579ccca858927a01b35f58f829b80fb5b131a67ae6cf0",
}


def sha(p):
    return hashlib.sha256(Path(p).read_bytes()).hexdigest()


def pinned_module():
    spec = importlib.util.spec_from_file_location("s1_002", PINNED / "verify.py")
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    return m


def to_v1(x):
    """Project a v2 fixture onto the S1-002 schema (drops identity obligations)."""
    def r(run):
        t0 = run["energy_records"][0]["start_utc_s"]
        lo = sum(v3.q(w["accepted"][0]) for w in run["work_records"])
        hi = sum(v3.q(w["accepted"][1]) for w in run["work_records"])
        return {"id": run["id"], "hardware": run["hardware"], "software": run["software"],
                "meter": run["energy_records"][0]["meter"],
                "intensity_source": run["carbon_assumptions"]["source"],
                "embodied_source": run["embodied_source"],
                "work": [dec(lo), dec(hi)],
                "intervals": [{"start_s": e["start_utc_s"] - t0, "end_s": e["end_utc_s"] - t0,
                               "energy_kwh": e["energy_kwh"],
                               "intensity_gco2e_per_kwh": e["intensity_gco2e_per_kwh"]}
                              for e in run["energy_records"]],
                "embodied_gco2e": run["embodied_gco2e"]}
    return {"schema": "diy-s1-synthetic-v1", "context": x["context"],
            "baseline": r(x["baseline"]), "candidate": r(x["candidate"])}


def dec(f):
    # exact decimal for denominators 2^a 5^b (fixture values are 3-place decimals)
    assert f.denominator in (1, 2, 4, 5, 8, 10, 20, 25, 40, 50, 100, 125, 200, 250, 500, 1000)
    s = "%d.%03d" % (f.numerator * (1000 // f.denominator) // 1000,
                     f.numerator * (1000 // f.denominator) % 1000)
    s = s.rstrip("0").rstrip(".")
    return s


def H(s):
    return "sha256:" + hashlib.sha256(s.encode()).hexdigest()


class Base(unittest.TestCase):
    def setUp(self):
        self.x = load(ROOT / "fixture.json")

    def rejects(self, x, msg):
        with self.assertRaises(Rejected) as cm:
            verify(x)
        self.assertEqual(str(cm.exception), msg)


class Preservation(Base):
    def test_pinned_002_bytes_unchanged(self):
        for name, want in PINNED_SHA256.items():
            self.assertEqual(sha(PINNED / name), want, name)

    def test_valid_matches_002_expected_values(self):
        r = verify(self.x)
        self.assertEqual(r["baseline"]["energy_kwh"], ["9", "11"])
        self.assertEqual(r["baseline"]["operational_gco2e"], ["2300", "3350"])
        self.assertEqual(r["baseline"]["emissions_per_work"], ["27", "77/2"])
        self.assertEqual(r["candidate"]["energy_kwh"], ["5", "7"])
        self.assertEqual(r["candidate"]["emissions_per_work"], ["17", "53/2"])
        self.assertEqual(r["comparison"], {"energy_per_work": "STRICTLY_LOWER",
                                           "emissions_per_work": "STRICTLY_LOWER"})
        self.assertEqual((r["status"], r["acceptance"], r["evidence_class"]),
                         ("SYNTHETIC_ACCOUNTING", "PENDING", "synthetic"))
        self.assertFalse(r["physical_validation"])
        self.assertFalse(r["comparability_verified"])
        self.assertFalse(r["digests_verified"])

    def test_gate_never_zero(self):
        self.assertEqual(main(["verify.py", str(ROOT / "fixture.json")]), 2)
        self.assertEqual(main(["verify.py"]), 2)
        with tempfile.TemporaryDirectory() as t:
            p = Path(t) / "bad.json"
            p.write_text('{"x":1,"x":2}')
            self.assertEqual(main(["verify.py", str(p)]), 1)

    def test_differential_fixture_against_002(self):
        old = pinned_module().verify(to_v1(self.x))
        new = verify(self.x)
        for run in ("baseline", "candidate"):
            for k, val in old[run].items():
                self.assertEqual(new[run][k], val, (run, k))
        self.assertEqual(new["comparison"], old["comparison"])

    def test_differential_random_against_002(self):
        old = pinned_module()
        rng = random.Random(20261203)
        for n in range(300):
            x = copy.deepcopy(self.x)
            for run in ("baseline", "candidate"):
                for e in x[run]["energy_records"]:
                    a = rng.randint(0, 9000)
                    e["energy_kwh"] = [dec(v3.q(str(a)) / 1000), dec(v3.q(str(a + rng.randint(0, 900))) / 1000)]
                    i = rng.randint(0, 800)
                    e["intensity_gco2e_per_kwh"] = [str(i), str(i + rng.randint(0, 100))]
                for w in x[run]["work_records"]:
                    a = rng.randint(1, 500)
                    w["accepted"] = [str(a), str(a + rng.randint(0, 20))]
                b = rng.randint(0, 900)
                x[run]["embodied_gco2e"] = [str(b), str(b + rng.randint(0, 200))]
            with self.subTest(n=n):
                o, w = old.verify(to_v1(x)), verify(x)
                for run in ("baseline", "candidate"):
                    for k, val in o[run].items():
                        self.assertEqual(w[run][k], val)
                self.assertEqual(w["comparison"], o["comparison"])


class DuplicatedWork(Base):
    def test_A01_duplicate_record_id_within_run(self):
        w = self.x["candidate"]["work_records"]
        w[1]["record_id"] = w[0]["record_id"]
        self.rejects(self.x, "duplicate work record identifier")

    def test_A02_duplicate_record_id_across_runs(self):
        self.x["candidate"]["work_records"][0]["record_id"] = \
            self.x["baseline"]["work_records"][0]["record_id"]
        self.rejects(self.x, "duplicate work record identifier")

    def test_A03_duplicate_digest_renamed_within_run(self):
        w = self.x["candidate"]["work_records"]
        w.append(dict(w[0], record_id="candidate-work-renamed"))
        self.rejects(self.x, "duplicate work record digest")

    def test_A04_duplicate_digest_across_runs(self):
        self.x["candidate"]["work_records"][0]["digest"] = \
            self.x["baseline"]["work_records"][0]["digest"]
        self.rejects(self.x, "duplicate work record digest")


class Windows(Base):
    def test_A05_work_after_energy_window(self):
        self.x["candidate"]["work_records"][1]["end_utc_s"] += 1
        self.rejects(self.x, "work record outside energy measurement window")

    def test_A06_work_before_energy_window(self):
        self.x["candidate"]["work_records"][0]["start_utc_s"] -= 1
        self.rejects(self.x, "work record outside energy measurement window")

    def test_A07_energy_gap(self):
        e = self.x["baseline"]["energy_records"][1]
        e["start_utc_s"] += 3600
        e["end_utc_s"] += 3600
        self.rejects(self.x, "energy interval gap or overlap")

    def test_A08_energy_overlap(self):
        self.x["baseline"]["energy_records"][1]["start_utc_s"] -= 3600
        self.rejects(self.x, "energy interval gap or overlap")

    def test_A09_energy_misaligned_to_intensity_resolution(self):
        c = self.x["candidate"]
        c["energy_records"] = c["energy_records"][:1]
        c["energy_records"][0]["end_utc_s"] = c["energy_records"][0]["start_utc_s"] + 60
        c["work_records"] = [dict(c["work_records"][0], end_utc_s=c["energy_records"][0]["end_utc_s"])]
        self.rejects(self.x, "energy interval not aligned to carbon-intensity resolution")

    def test_A22_R2_analogue_short_energy_long_work(self):
        # S1-002 R2: 60 s of energy credited with full work. Aligned 1 h energy,
        # work spanning 2 h: rejected.
        c = self.x["candidate"]
        c["energy_records"] = c["energy_records"][:1]
        c["work_records"] = [dict(c["work_records"][0],
                                  end_utc_s=c["work_records"][1]["end_utc_s"])]
        self.rejects(self.x, "work record outside energy measurement window")

    def test_empty_work_and_energy_lists(self):
        x = copy.deepcopy(self.x)
        x["baseline"]["work_records"] = []
        self.rejects(x, "work record list")
        self.x["baseline"]["energy_records"] = []
        self.rejects(self.x, "energy record list")

    def test_bool_and_float_times_rejected(self):
        for bad in (True, 1.5e9, "1796083200", 0, 2 ** 40 + 1):
            x = copy.deepcopy(self.x)
            x["baseline"]["energy_records"][0]["start_utc_s"] = bad
            with self.subTest(bad=bad):
                self.rejects(x, "UTC seconds out of range")


class ReusedEnergy(Base):
    def test_A10_duplicate_evidence_id_across_runs(self):
        self.x["candidate"]["energy_records"][0]["evidence_id"] = \
            self.x["baseline"]["energy_records"][0]["evidence_id"]
        self.rejects(self.x, "duplicate energy evidence identifier")

    def test_A11_reused_energy_digest_across_runs(self):
        self.x["candidate"]["energy_records"][0]["digest"] = \
            self.x["baseline"]["energy_records"][0]["digest"]
        self.rejects(self.x, "reused energy evidence digest")

    def test_A12_R3_analogue_same_meter_overlapping_window(self):
        b, c = self.x["baseline"], self.x["candidate"]
        shift = b["energy_records"][0]["start_utc_s"] - c["energy_records"][0]["start_utc_s"]
        for e in c["energy_records"]:
            e["meter"] = b["energy_records"][0]["meter"]
            e["start_utc_s"] += shift
            e["end_utc_s"] += shift
        for w in c["work_records"]:
            w["start_utc_s"] += shift
            w["end_utc_s"] += shift
        self.rejects(self.x, "energy evidence reused across runs (same meter, overlapping window)")

    def test_A20_same_meter_sequential_windows_accepted(self):
        for e in self.x["candidate"]["energy_records"]:
            e["meter"] = self.x["baseline"]["energy_records"][0]["meter"]
        r = verify(self.x)
        self.assertEqual(r["comparison"]["energy_per_work"], "STRICTLY_LOWER")

    def test_A21_bad_digest_form(self):
        for bad in ("sha256:" + "A" * 64, "md5:" + "0" * 32, "0" * 64, "sha256:" + "0" * 63):
            x = copy.deepcopy(self.x)
            x["baseline"]["energy_records"][0]["digest"] = bad
            with self.subTest(bad=bad):
                self.rejects(x, "digest must be sha256:<64 lowercase hex>")


class Units(Base):
    def test_A13_incompatible_work_unit(self):
        self.x["candidate"]["work_records"][0]["unit"] = "folding-point"
        self.rejects(self.x, "incompatible work unit")

    def test_unit_case_variant_rejected(self):
        self.x["baseline"]["work_records"][1]["unit"] = "Accepted-Task"
        self.rejects(self.x, "incompatible work unit")


class EvidenceClass(Base):
    def test_A14_A15_non_synthetic_classes_rejected(self):
        for cls in ("measured", "physical", "calibrated", "Synthetic", "synthetic "):
            x = copy.deepcopy(self.x)
            x["evidence_class"] = cls
            with self.subTest(cls=cls):
                with self.assertRaises(Rejected) as cm:
                    verify(x)
                self.assertTrue(str(cm.exception).startswith("non-synthetic evidence class"))

    def test_A16_missing_evidence_class(self):
        del self.x["evidence_class"]
        self.rejects(self.x, "object schema")

    def test_A24_v1_schema_rejected(self):
        self.x["schema"] = "diy-s1-synthetic-v1"
        self.rejects(self.x, "synthetic v2 schema only")

    def test_physical_labels_never_change_status(self):
        for e in self.x["candidate"]["energy_records"]:
            e["meter"] = "calibrated-revenue-meter-0001"
        self.x["candidate"]["carbon_assumptions"]["source"] = "measured-grid-feed"
        r = verify(self.x)
        self.assertEqual(r["status"], "SYNTHETIC_ACCOUNTING")
        self.assertFalse(r["physical_validation"])


class Carbon(Base):
    def test_A17_region_mismatch(self):
        self.x["candidate"]["carbon_assumptions"]["region"] = "other-region"
        self.rejects(self.x, "carbon-intensity region differs from declared region")

    def test_A18_unknown_method(self):
        self.x["baseline"]["carbon_assumptions"]["method"] = "residual_mix"
        self.rejects(self.x, "unknown carbon-intensity method")

    def test_A19_R6_analogue_methods_differ_not_comparable(self):
        c = self.x["candidate"]
        c["carbon_assumptions"]["method"] = "market_based"
        c["carbon_assumptions"]["source"] = "market-based-certificates"
        for e in c["energy_records"]:
            e["intensity_gco2e_per_kwh"] = ["0", "0"]
            e["energy_kwh"] = ["6", "7"]
        r = verify(self.x)
        self.assertFalse(r["carbon_assumptions_identical"])
        self.assertEqual(r["comparison"]["emissions_per_work"], "NOT_COMPARABLE_CARBON_ASSUMPTIONS")
        self.assertEqual(r["comparison"]["energy_per_work"], "STRICTLY_HIGHER")

    def test_any_single_assumption_difference_blocks_emissions_comparison(self):
        for k, val in (("source", "synthetic-grid-2"), ("temporal_resolution_s", 1800),
                       ("method", "location_based_marginal")):
            x = copy.deepcopy(self.x)
            x["candidate"]["carbon_assumptions"][k] = val
            with self.subTest(k=k):
                r = verify(x)
                self.assertEqual(r["comparison"]["emissions_per_work"],
                                 "NOT_COMPARABLE_CARBON_ASSUMPTIONS")

    def test_missing_carbon_assumptions(self):
        del self.x["baseline"]["carbon_assumptions"]
        self.rejects(self.x, "object schema")


class Inputs(Base):
    def test_duplicate_json_key(self):
        with tempfile.TemporaryDirectory() as t:
            p = Path(t) / "bad.json"
            p.write_text('{"x":1,"x":2}')
            with self.assertRaises(Rejected):
                load(p)

    def test_nonfinite(self):
        with tempfile.TemporaryDirectory() as t:
            p = Path(t) / "bad.json"
            p.write_text('{"x":NaN}')
            with self.assertRaises(Rejected):
                load(p)

    def test_distinct_runs(self):
        self.x["candidate"]["id"] = self.x["baseline"]["id"]
        self.rejects(self.x, "distinct run identifiers")

    def test_positive_work(self):
        for w in self.x["candidate"]["work_records"]:
            w["accepted"] = ["0", "1"]
        self.rejects(self.x, "positive lower work bound required")


if __name__ == "__main__":
    unittest.main()
