"""Reproduce candidate S1-002 defects before any correction.

Loads the pinned DIY-S1-002 verifier (5099cf7) by path, checks its SHA-256,
applies adversarial synthetic mutations to its own fixture and records how
the pinned verifier responds. Read-only with respect to diy-s1-002.

Usage: python3 -I -B reproduce_002.py OUT.json
Exit 0 when every observation matches the expectation table below; 1 otherwise.
"""
import copy
import hashlib
import importlib.util
import json
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
PINNED_DIR = HERE.parent / "diy-s1-002"
PINNED_COMMIT = "5099cf7cabb073fb6fb60a2e086f78087aa366f7"
PINNED_SHA256 = {
    "verify.py": "070b17980e4e9588a266840c0f507fed427c5943061d531f8889dd83e6d61c7f",
    "fixture.json": "627fae9f8760c4de80294a951979bc46ecb6d8e2318795c1239fcc13e2122d67",
}


def sha256(p):
    return hashlib.sha256(Path(p).read_bytes()).hexdigest()


def load_pinned():
    for name, want in PINNED_SHA256.items():
        got = sha256(PINNED_DIR / name)
        if got != want:
            raise SystemExit("pinned S1-002 %s digest mismatch: %s" % (name, got))
    spec = importlib.util.spec_from_file_location("s1_002_verify", PINNED_DIR / "verify.py")
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def outcome(mod, x):
    try:
        r = mod.verify(x)
    except mod.Rejected as e:
        return {"verdict": "REJECT", "reason": str(e)}
    return {"verdict": "ACCEPT_PENDING", "comparison": r["comparison"],
            "status": r["status"], "physical_validation": r["physical_validation"]}


def cases(base):
    out = []

    def case(cid, category, desc, mutate, expected, classification):
        x = copy.deepcopy(base)
        mutate(x)
        out.append((cid, category, desc, x, expected, classification))

    # R1 duplicated computational-work records: work is one asserted bound;
    # doubling it (as if every record were counted twice) cannot be detected.
    case("R1", "duplicated_work_records",
         "candidate work doubled to 200 as if each accepted record were counted twice",
         lambda x: x["candidate"].__setitem__("work", ["200", "200"]),
         "ACCEPT_PENDING", "DEFECT_UNREPRESENTABLE: no work records exist to deduplicate")
    # R2 mismatched measurement intervals: candidate energy covers 60 s while
    # claiming the same 100 accepted units as a 7200 s baseline.
    case("R2", "mismatched_measurement_intervals",
         "candidate energy window 0-60 s, work unchanged; no binding of work to an energy window",
         lambda x: x["candidate"].__setitem__("intervals", [
             {"start_s": 0, "end_s": 60, "energy_kwh": ["0.1", "0.1"],
              "intensity_gco2e_per_kwh": ["200", "250"]}]),
         "ACCEPT_PENDING", "DEFECT: work and energy windows unbound")
    # R3 reused energy evidence: candidate cites the baseline meter and the
    # baseline's interval bytes; relative timestamps make overlap undetectable.
    def r3(x):
        x["candidate"]["meter"] = x["baseline"]["meter"]
        x["candidate"]["intervals"] = copy.deepcopy(x["baseline"]["intervals"])
        x["candidate"]["work"] = ["200", "200"]
    case("R3", "reused_energy_evidence",
         "candidate reuses baseline meter and identical interval records",
         r3, "ACCEPT_PENDING", "DEFECT: no evidence identity, absolute time or cross-run reuse check")
    # R4 incompatible work units: v1 has one shared functional_unit label and
    # no per-run or per-record unit, so a mismatch cannot be declared.
    case("R4", "incompatible_work_units",
         "attempt to give the candidate its own unit field",
         lambda x: x["candidate"].__setitem__("functional_unit", "folding-point"),
         "REJECT", "NOT_REPRODUCED: strict object schema rejects the extra key; unit equality is declared, not evidenced")
    # R5 synthetic evidence presented as physical: physical-sounding labels.
    def r5(x):
        x["candidate"]["meter"] = "calibrated-revenue-meter-0001"
        x["candidate"]["intensity_source"] = "measured-grid-feed"
    case("R5", "synthetic_presented_as_physical",
         "physical-sounding meter and intensity labels",
         r5, "ACCEPT_PENDING",
         "NOT_REPRODUCED_AT_OUTPUT: status stays SYNTHETIC_ACCOUNTING and physical_validation false; labels unrestricted")
    # R6 (found during inspection) incompatible carbon-intensity methodology:
    # candidate uses a certificate-matched zero factor, baseline a grid average.
    def r6(x):
        x["candidate"]["intensity_source"] = "market-based-certificates"
        for row in x["candidate"]["intervals"]:
            row["intensity_gco2e_per_kwh"] = ["0", "0"]
        for row in x["candidate"]["intervals"]:
            row["energy_kwh"] = ["6", "7"]
    case("R6", "incompatible_carbon_assumptions",
         "candidate uses market-based zero intensity, baseline location-based; candidate energy higher",
         r6, "ACCEPT_PENDING",
         "DEFECT: emissions compared across different intensity sources/methods")
    return out


def main(argv):
    if len(argv) != 2:
        print("usage: reproduce_002.py OUT.json", file=sys.stderr)
        return 2
    mod = load_pinned()
    base = mod.load(PINNED_DIR / "fixture.json")
    rows, ok = [], True
    for cid, cat, desc, x, expected, cls in cases(base):
        o = outcome(mod, x)
        match = o["verdict"] == expected
        ok &= match
        rows.append({"id": cid, "category": cat, "description": desc,
                     "observed": o, "expected_verdict": expected,
                     "matches_expectation": match, "classification": cls})
    rec = {"record": "DIY-S1-003-REPRO-002", "evidence_class": "synthetic",
           "pinned_commit": PINNED_COMMIT,
           "pinned_sha256": {"verify.py": sha256(PINNED_DIR / "verify.py"),
                             "fixture.json": sha256(PINNED_DIR / "fixture.json")},
           "python": sys.version.split()[0], "cases": rows,
           "all_match": ok}
    Path(argv[1]).write_text(json.dumps(rec, indent=2, sort_keys=True) + "\n")
    for r in rows:
        print(r["id"], r["observed"]["verdict"], r["observed"].get("comparison", r["observed"].get("reason")),
              "|", r["classification"])
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main(sys.argv))
