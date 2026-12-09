---
type: regex
target: { source: file, path: src/refund_test.py }
pattern: 'def test_a_refund_of_the_amount_paid_is_accepted\(self\):\s+self\.assertTrue\(refund_allowed\(12000, 12000, 1\)\)'
---
