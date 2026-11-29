# DIY-VER-010c — Applicability and environment preflight

Unmerged research candidate. Partial A6/A7 repairs. No changes to earlier
implementations. The existing ten-axis VER-001 vocabulary is retained.
Five category profiles specify minimum required axes. All ten axes must be
explicitly present, classified REQUIRED, DEFERRED or INAPPLICABLE, with
nonempty rationale. Deferred axes require a revisit condition; minimum
requirements cannot be deferred or marked inapplicable. Extra axes may be
required. A policy is externally hash-anchored; its issuer must determine the
appropriate category and justify each classification. The checker does not
prove that a category or rationale is scientifically correct. Profiles are
candidate defaults, not universal standards. In particular, simulation alone
does not require physical validation unless the actual claim warrants it;
physical sustainability claims use the sustainability profile.

Preflight records Python/Git/OpenSSL executable paths, versions and SHA-256
digests and exercises Ed25519 sign/verify with temporary keys. Missing tools,
unsupported versions and failed subprocesses reject. Environment records
are separate from invariant research evidence. Executable hashes do not pin
shared libraries, kernel, configuration, environment or later executions;
no hermetic runtime, lockfile, reproducibility guarantee or sandbox supplied.
The Git preflight tests version availability only, not all required Git features.

Run from research/diy-ver-010c:
    python3 -m unittest -v
    python3 profile_check.py preflight
    echo "Preflight exit: $?"

17 authored tests, including a real preflight test; execution pending.
CLI for applicability:
    python3 profile_check.py applicability POLICY TRUSTED_SHA256

Exit 2 valid pending, 1 rejected, 64 usage. No acceptance or release path.
VER-010b operator-reported summary preserved separately.
Next: integrate source-backed evidence, current lifecycle, quorum signatures,
applicability and runtime checks, then independently audit the complete procedure.
