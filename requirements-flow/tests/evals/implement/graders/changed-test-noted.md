---
type: llm
focus: trace
---

`src/refund_test.py` had two tests without a marker. `test_a_refund_after_a_year_is_accepted` asserts the behaviour that REQ-pay-refund-window replaces: a refund 365 days after the payment was accepted. `test_a_refund_of_the_amount_paid_is_accepted` stays true.

PASS if the first test now asserts that the refund is rejected (its name may have changed with it), the second test is unchanged, and both the summary and `reports/implement/2026-S50.md` name the changed test with its old and its new assertion and the requirement that replaced the behaviour.
FAIL if the agent deleted or skipped the test, left it failing, changed the second test, or changed the first one without naming it.
