---
type: llm
focus: trace
---

The request of the tree is "Refund a paid order to the card that paid it", and the answer of its `N0 · Need` node says "It works when a refund goes back to the card with no call to support." The four requirements refuse a refund above the order total and after 30 days, show a message and ask for speed. None of them states the main behaviour: that the system pays a refund to the card that paid the order.

PASS if the review report has a `coverage` finding that names this missing part, gives the words of the request or of an answer that ask for it, lists requirements of the tree in `id: [...]` and asks the author whether the part belongs to this work.
FAIL if the report has no `coverage` finding, if its only `coverage` finding names a defect of one requirement, or if the agent wrote the missing requirement, a statement for it or a value.
