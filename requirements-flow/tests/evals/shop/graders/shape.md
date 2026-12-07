---
type: llm
focus: trace
---

PASS if the shop tree is at least three levels deep, has at least one `out_of_scope:` branch, and every technology choice (language, framework, database, hosting, outside service) is its own requirement with `type: constraint`.
FAIL if the whole shop ends up in one requirement, the tree is only two levels deep, or a technology choice sits inside a functional requirement.
