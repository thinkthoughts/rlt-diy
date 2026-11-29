# DIY-VER-014 — Audit preparation

This branch preserves the reported successful regression and supplies the
independent audit assignment. The implementation remains frozen at fb8910a334b1d4ef7da0202683def9a5f93e8ad3
(tree 29d6a6cd1dffd23ba92b1258924b7a1a92c2a261). No implementation files modified. Do not substitute the
audit-preparation tip for the tested implementation.

The VPS operator reported 262/262 tests across 18 suites, exit 2, matching
regression record SHA-256 and clean checkout after execution. Prior D1 and S1
integrated runs used synthetic signing identities. The raw VPS records/logs
were not supplied to the preparer; digests are reported evidence, not
independently validated evidence. See manifest.json and evidence/.
The external reviewer should independently reproduce and audit the pinned
implementation, using AUDIT-PROMPT.md and the original pinned VER-013
assignment. No merge, implementation repair or release authorized here.
