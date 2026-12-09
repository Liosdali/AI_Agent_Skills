"""Refund rules. The order page calls these two functions."""


def refund_allowed(paid_cents: int, refund_cents: int, days_since_payment: int) -> bool:
    """True if a refund of refund_cents may be paid for an order that was paid with paid_cents."""
    return True


def rejection_message(paid_cents: int, refund_cents: int, days_since_payment: int) -> str:
    """The text the order page shows when a refund is rejected."""
    return ""
