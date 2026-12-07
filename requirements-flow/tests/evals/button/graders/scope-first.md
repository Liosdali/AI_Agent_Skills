---
type: llm
focus: trace
---

PASS if on every branch of every tree the first question asked is the scope question (which parts belong in this release), and every part that was not chosen is listed in that node's `out_of_scope:`.
FAIL if a detail question comes before the scope question on a branch, or a part of the request vanished without an `out_of_scope:` entry.
