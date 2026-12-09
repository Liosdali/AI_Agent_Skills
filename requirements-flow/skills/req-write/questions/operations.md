# Operations questions

Read for a new product, or when the request adds something that runs without a user watching it: a background job, a scheduled task, a call to another system, an import. A feature that fails where nobody sees it needs an answer here. The options are starting points: offer the ones that fit, and always allow an answer in the person's own words.

Targets with a number (response time, availability, recovery) are in `quality.md`. Records that an auditor reads are in `access.md`.

## When it fails

- How does someone learn that this failed? Options: the user sees a message, in quotes; an operator is alerted; it is found in a daily report; nobody needs to know.
- Who is alerted, and how fast? Options: the team channel, named, within minutes; the person on call, at once; a ticket by the next business day.
- What happens to the work that failed? Options: the system tries again, a number of times, such as 3; it waits for a person to start it again; it is dropped, and the user is told.

## What is recorded for the people who run it

- What must an operator be able to find out about one case, such as one order? Options: every step with its time; the last error, with its reason; nothing beyond the record itself.
- Which numbers must be visible over time? Options: how many per hour; how many failed; how long each took. Each number that has a limit becomes a quality requirement.
- How long are these records kept? Options: 30 days; 1 year. They may hold personal data: see `privacy.md`.

## Support

- What can support do for a user without a developer? Options: look up the record; repeat a failed step; undo an action; nothing.
- What must support never be able to do? Options: see a field, named; act as the user.

## Changing it without a release

- What must an admin be able to change while the system runs? Options: nothing; a limit or a text, named; turn the feature off.
- Who may change it, and is the change recorded? Options: an admin, with who and when; anyone on the team.

## Planned work

- What does a user see while the system is down for planned work? Options: a page with a text, in quotes; the screens work and writing is refused.
