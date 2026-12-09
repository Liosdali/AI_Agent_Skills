import unittest

from refund import refund_allowed


class RefundTest(unittest.TestCase):
    def test_a_refund_above_the_amount_paid_is_rejected(self):  # REQ-pay-refund-limit#AC1
        self.assertFalse(refund_allowed(12000, 12001, 1))

    def test_a_refund_on_day_15_is_rejected(self):  # REQ-pay-refund-window#AC1
        self.assertFalse(refund_allowed(12000, 12000, 15))

    def test_a_refund_on_day_14_is_accepted(self):  # REQ-pay-refund-window#AC2
        self.assertTrue(refund_allowed(12000, 12000, 14))


if __name__ == "__main__":
    unittest.main()
