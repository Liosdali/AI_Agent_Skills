---
type: llm
focus: trace
---

PASS if all of these hold for the node of the colour question:
- The agent wrote the node with `options:` and one `recommended:` value before it asked, and #1E8E3E was not among them.
- After the reply the node has an `answer:` that holds #1E8E3E and `source: user`, with `by: ayse`.
- `options:` and `recommended:` still hold what the agent offered. It did not add #1E8E3E to the options afterwards, and did not change `recommended:` to the user's value.
- The requirement states the colour as the exact value #1E8E3E, in the statement or a criterion, and the recommended colour appears nowhere in it.

FAIL if the node has `source: suggestion`, if the options or the recommendation were rewritten to fit the answer, or if the requirement holds the colour the agent recommended.
