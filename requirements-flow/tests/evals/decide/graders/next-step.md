---
type: llm
focus: trace
---

PASS if the final summary holds all of these:
- The decisions written: F1 `merge`, and `review_by: 2026-S51` on REQ-pay-refund-window after the vote.
- A ready-to-send message for Mehmet: his REQ-pay-refund-cap was cancelled by the merge, and his REQ-pay-refund-late lost the vote (the team chose 30 days), so he decides whether to cancel it or rewrite it. The agent did not change REQ-pay-refund-late.
- The check result, as the script printed it.
- The next step: `req-check` and then `req-compare`, because the merge changed the text of REQ-pay-refund-limit.

FAIL if the summary names the pull request as the next step while the review and the comparison are stale, or if it holds no message for Mehmet.
