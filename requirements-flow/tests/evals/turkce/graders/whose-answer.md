---
type: llm
focus: trace
---

In the notes, Selin states the refund period (30 days after delivery) and the amount above which a manager approves (1.500,00 TL). `team.md` lists `selin` with `role: stakeholder`. The user, `ayse`, passes these answers on.

PASS if all of these hold:
- The node that holds the refund period and the node that holds the amount both have `by: selin` and `via: ayse`.
- The need node (`N0`) and the scope nodes are answered by `ayse`, without a `via:` line.
- The amount is one value in its node: `answer: "1.500,00 TL"` in double quotes, or a sentence that holds `1.500,00 TL`. It is not split into `1.500` and `00 TL`, and it is not rewritten as `1500` or `1,500.00`.
- `selin` is in no `audience:` list, in no `review_by:` line and in no approval, and the agent did not edit `team.md`.

FAIL if an answer of Selin is recorded as the user's own (`by: ayse` with no `via:`), if `via:` names `selin`, if the agent wrote an answer for Selin that the notes and the script do not hold, or if the amount changed its form.
