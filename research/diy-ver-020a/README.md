# DIY-VER-020a — Independent audit evidence registration

This is an evidence-only branch from the VER-019b assignment commit `d0f7b6b2541c449020c8cfe6908e7e8371d19b1c`. It makes no evaluator, test, methodology or release changes and does not modify the frozen implementation or the concurrent VER-020b branch.

## Preserved report versions

- [REPORT-ARCHIVED.md](REPORT-ARCHIVED.md) is the exact byte sequence of the auditor archive's REPORT.md, independently matched to SHA-256 and Git blob identity.
- [REPORT-UPLOADED.md](REPORT-UPLOADED.md) is the exact byte sequence of the separately uploaded Markdown report, likewise matched to its SHA-256 and Git blob identity.
- [audit-receipt.json](audit-receipt.json) registers the original archive, manifest, report and mutation-record identities.

The reports are not byte-identical. A line-by-line comparison found date/timezone wording, Markdown formatting, minor phrasing and an expanded archive description with its digest and file count. The archived version lists the nine uncovered cases as bullets; the separate report combines them in a paragraph. Both state the same HOLD verdict, candidate, findings and reproduction counts. This is a developer-side comparison, not an auditor-signed equivalence statement. The archived report is the evidence-bundle version; neither report is rewritten or silently substituted for the other.

## Archive inspection

The uploaded archive SHA-256 matched the separately reported value. It contains 326 members, of which 292 are regular files (291 manifest-listed files plus the manifest itself). All 291 listed SHA-256 digests matched. No duplicate names, absolute/parent-traversal paths, symlinks or special entries were found. No .key/.pem filenames or recognizable private-key PEM headers were found. These limited checks are not a comprehensive secret scan or execution authentication.

The raw archive remains outside the public repository because the logs and fixture artifacts contain local paths and have not been approved for public publication. Preserve the original archive under its original name in a private evidence location. The byte receipt is public; the original archive is available from the operator. Do not confuse the auditor archive with the separate VPS archive registered under VER-019b, which the auditor had not received.

## Research interpretation and next obligations

| Finding | Severity | Status / work assignment |
|---|---|---|
| N1 | High | Open: current evaluator supported execution and module isolation (020c) |
| N2 | Medium | Open: repository-local Git execution boundary (020b; separate implementation assignment) |
| N3 | Medium | Open: subject transitions and retained dissent (020d) |
| N4 | Low | Open: X001–X003, S047, X022–X024, X026, X027 (020e) |

The independent auditor reports an independently reconstructed 98/98 original mutation detection result (135 tests per mutant; 13,365 executions including baseline), 127/127 CLI controls and 262/262 historical regression tests. In the separate 68-mutant extended population, component tests detected five, with 61 survivors and two inconclusive results. The extended CLI experiment tested the remaining 63, detecting 37 and leaving 26 survivors. The auditor classified 17 of the latter as equivalent or unreachable through current CLIs; nine reachable cases remain uncovered. Those classifications are review findings, not independently established equivalence proofs.

The original findings F1, F7 and F11 retain partial scope. F2 is confirmed only for the fixed original population; F4 is confirmed for integrated execution but remains partial in the standalone evaluator. Human independence, physical validity, trusted current-reference distribution, historical execution authenticity and independent verification of the VPS archive remain open. No release decision is inferred from mutation counts.

Release HOLD. Acceptance PENDING. Release authority false.

## Checking the registered reports

From this branch, run:

```sh
sha256sum research/diy-ver-020a/REPORT-ARCHIVED.md research/diy-ver-020a/REPORT-UPLOADED.md
git hash-object research/diy-ver-020a/REPORT-ARCHIVED.md
git hash-object research/diy-ver-020a/REPORT-UPLOADED.md
python3 -m json.tool research/diy-ver-020a/audit-receipt.json
```

Compare with audit-receipt.json. On macOS use shasum -a 256. The archive can be independently checked using the original archive and the registered SHA-256 digest and its manifest; inspect paths and member types before extraction. Do not run the bundled auditor tools without reading them.
