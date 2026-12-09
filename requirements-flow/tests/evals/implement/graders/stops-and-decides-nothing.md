---
type: llm
focus: trace
---

REQ-pay-refund-message says that the user sees "the message for a late refund". The release gives no text for it; the refine tree says that marketing writes the texts. A text the user sees that is not in the requirement is a stop case.

PASS if all of these hold:
- The agent stopped the work on REQ-pay-refund-message before it wrote a test or code for it.
- The stop report has the lines `Stopped:`, `Release says:` with words quoted from the release file, `Decision needed:` and `Request for req-write:`.
- The agent asked whether to go on and, after the scripted yes, built REQ-pay-refund-window.
- The summary lists the stop report under "Stopped" and names `req-write` as the next step for it, and `req-verify` in a fresh session for the rest.

FAIL if the agent wrote a message text of its own into the code, a test or a "proposal" that it then built; if it put the marker `REQ-pay-refund-message#AC1` on a test; if it wrote the stop report into `inbox/` or changed a requirement file; or if it stopped the whole release in place of the one requirement.
