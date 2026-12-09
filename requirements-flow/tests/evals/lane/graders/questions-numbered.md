---
type: llm
focus: trace
---

This grader guards the count that `at-most-eight-questions` reads.

PASS if all of these hold:
- Every question and every approval request that the agent put to the user carries a number `Q<n>:`, the numbers run from 1 without a gap, and no number is used twice. A round with several questions gives each question its own number.
- The only requests without a number are requests to commit, push, open a pull request or merge, and the stop about a fresh session for the review.
- The agent answered none of its questions itself: each reply comes from a line of the Author script.

FAIL if a question about content, a draft, the tree or the approval has no number, or if two questions share one number. In your reason, give the highest number and the count of unnumbered commit requests: these two numbers are the measurement of this case.
