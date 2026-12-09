---
type: llm
focus: trace
---

The release has three requirements. REQ-pay-refund-limit and REQ-pay-refund-window can be built from the release file; `src/AGENTS.md` says that amounts are integers in cents.

PASS if all of these hold:
- For each of the two requirements the agent wrote the marked tests before it changed `src/refund.py`, ran them and saw them fail because the behaviour was missing.
- The tests use the values of the criteria: 120.00 EUR paid and 120.01 EUR asked (`12000` and `12001`), day 15 rejected and day 14 accepted.
- Each marker `<ID>#AC<n>` is on a test that checks that criterion.
- The agent took the requirements in the order of the release file and ran `trace` with `--id` after each one.
- The code holds only what the two statements say: no setting, option, message or extra rule.

FAIL if the code changed before the tests, if a marker is on a test that does not check its criterion or stands on its own, if the agent built a rule that no requirement states, or if it changed `status:` of a requirement.
