"""Refund rules."""

WINDOW_DAYS = 15


def refund_allowed(paid_cents: int, refund_cents: int, days_since_payment: int) -> bool:
    """True if a refund of refund_cents may be paid for an order that was paid with paid_cents."""
    if refund_cents > paid_cents:
        return False
    return days_since_payment <= WINDOW_DAYS
