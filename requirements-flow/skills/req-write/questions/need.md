# The need behind the request

Read for every `need` and `change`. The answers show whether the request solves the real problem. They are recorded in the root node of the tree, `## N0 · Need`, before the scope question, and they become the `## Rationale` of the requirements. Ask about the work and the problem, not about features. Skip a question that the request already answers.

The options are starting points: offer the ones that fit, and always allow an answer in the person's own words. These are questions about the person's own work; recommend nothing here.

## Today

- How is this done today? Options: by hand, outside the system; in the system, in another way, named; it is not done at all.
- What goes wrong with it today? Options: it takes too long, with a number; mistakes happen, with an example; some people cannot do it; nothing, it is new.

## The effect

- What happens if this is not built? Options: a named person or team keeps losing time; money is lost, with an amount; a rule or a contract is broken, named; nothing for now.
- Who feels the problem most? Options: the roles in the system; a named customer; the team itself.

## The result

- How will you know it works? Options: a number that changes, such as the time for one order; a mistake that stops; a person who can now do the task alone.
- Does a date, an event or a contract ask for it? Options: no; a date; a demo; a contract clause, named.

## What to do with the answers

- Write the answers into `N0 · Need` as one answer in the person's words (`source: user`): what goes wrong today, for whom, and how they will know that it works.
- Write the problem and its effect into `## Rationale` of each requirement of the branch, in one or two sentences, in the person's words.
- An answer that names a measurable result opens a quality question (`questions/quality.md`).
- If the answers show that the stated solution does not fix the problem, say so and ask which one to build. Do not choose.
- If nobody can say why it is needed, tell the user: a requirement without a reason fails the `necessary` criterion in `req-check`.
