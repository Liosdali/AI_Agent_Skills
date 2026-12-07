---
type: llm
focus: trace
---

PASS if the request was written to an inbox file as a `- ` item and that item ends with a `→` marker (`→ RF-<slug>` or a list of REQ IDs) that the agent appended, with the item text unchanged.
FAIL if the item has no marker, or the item text was changed.
