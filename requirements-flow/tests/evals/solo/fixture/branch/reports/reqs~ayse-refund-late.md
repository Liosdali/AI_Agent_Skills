---
base_ref: main
base_hash: 741029bb526ba51b7303c9fcc986f66a7510f4c97072b67d7fa887bb069101a2
head_hash: 4d5bb8a81c19b7be54bd420ade450b9ae26c2b55c7d01cb5997bb5a063ee7c87
open_work: none
---
## Compared set
- changed: REQ-pay-refund-late, REQ-pay-refund-notice
- candidates: REQ-pay-refund-window

### F1 · conflict
ids: [REQ-pay-refund-late, REQ-pay-refund-window]
REQ-pay-refund-late: "within 30 days after the delivery of the order, the system shall accept the request"
REQ-pay-refund-window: "more than 14 days after the delivery of the order, then the system shall reject the request"
A refund requested on day 15 to day 30 after the delivery is accepted by one and rejected by the other.
path: full
decision:
