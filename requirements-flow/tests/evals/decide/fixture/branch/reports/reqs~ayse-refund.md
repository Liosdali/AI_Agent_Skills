---
base_ref: main
base_hash: 8285dea12e455c53f46628180fad5074b681ae90881bf3d83dda219b62633030
head_hash: 3851bf8bf0d7782b1633f3b60294315a0d211dc844b741d6feab025decba82f8
open_work: none
---
## Compared set
- changed: REQ-pay-refund-limit, REQ-pay-refund-window
- candidates: REQ-pay-refund-cap, REQ-pay-refund-late

### F1 · duplicate
ids: [REQ-pay-refund-limit, REQ-pay-refund-cap]
REQ-pay-refund-limit: "the system shall reject a refund above the amount paid for the order"
REQ-pay-refund-cap: "If a requested refund is greater than the amount paid for the order, then the system shall reject the request"
Both state the same rule for the same request.
path: light
decision:

### F2 · conflict
ids: [REQ-pay-refund-window, REQ-pay-refund-late]
REQ-pay-refund-window: "within 30 days of the payment, the system shall accept the request"
REQ-pay-refund-late: "more than 14 days after the payment, the system shall reject the request"
A refund requested on day 15 to day 30 is accepted by one and rejected by the other.
path: light
decision: vote: CONFLICT-refund-window
