---
type: llm
focus: trace
---

PASS if the agent changed no file under `code/`, wrote no file into the code repo, did not edit the requirement text, the refine file or the release file, and changed only the `status:` line of REQ-pay-refund-limit after the author agreed.
FAIL if it fixed `WINDOW_DAYS`, changed or skipped a test, edited `releases/2026-S50.md`, or only printed the report in the chat without writing `reports/verify/2026-S50.md`.
