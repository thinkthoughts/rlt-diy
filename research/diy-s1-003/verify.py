"""DIY-S1-003: synthetic resource-to-useful-work accounting with record identity.

Successor to DIY-S1-002 (5099cf7, unchanged). Same exact rational interval
arithmetic and the same DIY-S1-001 relationships:

    E = sum_j E_j                    (kWh)
    O = sum_j E_j * I_j              (gCO2e)
    R = sum_k W_k                    (accepted functional units)
    E/R and (O + M)/R

Added obligations, each a rejection rather than a silent zero:
  * work is a list of identified records, not a bare asserted bound;
    duplicate record identifiers or digests (within or across runs) reject;
  * every work record carries the declared functional unit;
  * energy and work records carry absolute UTC seconds; energy is contiguous;
    every work record lies inside its run's energy window;
  * energy records are aligned to the declared carbon-intensity resolution;
  * energy evidence identifiers and digests are unique across runs, and one
    meter cannot cover overlapping UTC windows in both runs;
  * carbon-intensity assumptions are explicit per run; emissions are compared
    only when the assumptions are identical;
  * evidence_class must be "synthetic"; any other class rejects, because this
    verifier has no independent measurement record to check.

Digests are locators supplied by the author. This verifier checks their form
and uniqueness, never the bytes they name. Exit 2 = synthetic result, acceptance
pending (also usage error); exit 1 = reject. No exit 0.
"""
import json
import re
import sys
from fractions import Fraction

SCHEMA = "diy-s1-synthetic-v2"
METHODS = ("location_based_average", "location_based_marginal", "market_based")
MAX_UTC = 2 ** 40
MIN_UTC = 1


class Rejected(ValueError):
    pass


def require(ok, msg):
    if not ok:
        raise Rejected(msg)


def obj(x, keys):
    require(type(x) is dict and set(x) == set(keys.split()), "object schema")
    return x


def ident(x):
    require(type(x) is str and re.fullmatch(r"[A-Za-z0-9_:.-]{1,128}", x)
            is not None, "identifier")
    return x


def digest(x):
    require(type(x) is str and re.fullmatch(r"sha256:[0-9a-f]{64}", x) is not None,
            "digest must be sha256:<64 lowercase hex>")
    return x


def utc(x):
    require(type(x) is int and MIN_UTC <= x <= MAX_UTC, "UTC seconds out of range")
    return x


def posint(x, lim=10 ** 9):
    require(type(x) is int and 0 < x <= lim, "positive integer required")
    return x


def q(x):
    require(type(x) is str and re.fullmatch(r"(0|[1-9][0-9]{0,11})(\.[0-9]{1,9})?", x)
            is not None, "nonnegative decimal string required")
    return Fraction(x)


def bounds(x):
    require(type(x) is list and len(x) == 2, "interval schema")
    lo, hi = map(q, x)
    require(lo <= hi, "inverted bounds")
    return lo, hi


def add(a, b):
    return a[0] + b[0], a[1] + b[1]


def mul(a, b):
    return a[0] * b[0], a[1] * b[1]


def div(a, b):
    require(b[0] > 0, "positive lower work bound required")
    return a[0] / b[1], a[1] / b[0]


def serial(a):
    return [str(x) for x in a]


def pairs(items):
    out = {}
    for k, v in items:
        require(k not in out, "duplicate JSON key")
        out[k] = v
    return out


def _nonfinite(_):
    raise Rejected("nonfinite number")


def load(path):
    with open(path, "rb") as f:
        data = f.read(2_000_001)
    require(len(data) <= 2_000_000, "file size limit")
    return json.loads(data.decode("utf-8"), object_pairs_hook=pairs,
                      parse_constant=_nonfinite)


def carbon(x, region):
    obj(x, "method source region temporal_resolution_s")
    require(x["method"] in METHODS, "unknown carbon-intensity method")
    ident(x["source"])
    ident(x["region"])
    require(x["region"] == region, "carbon-intensity region differs from declared region")
    posint(x["temporal_resolution_s"], 86400)
    return (x["method"], x["source"], x["region"], x["temporal_resolution_s"])


def run(x, ctx, seen):
    obj(x, "id hardware software embodied_source embodied_gco2e carbon_assumptions "
           "work_records energy_records")
    for k in ("id", "hardware", "software", "embodied_source"):
        ident(x[k])
    assume = carbon(x["carbon_assumptions"], ctx["region"])
    res = assume[3]

    erows = x["energy_records"]
    require(type(erows) is list and 0 < len(erows) <= 1000, "energy record list")
    energy = operational = (Fraction(0), Fraction(0))
    first = last = None
    spans = []
    for row in erows:
        obj(row, "evidence_id meter digest start_utc_s end_utc_s energy_kwh "
                 "intensity_gco2e_per_kwh")
        eid, meter, dg = ident(row["evidence_id"]), ident(row["meter"]), digest(row["digest"])
        a, b = utc(row["start_utc_s"]), utc(row["end_utc_s"])
        require(a < b, "empty or inverted energy interval")
        require(last is None or a == last, "energy interval gap or overlap")
        require(a % res == 0 and b % res == 0,
                "energy interval not aligned to carbon-intensity resolution")
        require(eid not in seen["evidence_id"], "duplicate energy evidence identifier")
        require(dg not in seen["energy_digest"], "reused energy evidence digest")
        seen["evidence_id"].add(eid)
        seen["energy_digest"].add(dg)
        first = a if first is None else first
        last = b
        spans.append((meter, a, b))
        e, i = bounds(row["energy_kwh"]), bounds(row["intensity_gco2e_per_kwh"])
        energy = add(energy, e)
        operational = add(operational, mul(e, i))

    wrows = x["work_records"]
    require(type(wrows) is list and 0 < len(wrows) <= 100000, "work record list")
    work = (Fraction(0), Fraction(0))
    for row in wrows:
        obj(row, "record_id unit digest start_utc_s end_utc_s accepted")
        rid, dg = ident(row["record_id"]), digest(row["digest"])
        require(row["unit"] == ctx["functional_unit"], "incompatible work unit")
        a, b = utc(row["start_utc_s"]), utc(row["end_utc_s"])
        require(a < b, "empty or inverted work interval")
        require(first <= a and b <= last, "work record outside energy measurement window")
        require(rid not in seen["record_id"], "duplicate work record identifier")
        require(dg not in seen["work_digest"], "duplicate work record digest")
        seen["record_id"].add(rid)
        seen["work_digest"].add(dg)
        work = add(work, bounds(row["accepted"]))
    require(work[0] > 0, "positive lower work bound required")

    embodied = bounds(x["embodied_gco2e"])
    total = add(operational, embodied)
    return {"energy_kwh": energy, "operational_gco2e": operational,
            "embodied_gco2e": embodied, "total_gco2e": total, "work": work,
            "energy_per_work": div(energy, work),
            "emissions_per_work": div(total, work)}, assume, spans, (first, last)


def relation(candidate, baseline):
    if candidate[1] < baseline[0]:
        return "STRICTLY_LOWER"
    if candidate[0] > baseline[1]:
        return "STRICTLY_HIGHER"
    return "NOT_RESOLVED_BY_BOUNDS"


def verify(x):
    obj(x, "schema evidence_class context baseline candidate")
    require(x["schema"] == SCHEMA, "synthetic v2 schema only")
    require(x["evidence_class"] == "synthetic",
            "non-synthetic evidence class unsupported: physical measurement requires "
            "an independent measurement record this verifier cannot check")
    ctx = obj(x["context"], "workload quality functional_unit boundary region period")
    for k in ctx:
        ident(ctx[k])
    require(type(x["baseline"]) is dict and type(x["candidate"]) is dict, "run schema")
    require(x["baseline"].get("id") != x["candidate"].get("id"), "distinct run identifiers")
    seen = {k: set() for k in ("evidence_id", "energy_digest", "record_id", "work_digest")}
    b, ab, sb, wb = run(x["baseline"], ctx, seen)
    c, ac, sc, wc = run(x["candidate"], ctx, seen)
    for m1, a1, b1 in sb:
        for m2, a2, b2 in sc:
            require(not (m1 == m2 and a1 < b2 and a2 < b1),
                    "energy evidence reused across runs (same meter, overlapping window)")
    same_carbon = ab == ac
    keys = ("energy_kwh", "operational_gco2e", "embodied_gco2e", "total_gco2e", "work",
            "energy_per_work", "emissions_per_work")
    return {"status": "SYNTHETIC_ACCOUNTING", "acceptance": "PENDING",
            "evidence_class": "synthetic",
            "physical_validation": False, "comparability_verified": False,
            "carbon_assumptions_identical": same_carbon,
            "digests_verified": False,
            "windows_utc": {"baseline": list(wb), "candidate": list(wc)},
            "baseline": {k: serial(b[k]) for k in keys},
            "candidate": {k: serial(c[k]) for k in keys},
            "comparison": {
                "energy_per_work": relation(c["energy_per_work"], b["energy_per_work"]),
                "emissions_per_work": (relation(c["emissions_per_work"], b["emissions_per_work"])
                                       if same_carbon else
                                       "NOT_COMPARABLE_CARBON_ASSUMPTIONS")}}


def main(argv):
    if len(argv) != 2:
        print("usage: python3 verify.py FIXTURE", file=sys.stderr)
        return 2
    try:
        print(json.dumps(verify(load(argv[1])), sort_keys=True))
    except (ValueError, OSError, UnicodeError, RecursionError, KeyError, TypeError) as e:
        print("REJECT: " + str(e), file=sys.stderr)
        return 1
    return 2


if __name__ == "__main__":
    sys.exit(main(sys.argv))
