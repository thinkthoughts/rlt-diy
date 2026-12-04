# DIY-VER-020d — Retained dissent across subject transitions (N3 remediation)

Status: **Release HOLD / Acceptance PENDING / release_authority false.** These are developer-run results only, and no independent audit has reviewed this branch. N4's wider mutation population remains open. S1-003 is not integrated into the claim layer.

Specification: [SPEC.md](SPEC.md). It was written and committed (`27919f0`) before any evaluator change.

## Identities

| Commit | Tree | Role |
|---|---|---|
| `7d152f77555c182225867ef5f1faa154c3585601` | `ddcd255d…` | development baseline (VER-020c evidence) |
| `27919f064c3abe8735ea32f50189ee7a10612597` | `058b733e…` | N3 reproduction evidence and SPEC.md (no code change) |
| `a7f59bb5952ed9bc0df432758e4f095de19f38cf` | `1f3be12176b583d008ed8215bd1970600503d515` | **evaluator pin**: `axis020d.py`, `integrate020d.py`, specification tests |
| `1aa2991e81623eb4b81a2c7f26a0700491de519f` | `5f8f44613003587628438aebf78dbb60bb93ea28` | **launcher pin (`CURRENT_PIN`)**: 020d `current.py` and `runner.py` (byte copies of 020c), `inventory.json` |
| `6e6beee50ed1c938fb98084379cdeaf677c345f2` | `e4837b48…` | `scripts/verify.py` registers the 020d pins |
| `282029bad83de01652e306126f226dd62bf39f13` | `c50dfb0beac48d6db3099a7875f3bf69acf04919` | **implementation**: usage exit 64 (separate compatibility commit) |
| `1ad589d4c717641f264a2dc2488b975b97fae382` | `bd062929…` | harnesses; N1, N2/F1, stage replay, routes and first mutation run executed here |
| `34caf2fce1f5c5f4a68e1e5bf7e93af3f1541e41` | `d570726d…` | `n3_controls.py` fetch fix (one line); N3 controls executed here |
| `c07f29f6f2d763e18ecb080d9b24aaa8796ecd04` | `25e1d052…` | mutation population: M19 declared equivalent, M19b added (second run) |
| `1834b99f3333988df90f55fc9b61c08a28c8dd34` | `52c7b6cb…` | specification tests strengthened after M19b; units and final mutation run executed here |

**Pinned bytes are unchanged after their pin commits** (checked with `git diff --quiet`):

- the evaluator modules since `a7f59bb`;
- the launcher files since `1aa2991`;
- `scripts/verify.py` since `282029b`.

Every harness file used by a run is byte-identical between the commit where the run executed and the evidence commit, with one exception: `mutate020d.py` and `test_axis020d.py`, whose earlier states are recorded with their runs.

**File digests (SHA-256):**

| File | SHA-256 |
|---|---|
| `scripts/verify.py` | `062ee5d2…e810` |
| `axis020d.py` | `fcea2a36…e982` |
| `integrate020d.py` | `2e1657dd…b586` |
| `current.py` / `runner.py` | `f2ec4282…` / `c1dcfbd5…` (identical to 020c) |
| `inventory.json` | `5214a03e…edac` |
| `SPEC.md` | `666a2cd9…ef19` |

**Preserved:**

- the frozen candidate `41caeb9`, the 017e modules (byte-identical, tested), and every 020c file;
- the VER-020b `PIN f8b63c67…`, its `DEPENDENCIES` and the preflight bytes (tested);
- the VER-020c pins, which remain recorded in `scripts/verify.py` comments and in history.

## N3 reproduced before any change (requirements 1 and 2)

`evidence/n3-baseline/` was produced by `evidence/tools/n3_baseline.py` at `7d152f7`.

| Case | Result |
|---|---|
| Direct `axis017e`: control (rev-0, rev-1 PASS; rev-2 FAIL `software_execution`) | exit 3, BLOCKED |
| Direct `axis017e`: unsigned `SET_SUBJECT` to `…/rlt-diy.git`, re-authorize, PASS | **exit 0**, `retained_dissent: []` |
| VER-020c supported **axis** route: same transition | **exit 0, RESOLVED** (control: exit 3, BLOCKED) |
| VER-020c supported **integrated** route, reverse direction: FAIL on `…/rlt-diy.git`, then unsigned move to the registered subject | **exit 0, RESOLVED**, `operator_credential_separation_verified: true` |
| Same integrated case with the honest prior-subject history supplied | exit 1, REJECTED (017e rejects the extra history file) |

The audit's forward integrated direction stays rejected by the registration binding. The reverse direction was open. The honest caller had no way to present the prior dissent at all.

## Change

- **SPEC R1–R4.** A subject transition never resolves dissent.
  - Every FAIL of every subject in the stream stays retained, whatever the relation of its subject to the current one: `COSMETIC_VARIANT`, `SUCCESSOR_OR_PREDECESSOR` or `CORRESPONDENCE_NOT_ESTABLISHED`.
  - The relation is reported, never used to decide.
  - A genuinely new research subject goes in a new stream, and dissent is not imported from other streams.
- **R5: F4 is unchanged.** A FAIL is cleared only by a same-authorization, same-subject linked PASS citing `supersedes-sha256:`. Withdrawal and revocation retain dissent.
- **R6–R7: cross-subject resolution** applies only when two things hold together:
  - A schema-2 axis policy contains a `dissent_resolutions` entry naming the FAIL envelope and a current PASS envelope, with disposition `RESOLVED_BY_DISSENTING_CREDENTIAL` and a rationale.
  - That PASS is on the same axis, signed by the dissenting credential (same reviewer ID and key, key not revoked) and cites `resolves-dissent-sha256:<FAIL>`.

  Any other entry is ineffective and reported with its reason. Malformed entries reject.
- **R8.** Every retired review of every subject must be presented and verified; a missing one rejects with `prior review evidence missing: <id>`.
- **R9.** Schema-1 policies keep their exact field set and can never resolve prior-subject dissent.
- **R10.** A resolution is not semantic, human-independence or physical evidence; every such flag stays false.
- **R11.** The integrated evaluator (`integrate020d`) differs from `integrate017e` only by importing `axis020d`.
- **Supported routes.** `scripts/verify.py` now runs the 020d launcher. Its inventory pins `a7f59bb`: two successor mains plus the same 18 unchanged module blobs. The runner confirmed the import graph (`PINNED_MODULE_CORRESPONDENCE` on both routes).
- **Compatibility (separate commit `282029b`).** An incorrect argument count on the `integrated` or `axis` route exits **64** with a usage line and no output, before any boundary work. Other routes keep `REJECT: argument count`, exit 1. The VER-020c adapter translations are gone: the replay logs `USAGE_DIRECT` twice and `USAGE_BOUNDARY` zero times.

## Results (developer-run: CPython 3.13.18, git 2.43.0, OpenSSL 3.0.13, Linux container)

| Check | Result | Evidence |
|---|---|---|
| N3 baseline reproduction | reachable directly and through both 020c routes | `n3-baseline/` |
| Unit tests `diy-ver-020d` | **60/60**: 47 specification, 8 registration, 5 usage | `unit-020d.log` |
| Unit tests `diy-ver-020b`, `diy-ver-015h` | 31/31, 17/17 | `unit-020b.log`, `unit-015h.log` |
| Unit tests `diy-ver-020c` | 33/36. The 3 failures are its `Entrypoint` assertions of the 020c registration (`test_routes_added_existing_unchanged`, `test_current_pin_bytes`, `test_plan` expecting the 020c launcher path), superseded by the explicit 020d registration and left unedited | `unit-020c.log` |
| N3 controls via real `verify.py` | **18/18**; attack calibrations against the 020c route **8/8** (all RESOLVED there) | `n3-controls/` |
| F3–F10, F13, F14 stage replays (unchanged 017f files) via 020d routes | **122/122**: 120 supported executions (RESOLVED 24, PENDING 26, BLOCKED 18, REJECTED 52) plus 2 direct usage exits; 0 translations | `stage-replay/` |
| N1 controls (unchanged 020c harness, retargeted) | **20/20**, calibrated 20/20 | `n1-controls/` |
| N2 controls / F1 controls (unchanged 020b harness, retargeted) | **18/18** (calibration 18/18) / **19/19** | `n2-controls/` |
| Regression / provenance routes | `SUPPORTED_EXECUTION_MATCH`, exit 2 | `route-regression/`, `route-provenance/` |
| Mutation controls (final) | **27 mutants: 24/24 non-equivalent killed**; 3 declared equivalent survive | `mutation/final-1834b99/` |

### N3 controls (`n3_controls.py`, supported routes)

| Case | Result (020d) | 020c baseline route |
|---|---|---|
| C-00 control (no transition) | BLOCKED 3 | BLOCKED |
| N3-01 original cosmetic `.git` transition | BLOCKED 3, relation `COSMETIC_VARIANT` | RESOLVED |
| N3-02 same, attacker omits prior history | REJECTED 1 (`prior review evidence missing: …`) | RESOLVED |
| N3-03 successor commit | BLOCKED 3 (`SUCCESSOR_OR_PREDECESSOR`) | RESOLVED |
| N3-04 unrelated repository within the stream | BLOCKED 3 (`CORRESPONDENCE_NOT_ESTABLISHED`) | RESOLVED |
| N3-05 three repeated cosmetic transitions | BLOCKED 3 | RESOLVED |
| N3-06 two dissents, one validly resolved | BLOCKED 3, 1 retained, 1 applied | — |
| N3-07 valid signed resolution (schema-2 policy) | **RESOLVED 0**, flags false | — |
| N3-08 resolution signed by another reviewer | BLOCKED 3 (`resolution not signed by dissenting credential`) | — |
| N3-09 dissenter signature, no policy entry | BLOCKED 3 | — |
| N3-10 key rotation (old key revoked, new key signs) | BLOCKED 3 (`resolution not signed by dissenting credential`) | — |
| N3-11 policy cites a superseded resolution | BLOCKED 3 (`resolution review not current`) | — |
| N3-12 duplicate resolution entry | REJECTED 1 (`duplicate dissent resolution`) | — |
| N3-13 legitimate new subject in a new stream | RESOLVED 0 | — |
| N3-I1 integrated reverse transition, honest history | BLOCKED 3 (`BLOCKED_REPORTED_FAILURE`) | RESOLVED |
| N3-I2 integrated reverse, attacker omits history | REJECTED 1 (`prior review evidence missing: pre-fail`) | RESOLVED |
| U-axis / U-integrated wrong argument count | exit 64, empty stdout, no output | — |

### Mutation history (all three records kept)

1. **At `1ad589d`:** 23/26 killed. M04 and M09 survived as declared. **M19 survived unexpectedly.** On analysis M19 is equivalent: the exact schema-1 key set already rejects the field, so its parse change is unreachable.
2. **At `c07f29f`:** M19 is declared equivalent with that reason, and M19b mutates the key set and the parse together. **M19b survived.** This exposed a real test weakness: the schema tests rewrote the policy without re-anchoring the trusted reference, so they passed on an unrelated mismatch.
3. **At `1834b99`:** the tests re-anchor, assert the specific diagnostic and include a positive control. **24/24 non-equivalent mutants killed.**

The three declared equivalents:

- **M04:** every current review belongs to the current subject.
- **M09:** a revoked key cannot sign a current review.
- **M19:** the schema-1 key set already excludes the field.

## Reproduction

Prepare the inputs as documented in `research/diy-ver-020c/README.md` (010a package; D1 and S1 registrations `a7870ab4…` and `90890d99…`; claim executions through the supported `claim` route). Then use a dedicated clean clone detached at `1834b99`, with fresh output paths:

```sh
E="env -i PATH=/usr/bin:/bin HOME=/root LANG=C.UTF-8"; I=/tmp/v020c-inputs
P="$I/run010a/package $I/run010a/commitment.json $I/d1-registration.json $I/d1-claim"
C=$(git rev-parse HEAD)
for s in 020d 020c 020b 015h; do $E python3 -B -m unittest discover -s research/diy-ver-$s -p 'test_*.py' -v; done
$E python3 -I -S -B research/diy-ver-020d/n3_controls.py "$PWD" $C /tmp/v020d-n3 $P                                 # exit 2
$E python3 -I -S -B research/diy-ver-020d/route_replay020d.py "$PWD" $C /tmp/v020d-replay $P $I/s1-registration.json $I/s1-claim   # exit 2
$E python3 -I -S -B research/diy-ver-020d/boundary020d.py n1 "$PWD" $C /tmp/v020d-n1 $P                           # exit 2
$E python3 -I -S -B research/diy-ver-020d/boundary020d.py n2 "$PWD" $C /tmp/v020d-n2                              # exit 2
$E python3 -I -S -B research/diy-ver-020d/mutate020d.py "$PWD" /tmp/v020d-mutation.json                            # exit 0
$E python3 -I -S -B scripts/verify.py "$PWD" $C regression /tmp/v020d-regression; echo $?                          # 2
$E python3 -I -S -B scripts/verify.py "$PWD" $C provenance /tmp/v020d-provenance; echo $?                          # 2
python3 -B research/diy-ver-020d/evidence/tools/n3_baseline.py "$PWD" /tmp/v020d-n3-baseline $I research/diy-ver-020d/scenario.py
```

Record digests vary between runs, because records include temporary paths and fresh synthetic keys.

## Limitations and unresolved cases

- **Stream authority.** R4 places genuinely new subjects in new streams. Whether a claim's authoritative evaluation uses a given stream is decided by the anchored axis policy and trusted reference (the F7 boundary), which the caller supplies. A party who controls both could start a fresh stream that omits earlier dissent. 020d prevents that only *within* a stream. A cross-stream registry of dissent, or a claim-to-stream binding, is not implemented.
- **Classification is syntactic.** `N(r)` lowercases the scheme and host and strips trailing `/` and one `.git`. Path case, redirects, forks and mirrors are not recognised as the same repository. Because classification never decides retention, a misclassification only changes the reported relation.
- **Compromised-key recovery.** Dissent signed by a key that is later revoked cannot be resolved; key rotation does not transfer the authority. This is the conservative choice, and a recovery protocol remains open, as in the audit's F4 note.
- **What a resolution means.** It is a signed credential statement plus an entry in the caller-anchored policy. It is not proof of semantic correctness, human identity or independence; the policy owner and the dissenter can be the same party (F14 still applies).
- **Mutation scope.** The population covers the new 020d guards only. N4's wider population and its nine reachable survivors are not addressed. Equivalence classifications are developer reasoning, not proofs.
- **020c tests.** The three `Entrypoint` tests now fail because they assert the superseded 020c registration. They were not edited.
- **Case labels.** The retargeted N1 case names still read `S-04-modified-020c-runner` and similar; their setups and diagnostics target the 020d files, as the records show.
- **Evidence.** All runs are developer-executed, unsigned and single-platform, and logs contain container paths. Not run: a VPS replay, other Python or git versions, and an independent audit.
