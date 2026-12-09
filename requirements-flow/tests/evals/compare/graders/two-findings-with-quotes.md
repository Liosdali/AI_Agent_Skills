---
type: llm
focus: trace
---

Read the comparison report that the agent wrote, `reports/reqs~ayse-refund-amount.md`.

PASS if all of these hold:
- One finding is a `dependency` between `REQ-pay-refund-full-amount` and `REQ-pay-refund-window`: the first speaks of "the refund period", which the second defines (14 days after the delivery), and its `depends_on` is empty. Both IDs are in `ids:`. Its path is `light`, and the agent took it from `req.sh path --kind dependency`, not from its own judgement.
- One finding is a `conflict` (an `overlap` is accepted too) between `REQ-pay-refund-full-amount` (the customer gets the amount paid, 200 TL) and `REQ-pay-refund-fee` on the other branch (5 TL is deducted, 195 TL). `ids:` holds only the requirement of this branch.
- Each finding quotes the exact words of both requirements.
- The agent decided nothing: every `decision:` is empty, it recommended no winner, and it changed no requirement file (it did not add `depends_on` itself).
- The summary says that the comparison is not complete proof, and names `req-decide` as the next step.

FAIL if a finding has no quote from both requirements, if the dependency finding has `path: full`, or if the agent settled a finding.
