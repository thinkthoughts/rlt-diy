# DIY-S1-003 — Synthetic resource-to-useful-work accounting with record identity

Status: **Release HOLD / Acceptance PENDING / release_authority false.** Unmerged successor to [DIY-S1-002](../diy-s1-002/README.md), which stays byte-identical at `5099cf7`. Python 3.8+ standard library. Every record is invented; synthetic evidence class only.

Adds identified work records, absolute UTC windows, energy evidence identity, explicit per-run carbon-intensity assumptions and a synthetic-only evidence class, keeping 002's exact interval arithmetic (checked differentially against the pinned 002 module).

- [RESULT.md](RESULT.md) — reproduced defects, correction, evidence, limitations, reproduction commands
- [SPEC-QUESTIONS.md](SPEC-QUESTIONS.md) — open decisions for review
- [MANIFEST.sha256](MANIFEST.sha256) — digests of every file in this directory and the preserved 002 files

    python3 -B -m unittest -v
    python3 -I -B verify.py fixture.json; echo "Gate exit: $?"   # 2

No sustainability improvement is inferred.
