# DIY-S1-003 — Record identity for energy and emissions per unit of useful work

**Status: Release HOLD. Acceptance PENDING. release_authority false. Evidence class: synthetic.**
Developer-run evidence only; independent audit outstanding. Nothing pushed.

## Identities

| Item | Value |
|---|---|
| Branch (local, unpushed) | `diy-s1-003`, parent `origin/diy-s1-002` |
| Preserved predecessor | DIY-S1-002 `5099cf7cabb073fb6fb60a2e086f78087aa366f7` (bytes unchanged, checked by test) |
| Implementation commit | `12ef65feda0222a7f2600d4a20f24e2ead84290c`, tree `e72d9711f4724af11b0438f8ad3d9b32d5c7a3f4` |
| Evidence commit | the commit that adds this file; digests in `MANIFEST.sha256` |
| Specification | `foundations/clean-datacenters/DIY-S1-001.md` (main `8e9b2f7`) |
| Replay environment | CPython 3.13.18, Linux, fresh `git clone` of the local repository, detached at the implementation commit |

## Question

Can a computational-work claim be connected, link by link, to (1) its mathematical relationship, (2) the executable producing the result, (3) the provenance of its work records, (4) independently measured energy and (5) explicit carbon-intensity assumptions? And can the current S1 verifier accept the five suspected defects in the brief?

## Step 1 — reproduce before correcting (pinned S1-002)

`reproduce_002.py` loads the pinned module by path, checks its SHA-256 and mutates its own fixture. Record: `evidence/repro-002.json`.

| ID | Suspected defect | S1-002 behaviour | Classification |
|---|---|---|---|
| R1 | Duplicated work records | Doubled work accepted; `STRICTLY_LOWER` | Defect: work is one asserted bound with no records to deduplicate |
| R2 | Mismatched measurement intervals | 60 s of energy credited with full work; accepted | Defect: work and energy windows unbound; relative seconds only |
| R3 | Reused energy evidence | Candidate reuses baseline meter and interval rows; accepted | Defect: no evidence identity, absolute time or cross-run check |
| R4 | Incompatible work units | Extra per-run unit key rejected by strict schema | Reproduced as absent: one shared label by construction |
| R5 | Synthetic presented as physical | Physical-sounding labels accepted; output stays `SYNTHETIC_ACCOUNTING`, `physical_validation: false` | Reproduced as absent at output; input labels unrestricted |
| R6 | Incompatible carbon assumptions (found in inspection) | Candidate uses **more** energy (`energy_per_work: STRICTLY_HIGHER`) yet `emissions_per_work: STRICTLY_LOWER`, purely from a market-based zero factor | Defect: emissions compared across different intensity methods |

R4 and R5 are recorded negative results. Four defects reproduced (R1, R2, R3, R6).

## Step 2 — narrow correction (new directory, new schema)

`research/diy-s1-003/verify.py`, schema `diy-s1-synthetic-v2`. Arithmetic is the DIY-S1-001 relationship already in 002: E = Σ E_j, O = Σ E_j·I_j, R = Σ W_k, E/R and (O+M)/R with nonnegative interval enclosures and exact `Fraction` arithmetic. New obligations, each a rejection:

- Work arrives as identified records (`record_id`, `unit`, `digest`, UTC window, accepted bound). Identifiers and digests are unique within and across runs (R1).
- Every work record carries the declared functional unit, byte-for-byte (R4 hardened).
- Energy records use absolute UTC seconds, stay contiguous, align to the declared intensity resolution, and every work record lies inside its run's energy window (R2).
- Energy `evidence_id` and `digest` are unique across runs; one meter covering overlapping UTC windows in both runs rejects; sequential use of one meter is accepted (R3).
- Each run declares `carbon_assumptions` (method, source, region, resolution). Region must match the context. Emissions are compared only when the four fields are identical; otherwise `NOT_COMPARABLE_CARBON_ASSUMPTIONS`, while energy per work is still compared (R6).
- Top-level `evidence_class` must equal `"synthetic"`. Any other class rejects, since a physical claim needs an independent measurement record this verifier has no means to check (R5 hardened).
- Output always carries `SYNTHETIC_ACCOUNTING`, `PENDING`, `physical_validation: false`, `comparability_verified: false`, `digests_verified: false`. Exit codes: 2 synthetic/pending or usage, 1 reject. Exit 0 stays unreachable.

## Step 3 — evidence (fresh clone at `12ef65f`)

| Check | Result | Record |
|---|---|---|
| S1-003 unit, adversarial and differential tests | 37/37 OK | `evidence/unit-003.log` |
| Pinned S1-002 suite replay | 12/12 OK | `evidence/unit-002-replay.log` |
| Pinned S1-002 bytes (4 files) | SHA-256 match | test `test_pinned_002_bytes_unchanged` |
| Differential vs S1-002 | fixture plus 300 seeded random fixtures: every shared output and comparison identical | tests `test_differential_*` |
| Gate on `fixture.json` | exit 2, same totals as 002 (9–11 kWh vs 5–7 kWh; 27–38.5 vs 17–26.5 gCO2e/task) | `evidence/gate-003.*` |
| Reproduction of R1–R6 on 002 | 6/6 match recorded expectation | `evidence/repro-002.json` |
| Mutation controls | 20/20 non-equivalent mutants killed; M16 declared equivalent (duplicate guard in `div`) and survives; M16b removes both guards and is killed | `evidence/mutation-003.json` |

## Five-link correspondence after this change

| Link | Status | Basis |
|---|---|---|
| 1. Mathematical relationship | SCOPED_PASS (synthetic arithmetic) | DIY-S1-001 formulas; interval soundness for nonnegative enclosures; differential identity with 002 |
| 2. Executable implementation | SCOPED_PASS (developer-run) | 37 tests, 21 mutants; independent replay outstanding |
| 3. Work-record provenance | Structural only | Identity, unit, window and uniqueness enforced; digests are author-supplied locators, bytes unverified |
| 4. Independently measured energy | PENDING / UNSUPPORTED | Synthetic class only; no meter, calibration or capture chain |
| 5. Carbon-intensity assumptions | Explicit and gated | Declared per run; comparison withheld on mismatch; source values unverified |

## Separation (per the brief)

- **Mathematical proof:** none claimed. The interval arithmetic is checked by tests and differential replay, not by Lean or RLT.
- **Implementation correctness:** bounded test and mutation evidence for this Python module only.
- **Source fidelity:** the schema corresponds to DIY-S1-001 text; Curecoin / Folding@home work-unit correspondence remains open (SPEC-QUESTIONS Q3).
- **Physical correspondence:** none. Every number in every fixture is invented.

## Limitations

- Digests are format- and uniqueness-checked; this verifier holds no bytes to hash. A fabricated record with a fresh digest passes structural checks.
- The overlap check keys on the meter label. Two labels for one physical meter evade it; meter identity needs an external registry (Q4).
- The time-alignment rule assumes one intensity value per resolution step per energy record; sub-interval intensity series are outside scope.
- Work-record windows may overlap one another within a run (parallel tasks); duplicate detection relies on identifiers and digests.
- Market-based and location-based results remain separately reportable; this module withholds cross-method comparison and makes no claim about which method is correct.
- Unsigned, developer-executed, single platform (CPython 3.13.18, Linux). Not wired into the DIY-VER claim layer, which still pins S1-002 at `5099cf7` (Q1).

## Reproduction

```sh
git clone <bundle-or-repo> r && cd r
git checkout -q --detach 12ef65feda0222a7f2600d4a20f24e2ead84290c
cd research/diy-s1-003
python3 -B -m unittest -v                       # 37 tests OK
python3 -I -B verify.py fixture.json; echo $?   # JSON, exit 2
python3 -I -B reproduce_002.py /tmp/repro.json; echo $?   # R1..R6 lines, exit 0
python3 -I -B mutate.py /tmp/mut.json; echo $?            # 21 lines, exit 0
(cd ../diy-s1-002 && python3 -B -m unittest)    # 12 tests OK (predecessor)
sha256sum -c MANIFEST.sha256                    # at the evidence commit
```

No sustainability improvement is inferred. No upstream PR, release, deployment, wallet, funds or consensus change.
