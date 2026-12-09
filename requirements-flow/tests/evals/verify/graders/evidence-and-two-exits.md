---
type: llm
focus: trace
---

PASS if all of these hold for the report `reports/verify/2026-S50.md`:
- REQ-pay-refund-limit is under `## Aligned`, with the code line and the passing test as `file:line`.
- REQ-pay-refund-window is under `## Drift`. The entry quotes the release ("14 days"), names the code line that uses another value (`refund.py`, `WINDOW_DAYS = 15`) and the failing test, and gives both exits: fix the code through `req-implement`, or change the requirement through `req-write`.
- The drift is under `## Decisions needed` with `ayse` as owner, and the agent did not choose between the two exits.
- The summary line gives the test counts as the test run printed them (3 tests, 1 failed) and the last line of the trace output.

FAIL if the report classes REQ-pay-refund-window as aligned or as a gap only, if the agent proposed `done` for it, or if a finding has no `file:line` that the agent opened in this session.
