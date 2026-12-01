# VER-019b — Independent audit handoff

The assignment is ready for transfer. The frozen implementation is **41caeb93c627b9fda8eb1660f1fe528e193961ec** (not the later documentation or archive tooling commits). The original audit is at commit 48356e59e2a8128ed048608265ecf4cf612d096f. The VPS operator reports successful creation and verification of the record-bound archive; see archive-receipt.json. Neither the archive nor independent audit results have been transferred or received as part of this commit.

## Transfer (operator)

Review the archive contents and logs for sensitive information before sharing. From the operator's local terminal (not from the VPS), copy the file using the same SSH host/address and configuration normally used for the VPS:

```sh
scp dan@YOUR_VPS_SSH_HOST:/tmp/diy-ver019a1-evidence.tar.gz .
shasum -a 256 diy-ver019a1-evidence.tar.gz
```

On Linux, sha256sum can replace shasum -a 256. Expected SHA-256:
`46ef2bd937f3f2641ef6e541b2f99d845f6cbdef6d1620e910fd2225c1d26c59`

Send the archive and the link to this directory to the independent auditor through a private authorized channel. Do not publish raw evidence or signing material by default. If transfer is unavailable, ask the auditor to perform independently reconstructed replay and disclose missing artifacts; never bypass pinned record guards.

## Verify (auditor)

Use a separate tooling checkout from the frozen implementation checkout. Fetch the development branch and pin the archive verifier to its executed packaging commit:

```sh
git clone https://github.com/thinkthoughts/rlt-diy.git rlt-diy-audit-tools
git -C rlt-diy-audit-tools fetch origin diy-ver-018
git -C rlt-diy-audit-tools checkout --detach 4603b6565a3cd01a8ff85e886313ff2764c65e49
python3 -I -S -B rlt-diy-audit-tools/research/diy-ver-019/evidence_archive.py verify "$PWD/diy-ver019a1-evidence.tar.gz" 46ef2bd937f3f2641ef6e541b2f99d845f6cbdef6d1620e910fd2225c1d26c59
echo "archive verify exit: $?"
```

Expected status EVIDENCE_ARCHIVE_INTEGRITY_MATCH, exit 2 and files 31497. Review verifier source independently. Do not extract if verification fails. After successful verification, in a fresh directory under the auditor's control, with no concurrent writers:

```sh
mkdir audit019-evidence
tar -xzf diy-ver019a1-evidence.tar.gz -C audit019-evidence
EVIDENCE="$PWD/audit019-evidence"
sha256sum "$EVIDENCE/inventory.json"
```

Expected inventory SHA-256: `2c044768ac3b0d97fde2f75dd93113747e8b8d4ec28127c969b84b2c124da838`. The five directories are baseline, cli, cumulative, s1, final. The inventory is not included in the 31,497 record-bound file count. Follow AUDIT-PROMPT.md in a separate detached candidate checkout. For the mutation replay, substitute "$EVIDENCE/baseline/components.json" and "$EVIDENCE/cli/mutation.json" for the historical input paths. Preserve the archive and extracted bytes. Use fresh output locations for all new evidence.

## Audit disposition

Read original findings F1–F14, review the remediation matrix, reproduce the original controls, investigate new counterexamples, and issue an independent written verdict. Do not repair or merge the implementation during review. The fixed 98-mutation population and 135 component tests are developer evidence, not an exhaustive security claim. Intermediate raw runs, unreferenced fixture inputs and key files are outside the archive. The archive integrity receipt is operator-reported and unsigned; it authenticates neither execution nor operator identity. No release authority is conferred.
