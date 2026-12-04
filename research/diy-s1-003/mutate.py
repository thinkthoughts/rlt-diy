"""Mutation controls: disable each DIY-S1-003 guard and require a test failure.

Copies verify.py, test_verify.py and fixture.json into a temporary directory
next to a symlink-free copy of ../diy-s1-002, applies one mutant at a time,
and runs the suite with an isolated interpreter.

Usage: python3 -I -B mutate.py OUT.json   (exit 0 iff every non-equivalent mutant is killed
                                           and every declared equivalent survives)
"""
import json
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent

MUTANTS = [
    ("M01", "work record id uniqueness", 'require(rid not in seen["record_id"]', 'require(True or rid not in seen["record_id"]'),
    ("M02", "work digest uniqueness", 'require(dg not in seen["work_digest"]', 'require(True or dg not in seen["work_digest"]'),
    ("M03", "work unit equality", 'require(row["unit"] == ctx["functional_unit"]', 'require(True or row["unit"] == ctx["functional_unit"]'),
    ("M04", "work inside energy window", "require(first <= a and b <= last", "require(True or first <= a and b <= last"),
    ("M05", "energy contiguity", "require(last is None or a == last", "require(True or last is None or a == last"),
    ("M06", "resolution alignment", "require(a % res == 0 and b % res == 0", "require(True or a % res == 0 and b % res == 0"),
    ("M07", "evidence id uniqueness", 'require(eid not in seen["evidence_id"]', 'require(True or eid not in seen["evidence_id"]'),
    ("M08", "energy digest uniqueness", 'require(dg not in seen["energy_digest"]', 'require(True or dg not in seen["energy_digest"]'),
    ("M09", "cross-run meter overlap", "require(not (m1 == m2 and a1 < b2 and a2 < b1)", "require(True or not (m1 == m2 and a1 < b2 and a2 < b1)"),
    ("M10", "evidence class synthetic", 'require(x["evidence_class"] == "synthetic"', 'require(True or x["evidence_class"] == "synthetic"'),
    ("M11", "carbon region", 'require(x["region"] == region', 'require(True or x["region"] == region'),
    ("M12", "carbon method set", 'require(x["method"] in METHODS', 'require(True or x["method"] in METHODS'),
    ("M13", "carbon equality gate", "same_carbon = ab == ac", "same_carbon = True"),
    ("M14", "carbon tuple drops source", 'return (x["method"], x["source"], x["region"], x["temporal_resolution_s"])', 'return (x["method"], x["region"], x["temporal_resolution_s"])'),
    ("M15", "overlap uses <=", "a1 < b2 and a2 < b1", "a1 < b2 and a2 <= b1 and a1 != a1"),
    ("M16", "positive work", 'require(work[0] > 0, "positive lower work bound required")\n\n    embodied', 'require(True, "positive lower work bound required")\n\n    embodied'),
    ("M16b", "positive work, both guards", [('require(b[0] > 0, "positive lower work bound required")', 'require(True, "positive lower work bound required")'), ('require(work[0] > 0, "positive lower work bound required")\n\n    embodied', 'require(True, "positive lower work bound required")\n\n    embodied')], None),
    ("M17", "digest form", r're.fullmatch(r"sha256:[0-9a-f]{64}", x)', r're.fullmatch(r"sha256:[0-9a-fA-F]{63,64}", x)'),
    ("M18", "utc bool", "type(x) is int and MIN_UTC <= x", "isinstance(x, int) and MIN_UTC <= x"),
    ("M19", "work list nonempty", "0 < len(wrows)", "0 <= len(wrows)"),
    ("M20", "energy window reset across runs", "first = a if first is None else first", "first = a"),
]


# M16 alone is an equivalent mutant: div() enforces the same guard with the
# same message (defense in depth). It is expected to survive; M16b removes both.
EQUIVALENT = {"M16"}


def main(argv):
    if len(argv) != 2:
        print("usage: mutate.py OUT.json", file=sys.stderr)
        return 2
    src = (HERE / "verify.py").read_text()
    rows, ok = [], True
    for mid, desc, old, new in MUTANTS:
        edits = old if isinstance(old, list) else [(old, new)]
        if any(src.count(o) != 1 for o, _ in edits):
            rows.append({"id": mid, "description": desc, "result": "ANCHOR_NOT_UNIQUE"})
            ok = False
            continue
        mutated = src
        for o, n in edits:
            mutated = mutated.replace(o, n)
        with tempfile.TemporaryDirectory() as t:
            t = Path(t)
            (t / "diy-s1-003").mkdir()
            shutil.copytree(HERE.parent / "diy-s1-002", t / "diy-s1-002", symlinks=False)
            for f in ("test_verify.py", "fixture.json"):
                shutil.copy2(HERE / f, t / "diy-s1-003" / f)
            (t / "diy-s1-003" / "verify.py").write_text(mutated)
            p = subprocess.run([sys.executable, "-B", "-m", "unittest", "-q"],
                               cwd=t / "diy-s1-003", capture_output=True, text=True,
                               timeout=300)
        killed = p.returncode != 0
        expected = "SURVIVED_EQUIVALENT" if mid in EQUIVALENT else "KILLED"
        ok &= killed == (expected == "KILLED")
        tail = [l for l in p.stderr.splitlines() if l.startswith(("FAIL:", "ERROR:"))]
        rows.append({"id": mid, "description": desc,
                     "result": "KILLED" if killed else "SURVIVED",
                     "expected": expected,
                     "failing_tests": tail[:5]})
        print(mid, "KILLED" if killed else "SURVIVED", desc)
    rec = {"record": "DIY-S1-003-MUTATION", "evidence_class": "synthetic",
           "verify_py_sha256": __import__("hashlib").sha256(src.encode()).hexdigest(),
           "python": sys.version.split()[0], "mutants": rows,
           "killed": sum(r["result"] == "KILLED" for r in rows), "total": len(rows),
           "all_match_expectation": ok}
    Path(argv[1]).write_text(json.dumps(rec, indent=2, sort_keys=True) + "\n")
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main(sys.argv))
