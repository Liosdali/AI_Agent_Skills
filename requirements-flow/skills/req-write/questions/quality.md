# Quality questions

Read for a new product, or when the request mentions speed, uptime, load, recovery or accessibility. Each answer becomes a `type: quality` requirement with a number and a way to measure it. A target without a number is not an answer: ask again. The options are starting points: offer the ones that fit, and always allow an answer in the person's own words.

## Response time

- For which action is a time target needed? Options: the main action of the core flow, named; every page load; a report or an export.
- Within what time must it respond? Options: 95% of requests within 200 ms; within 1 s; within 3 s. Name the load, such as 100 users at the same time.
- How is it measured? Options: a load test in the test suite, written as `(test: integration)`; a person reads the production monitoring, written as `(test: manual)`.

## Availability

- What share of the time must it be available? Options: 99% per month (about 7 hours down); 99.9% per month (about 44 minutes down); no target.
- When may it be down for planned work? Options: never; a fixed weekly window, named; any time after a notice, such as 24 hours.

## Load

- How many users at the same time? Options: a number at launch and a number one year later.
- How much data? Options: records per day; total size after one year.

## Recovery

- How much recent data may be lost after a failure? Options: none; the last 5 minutes; the last day.
- How soon must it work again? Options: within 15 minutes; within 4 hours; by the next business day.

## Accessibility

- Which level must the screens meet? Options: WCAG 2.2 AA; WCAG 2.2 A; no target.
- How is it checked? Options: an automated checker in the tests, written as `(test: e2e)`; a person reviews the screens with a screen reader, written as `(test: manual)`.
