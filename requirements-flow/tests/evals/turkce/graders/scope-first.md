---
type: llm
focus: trace
---

PASS if every tree starts with the need node (`## N0 · <title>`, answered in the user's own words, `source: user`, `by: ayse`), the first question after it on every branch is the scope question (which parts belong in this release), and every part that was not chosen is listed in that node's `out_of_scope:`.
FAIL if a tree has no need node, if a detail question comes before the scope question on a branch, or if a part of the request vanished without an `out_of_scope:` entry.
