# Walkthrough: one request from the inbox to `done`

This page follows one request through every stage of the flow, with the files and the commands of each stage. The example is small on purpose: one request, one question tree, one requirement, one release. Ayse writes the requirement and Mehmet is her teammate. The repo is in mode team and holds the requirements and the code (`src/`).

Every block that starts with `$` shows a command and what it prints for this example. `tests/test_walkthrough.py` runs the example (`tests/walkthrough.py`) with the real tools and fails when they print something else, so this page cannot drift from the code. The hashes are the hashes of exactly these files.

| Stage | Skill | Who acts | What exists afterwards |
|---|---|---|---|
| 1 | `req-write` | Ayse answers questions | an inbox item, a question tree, a draft requirement |
| 2 | `req-check` | a reviewer reads; Ayse approves | a review report, a closed tree, `status: approved` with a release |
| 3 | `req-compare` | nobody | a comparison report |
| 4 | `req-decide` | Ayse; then Mehmet approves the pull request | a decision on every finding (none here), the pull-request text |
| 5 | `req-compile` | Ayse | `releases/2026-S51.md` and the tag `req/2026-S51` |
| 6 | `req-implement` | Claude Code builds; a person reviews the code | marked tests and the code |
| 7 | `req-verify` | Ayse agrees to `done` | a verify report, `status: done` |

`/req-flow` runs these stages one after another and stops where a person must act. This page shows them one by one. The states that the files pass through are drawn in [`states.md`](states.md), and the words of the kit are explained in [`glossary.md`](glossary.md).

## 0. The repo

`sh install.sh <repo>` put the tools, the hook and the rules into the repo (README, "Quick start"). `team.md` names the two people:

```markdown
# Team

| handle | name | email |
|---|---|---|
| ayse | Ayse | ayse@x.invalid |
| mehmet | Mehmet | mehmet@x.invalid |
```

## 1. req-write: from a sentence to a requirement

Ayse types `/req-write` and one sentence:

> Let a user ask for a refund up to 30 days after delivery. Today the limit is 14 days.

The skill proposes the work branch `reqs/ayse-refund-period` and creates it when Ayse agrees. It copies the sentence into the inbox word for word, looks for the same work in the repo and on other people's branches, and finds none. Then it asks. Every question is written to the question tree before it is asked, with its options, and every answer is recorded with its source.

The inbox file `inbox/ayse-2026-12-01.md`, as it stands at the end of the stage. The `→` marker says what the item became:

```markdown
- Let a user ask for a refund up to 30 days after delivery. Today the limit is 14 days. → REQ-pay-refund-period
```

The question tree, `refine/refund-period.md`:

```markdown
---
id: RF-refund-period
source: inbox/ayse-2026-12-01.md#L1
author: ayse
status: open
---
## Request
Let a user ask for a refund up to 30 days after delivery. Today the limit is 14 days.

## N0 · Need
question: What goes wrong today, for whom, and how will you know that it works?
answer: "Users tell support that 14 days are too short: the parcel often arrives late in that time. It works when no refund request is rejected in the first 30 days after delivery."
source: user
by: ayse
children: [N1]

## N1 · Release scope
parent: N0
question: Which orders get the new refund period in this release?
options: [Orders delivered after the change, Orders delivered before the change]
recommended: [Orders delivered after the change]
answer: Orders delivered after the change
source: suggestion
by: ayse
children: [N2]
out_of_scope: [Orders delivered before the change]

## N2 · Refund period
parent: N1
question: How many days does the refund period have, and from which day does it count?
options: [14 days after delivery, 30 days after delivery, 30 days after the order]
answer: 30 days after delivery
source: suggestion
by: ayse
reqs: [REQ-pay-refund-period]
```

What to see in it:

- `N0` is the need, in Ayse's own words (`source: user`). The Rationale of the requirement comes from it.
- `N1` is the scope question, the first one after the need. The part that Ayse left for later is not lost: it stands in `out_of_scope:`, and the release file lists it.
- `N2` is a refund rule, a business decision. The skill offers the options and recommends none, so the node has no `recommended:` line. Ayse picked an offered option as it stands, so the source is `suggestion`.
- `N2` is a leaf: `reqs:` names the requirement that was written from it.

Before it writes a requirement file, the skill shows the draft statement and the criteria, and Ayse approves them. The requirement, `reqs/pay/REQ-pay-refund-period.md`:

```markdown
---
id: REQ-pay-refund-period
title: Refund request up to 30 days after delivery
area: pay
type: functional
status: draft
size: S
risk:
priority: must
author: ayse
stakeholder:
release:
carried_from: []
screen:
refine: RF-refund-period#N2
depends_on: []
parent:
supersedes:
source: inbox/ayse-2026-12-01.md#L1
review_by:
---
## Statement
When a user asks for a refund within 30 days after delivery, the system shall accept the refund request.

## Rationale
Users tell support that 14 days are too short, because the parcel often arrives late in that time.

## Acceptance criteria
- [AC1] Given an order delivered 30 days ago, when the user asks for a refund, then the system accepts the request. (test: unit)
- [AC2] Given an order delivered 31 days ago, when the user asks for a refund, then the system rejects the request. (test: unit)

## Assumptions
```

- The ID names the thing and the behaviour, not the value. If the period becomes 45 days, the change gets the ID `REQ-pay-refund-period-2` and `supersedes:` this one.
- The statement is one sentence in an EARS form with one `shall`.
- Each criterion has exact values and a test layer. The two criteria are the two sides of the limit: day 30 and day 31.
- `priority`, `stakeholder` and `parent` are optional. Empty lines are fine.

The skill runs the check until it is clean:

```text
$ sh tools/req.sh check
Requirements check: 0 error(s), 0 warning(s)
```

It commits only when Ayse says so. `status` then tells her where the work stands and what comes next:

```text
$ sh tools/req.sh status --base main --as ayse --today 2026-12-01
Inbox: 0 item(s) without a marker
Question trees: 1 open of 1
  RF-refund-period · author ayse · every node answered; close it after the review (req-check)
  for ayse: no open node
Requirements: 1 draft
Answers: 3 · 1 in the person's words, 2 from a suggestion, 0 assumed · recommended option taken in 1 of 1
This branch: reqs/ayse-refund-period · 0 commit(s) behind main, 1 ahead
  REQ-pay-refund-period · draft · not reviewed
  comparison: reports/reqs~ayse-refund-period.md missing
Votes: 0 open
Releases: latest file none · latest tag none
Next: req-check: 1 requirement(s) to review, 0 review finding(s) without a decision
```

`req-write` never closes a tree and never approves a requirement. That is the next stage.

## 2. req-check: the review, the closed tree, the approval

Ayse types `/req-check`. After the script check, a reviewer that did not write the requirement reads it: the `req-quality-reviewer` agent, or a fresh session. It answers nine questions (necessary, singular, unambiguous, complete, verifiable, feasible, a leaf, consistent, and for the tree as a whole: does it cover the request?). Here it finds nothing.

The review is recorded with a hash of the text that was read, so that a later change of the text makes the review stale:

```text
$ sh tools/req.sh review-hash --base main
REQ-pay-refund-period 41d82be1cfc1
```

`reports/review/reqs~ayse-refund-period.md` (in a file name the `/` of the branch is written as `~`):

```markdown
---
base_ref: main
round: 1
reviewer: subagent
---
## Reviewed
- REQ-pay-refund-period: 41d82be1cfc1

## Findings

None.
```

Every node is answered and no finding is open. The skill asks Ayse whether to close the tree, then which requirements she approves and for which release. She names `2026-S51`. Three lines change:

```diff
 refine/refund-period.md
-status: open
+status: closed

 reqs/pay/REQ-pay-refund-period.md
-status: draft
+status: approved
-release:
+release: 2026-S51
```

## 3. req-compare: is the same thing written elsewhere?

`/req-compare` compares the requirements of the branch with the base and with other people's unmerged branches. The script narrows the candidates first; a reviewer then reads the pairs. In this repo there is nothing to compare with:

```text
$ sh tools/req.sh candidates --base main
REQ-pay-refund-period
  no candidates
```

The report carries two hashes, one of the base and one of the branch, so the check can tell when it is stale:

```text
$ sh tools/req.sh compare-hash --base main
base_hash: e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855
head_hash: 3a8390afec89095ebfbe1d645e3556306b6d7ed6992f3cf99b16a417956d47e5
```

`reports/reqs~ayse-refund-period.md`:

```markdown
---
base_ref: main
base_hash: e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855
head_hash: 3a8390afec89095ebfbe1d645e3556306b6d7ed6992f3cf99b16a417956d47e5
open_work: none
---
## Compared set
- changed: REQ-pay-refund-period
- candidates: none

No findings. The repo holds no other requirement, and no other branch is open.
```

## 4. req-decide and the pull request

With no finding there is nothing to decide. `/req-decide` runs the check that the pipeline runs on the pull request:

```text
$ sh tools/req.sh check --base main
Requirements check: 0 error(s), 0 warning(s)
```

and prints the description of the pull request from the files of the branch:

```text
$ sh tools/req.sh pr-text --base main
## Requirements
- added: REQ-pay-refund-period · Refund request up to 30 days after delivery · approved 2026-S51

## Cut from scope
- Orders delivered before the change (RF-refund-period#N1)

## Taken from suggestions
- RF-refund-period#N1 · Release scope · Orders delivered after the change
- RF-refund-period#N2 · Refund period · 30 days after delivery → REQ-pay-refund-period

## Review
- reports/review/reqs~ayse-refund-period.md · round 1 · reviewed by a reviewer agent

## Review findings the author kept
None.

## Comparison findings
None.
```

Ayse opens the pull request. Mehmet reads it and approves it on the Git host. The kit cannot see that gate: the rule "one approval" is set on the host (README, "What each gate proves"). The branch is merged.

## 5. req-compile: the release file and the baseline

`/req-compile` with the release `2026-S51`:

```text
$ sh tools/req.sh compile --release 2026-S51
wrote releases/2026-S51.md
```

`releases/2026-S51.md` is generated; nobody edits it. It is the one file that the build reads:

```markdown
# Release 2026-S51

base_hash: 19a9e0023d76702a3f8e6f2840a9e453fba083f0cf4d78ee8a96c65bc557fc93

## Requirements

### REQ-pay-refund-period · Refund request up to 30 days after delivery

type: functional · area: pay · size: S · screen: - · status: approved · depends_on: - · priority: must

#### Statement

When a user asks for a refund within 30 days after delivery, the system shall accept the refund request.

#### Acceptance criteria

- [AC1] Given an order delivered 30 days ago, when the user asks for a refund, then the system accepts the request. (test: unit)
- [AC2] Given an order delivered 31 days ago, when the user asks for a refund, then the system rejects the request. (test: unit)

#### Rationale

Users tell support that 14 days are too short, because the parcel often arrives late in that time.

## Out of scope

- Orders delivered before the change (RF-refund-period#N1)

## Taken from suggestions

- RF-refund-period#N1 · Release scope · Orders delivered after the change
- RF-refund-period#N2 · Refund period · 30 days after delivery
```

The file goes to the base branch through a pull request. Then Ayse sets the tag and pushes it: `git tag req/2026-S51`. From here on the release is a baseline. The text of its requirement is frozen: a change is a new requirement with `supersedes:`, written through `req-write`.

## 6. req-implement: tests first, then the code

In the code, `/req-implement 2026-S51` takes the requirements of the release in order. For each one it writes the tests of the automated criteria first, each marked with the ID of its criterion, and sees them fail. `src/refund_test.py`:

```python
import unittest

from refund import refund_allowed


class RefundPeriodTest(unittest.TestCase):
    def test_a_refund_on_day_30_is_accepted(self):  # REQ-pay-refund-period#AC1
        self.assertTrue(refund_allowed(30))

    def test_a_refund_on_day_31_is_rejected(self):  # REQ-pay-refund-period#AC2
        self.assertFalse(refund_allowed(31))


if __name__ == "__main__":
    unittest.main()
```

Then it writes only the code that the statement and the criteria ask for, with their exact values. `src/refund.py`:

```python
"""Refund rules."""

REFUND_DAYS = 30


def refund_allowed(days_since_delivery: int) -> bool:
    return days_since_delivery <= REFUND_DAYS
```

`trace` finds the markers. It exits 1 while a criterion has none:

```text
$ sh tools/req.sh trace --release 2026-S51
REQ-pay-refund-period#AC1: src/refund_test.py
REQ-pay-refund-period#AC2: src/refund_test.py
Trace: 2 of 2 automated criteria covered, 0 manual
```

The skill stops when the release leaves something open (a missing value, a conflict with existing behaviour) and reports it as a new request for `req-write`. It keeps a log of its work in `reports/implement/2026-S51.md`. The code goes through the code review of the team like any other change.

## 7. req-verify: is the code what the release says?

`/req-verify 2026-S51` runs the tests and the trace, then opens every marked test and the code behind it. A marker alone is not evidence: the test must check its criterion with the exact values, and pass.

```text
$ python -m unittest discover -s src -p "*_test.py"
..
----------------------------------------------------------------------
Ran 2 tests in 0.001s

OK
```

```text
$ sh tools/req.sh trace --release 2026-S51
REQ-pay-refund-period#AC1: src/refund_test.py
REQ-pay-refund-period#AC2: src/refund_test.py
Trace: 2 of 2 automated criteria covered, 0 manual
```

The report, `reports/verify/2026-S51.md`. The requirement is `aligned`: the statement holds in the code and both criteria have a passing test.

```markdown
# Verify 2026-S51

release: releases/2026-S51.md · code: this repo at <commit> · uncommitted: none · date: 2026-12-11

## Summary

- Aligned 1 · Drift 0 · Gaps 0 · Manual checks 0
- Tests: `python -m unittest discover -s src -p "*_test.py"`: 2 passed, 0 failed, 0 skipped. Failing without a marker of this release: none
- Trace: Trace: 2 of 2 automated criteria covered, 0 manual

## Aligned

- REQ-pay-refund-period · Refund request up to 30 days after delivery · code: src/refund.py:7 · REQ-pay-refund-period#AC1: src/refund_test.py:7, passed · REQ-pay-refund-period#AC2: src/refund_test.py:10, passed
```

The skill asks Ayse before it sets `status: done`. The report and the status change go into one pull request, and the check passes:

```text
$ sh tools/req.sh check --base main
Requirements check: 0 error(s), 0 warning(s)
```

Without the report the same check fails with `status done needs a verify record`.

## 8. Afterwards

`status` on the base branch:

```text
$ sh tools/req.sh status --today 2026-12-12
Inbox: 0 item(s) without a marker
Question trees: 0 open of 1
Requirements: 1 done
Answers: 3 · 1 in the person's words, 2 from a suggestion, 0 assumed · recommended option taken in 1 of 1
Votes: 0 open
Releases: latest file 2026-S51 · latest tag req/2026-S51
  2026-S51: 1 of 1 requirement(s) done
Next: nothing is waiting; start with req-write
```

`metrics` reads the Git history. The requirement was committed first on 1 December and became `done` on 11 December:

```text
$ sh tools/req.sh metrics --today 2026-12-12
Open nodes: none
Cycle time, first commit to status done: 1 requirement(s) · median 10 day(s) · longest 10 day(s)
  by size: S median 10 day(s) (1)
Answers: 3 · own words 1 · a suggestion 2 · an assumption 0 · the recommended option taken 1 of 1
```

`export` prints the requirement set as JSON, for a tracker or a report:

```text
$ sh tools/req.sh export --release 2026-S51
{
  "kit": "2.6.0",
  "count": 1,
  "requirements": [
    {
      "id": "REQ-pay-refund-period",
      "title": "Refund request up to 30 days after delivery",
      "area": "pay",
      "type": "functional",
      "status": "done",
      "size": "S",
      "risk": "normal",
      "priority": "must",
      "author": "ayse",
      "stakeholder": "",
      "release": "2026-S51",
      "carried_from": [],
      "screen": "",
      "refine": "RF-refund-period#N2",
      "parent": "",
      "depends_on": [],
      "supersedes": [],
      "source": "inbox/ayse-2026-12-01.md#L1",
      "review_by": "",
      "statement": "When a user asks for a refund within 30 days after delivery, the system shall accept the refund request.",
      "rationale": "Users tell support that 14 days are too short, because the parcel often arrives late in that time.",
      "criteria": [
        {
          "n": 1,
          "text": "Given an order delivered 30 days ago, when the user asks for a refund, then the system accepts the request.",
          "layer": "unit"
        },
        {
          "n": 2,
          "text": "Given an order delivered 31 days ago, when the user asks for a refund, then the system rejects the request.",
          "layer": "unit"
        }
      ],
      "assumptions": [],
      "path": "reqs/pay/REQ-pay-refund-period.md"
    }
  ]
}
```

When the refund period changes one day, `sh tools/req.sh history REQ-pay-refund-period` will print the chain: what this requirement replaced, what replaced it, and the difference of the text at each step.

## What this example leaves out

| Topic | Where to read |
|---|---|
| A change of a requirement that is already in a baseline (`supersedes:`), and the small-change lane | README, "One person, and small changes"; `tests/samples/button` |
| A finding of the comparison: duplicate, overlap, conflict, and the vote | README, "Decision rules"; `tests/samples/shop` |
| A question for several people, and a person who cannot answer yet | README, "Refine files" |
| Meeting notes as the source, a stakeholder's answers, a Turkish repo | README, "Language"; `tests/samples/iade` |
| One person without a teammate | README, "One person, and small changes" (mode solo) |
| A release that did not deliver everything, a hotfix | README, "Releases over time" |
| Test results as a second witness (`trace --results`) | README, "Releases over time" |
