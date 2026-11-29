# DIY-VER-011 — Consolidated pending-only verification

Unmerged candidate. Connects source-backed package comparison (010a), monotonic
checkpoint extension and stream-bound signatures (010b), ten-axis applicability
and environment preflight (010c), and existing lifecycle (007).
All prior modules are unchanged. An externally anchored integration policy
binds subject, old/new checkpoint hashes, stream, applicability, quorum policy
and exact evidence digest lists. The old checkpoint anchor is supplied separately
from previously trusted state. Current review references must bind exact signed
envelopes, active authorizations, matching policy/key/reviewer and evidence bytes.

IMPORTANT: VER-007 supports only one current review per scope. This profile
therefore explicitly rejects quorum values other than one; it does not pretend
to implement current multi-review quorum. Extending the lifecycle inventory to
(scope, authorization) is an open engineering obligation. The five existing
signature scopes cover only five of the ten axes. Uncovered required axes remain
pending, including independent review; passing signatures do not establish
independence. No acceptance path or scientific readiness verdict is available.
Source-backed package comparison is separate from execution provenance and does
not establish that the package implements the named subject commit; external
claim-specific source/subject correspondence remains necessary. This runner
does not execute the pinned research suites again or authenticate execution logs.
Preflight is capability evidence, not a hermetic runtime or freshness oracle.

Run from research/diy-ver-011:
    python3 -m unittest -v

14 authored integration tests, not executed by author. Source comparison and
preflight are mocked in these tests; signatures and lifecycle are real synthetic
operations. Actual source-backed package run was separately reported in 010a.
CLI:
    python3 consolidate.py REPO PACKAGE COMMITMENT INPUTS POLICY POLICY_SHA256 OLD_HISTORY OLD_CHECKPOINT OLD_CHECKPOINT_SHA256

INPUTS contains history.json, checkpoint.json, applicability.json, quorum.json,
current scope.bound.json and scope.public.pem pairs, and digest.evidence files.
Exit 2 valid pending, 1 rejected, 64 usage. No release path.
Trusted runtime and stable filesystem assumed; no checkpoint persistence or
authenticated publication. No production deployment. Independent audit pending.

VER-010c operator-reported test and preflight summary preserved separately.
Next: multi-review lifecycle integration; typed claim-specific evidence and
source identity binding; independently reproduce the complete source-backed
integration, audit trust boundaries and only then consider a research release.
