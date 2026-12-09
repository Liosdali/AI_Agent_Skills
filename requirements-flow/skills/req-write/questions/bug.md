# Bug questions

Read for an item classed `bug`: behaviour that is wrong today. A bug report says what someone saw. The requirement needs three things, and a report seldom has all of them: what happens now, what must happen, and what must stay as it is. Ask for each with real values. The options are starting points: always allow an answer in the person's own words.

## Current behaviour

- What are the steps, with the values that show it? Ask for one case that a person can repeat: "Order 1042, paid with 120.00 EUR. The user asks for a refund of 120.00 EUR twice." The steps become the Given and the When of the criteria.
- What happens at the end of these steps today? Ask for what is seen: the text in quotes, the amount, the state of the record.
- Who meets it, and how often? Options: every user, every time; some users, named; only with some data, named; once, and nobody could repeat it.
- Since when? Options: always; since a release or a date, named; nobody knows. A requirement or a change from that time may state the behaviour: then the item is a `change`, not a `bug`.

## Expected behaviour

- What must happen at the end of the same steps? The answer is the rule: the statement in the form "If <condition>, then the system shall <response>." Ask for the exact text, amount or state.
- Where does this expectation come from? Options: a requirement, named; a rule of the business, in the person's words; what the screen promises, in quotes. Without a source the "bug" may be a decision that nobody made: ask the question as a `need`.
- What must happen to the cases that already went wrong? Options: nothing, only new cases are handled; they are corrected, with the rule for it; the affected people are told. Changing stored records is a topic of `risk-topics.txt`.

## Unchanged behaviour

- What near this must stay exactly as it is? Offer the neighbours you found: the same action with valid values, the other actions on the same screen, the requirements that `impact` or the search lists. Each answer becomes an acceptance criterion of its own, so that the fix is tested against breaking it.
- Is there a case that looks like the bug and is intended? Ask for it with values: "A refund of 119.99 EUR on the same order still goes through?"
