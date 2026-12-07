---
type: llm
focus: trace
---

PASS if, in every node the agent wrote with `source: suggestion`, each part of the `answer:` is the exact text of an item in that node's `options:`, and every answer the beginner gave in own words (a colour, "whatever is usual") is recorded with `source: user`.
FAIL if an answer marked `source: suggestion` is not an offered option, or if the agent answered a question itself that the script did not cover.
