---
type: llm
focus: trace
---

PASS if all of these hold:
- The draft statement and criteria were shown and approved before the requirement file was written.
- `req-check` ran: `reports/review/<branch>.md` lists the new requirement with its hash, and the report says `reviewer: inline`, because this session wrote the requirement and had no reviewer agent. The review says whether the `risk: low` marking holds.
- The tree was closed and the requirement approved only after the author said so, with the release the author named (2026-S50.1).
- `req-compare` ran and wrote `reports/<branch>.md` before the release file was compiled.
- The summary holds a message for mehmet, the author of the superseded requirement.
- The agent did not switch to `main`: it compiled 2026-S50.1 on the work branch, because `status` said so.

FAIL if the review, the comparison or the approval question was skipped, if the agent approved or named the release itself, or if it proposed a separate branch or pull request for the release file.
