# Concrete examples

Read for every branch that states a rule. Do not ask for the rule in the abstract. Build one example with real values and ask what must happen. The person's answer is the rule, and the example becomes an acceptance criterion with the same values.

Not: "What happens with a repeated record?"
But: "Flight TK1923 is already on the map. Someone adds TK1923 again. What must happen?"

## How to build an example

- Use values that could be real: an order number, an amount with its currency, a name, a date.
- Test one point with each example. Two points need two examples.
- Offer the behaviours that make sense as options, for example "it is refused with a message, in quotes"; "the old one is replaced"; "both are kept". Recommend one, unless it is a policy question (`SKILL.md` step 6.4).
- A question the person cannot answer stays an open node with an owner. Do not turn your own guess into a criterion.

## Situations to cover

Go through the list for each rule. Skip a situation that cannot happen here, and skip one whose answer would not change what gets built. A round has at most four questions (`SKILL.md` step 6.2): take the situations in which a wrong answer costs the most first.

| Situation | Example question (a refund) |
|---|---|
| Normal flow | Order 1042 was paid 120.00 TRY. The user asks for a refund of 120.00 TRY. What does the user see, and what is stored? |
| Already done | Order 1042 is already refunded. The user presses "Refund" again. What must happen? |
| Sent twice | The user presses "Refund" twice within one second. How many refunds exist afterwards? |
| Repeated record | A refund request for order 1042 is waiting. A second request for the same order arrives. What must happen? |
| Invalid input | The user asks for a refund of -5.00 TRY, or of 120.005 TRY. What must happen? |
| Missing input | The reason field is empty. Is the refund accepted? |
| At the limit | The order total is 120.00 TRY. The user asks for 120.01 TRY. And for exactly 120.00 TRY? |
| Not allowed | A user who does not own order 1042 sends the refund request directly, without the button. What does the system answer? |
| Changed meanwhile | Two staff members open order 1042. One refunds it. The other then edits it. What must happen? |
| Other system fails | The payment provider does not answer within 10 seconds. What does the user see, and is the refund tried again? |
| After the action | The refund is done. Who is told, and where does the user land? |

## What to do with the answers

- A normal-flow answer becomes a criterion: `Given` the starting values, `when` the action, `then` the result the person named.
- An answer about a failure becomes its own requirement in the form "If <condition>, then the system shall <response>." when it is behaviour of its own, or a criterion of the same requirement when it only limits it.
- "Not allowed" gives a criterion that tests the rejected request itself. A hidden or disabled control is a second, separate criterion.
- Write every value of the example into the criterion as it was agreed: 120.00 TRY, "Your card was declined", 10 seconds.
