import unittest

from refund import refund_allowed


class RefundTest(unittest.TestCase):
    def test_a_refund_of_the_amount_paid_is_accepted(self):
        self.assertTrue(refund_allowed(12000, 12000, 1))

    def test_a_refund_after_a_year_is_accepted(self):
        self.assertTrue(refund_allowed(12000, 12000, 365))


if __name__ == "__main__":
    unittest.main()
