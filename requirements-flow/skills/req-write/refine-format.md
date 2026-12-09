# Refine file format

A refine file holds the question tree of one inbox item. It records every question, the options offered, the answer, who gave it and where each answer led. `sh tools/req.sh check` reads it. The worked sample at the end passes the check; copy its shape.

## Path and frontmatter

Path: `<req-root>/refine/<slug>.md`. The slug uses lowercase letters, digits and `-`. The `id` is `RF-` plus the file name without `.md`.

| Key | Value |
|---|---|
| `id` | `RF-<slug>`, equal to the file name |
| `source` | The inbox item, relative to `<req-root>`: `inbox/<file>#L<n>` |
| `author` | The handle in `team.md` of the person who made the request |
| `status` | `open` while the tree is written and reviewed; `closed` when every node is answered and resolved and the review of its requirements is done (`req-check` closes it). A closed tree can be opened again until one of its requirements is in a baseline (see Lifecycle) |
| `continues` | Optional. `RF-<slug>#N<k>`: the node of an older tree that cut this work |
| `continues_item` | Required with `continues`. The cut item, exactly as it is written in that node's `out_of_scope:` |
| `lane` | Optional. `small`: the tree of a change in the small-change lane (see "The small-change lane") |

No other frontmatter key is allowed.

## Body

1. `## Request` comes first. Under it, the inbox item text, copied unchanged. It must not be empty.
2. Then one section per node. The heading is `## N<k> · <title>`: `N`, a number, a space, the middle dot `·`, a space, a short title. Copy the `·` from this file. Node numbers are unique in the file; gaps are allowed.
3. Every non-empty line in a node is `key: value`. Do not write prose in a node. The only `- ` lines are the answer lines of a team node (see Team nodes).

## Node keys

| Key | When | Value |
|---|---|---|
| `question` | Always | One question, ending with `?` |
| `options` | When you offer choices | A list of the offered answers, of any length |
| `recommended` | With `options`, except on a policy question | A list; every item must also be in `options` |
| `owner` | Node without `audience:`, not answered | The `team.md` handle of the person who must answer |
| `answer` | Node answered | The answer |
| `source` | Node without `audience:`, answered | `suggestion` when the person chose offered options; `user` when they answered in their own words; `assumption` when nobody knows the answer and the person allowed the work to go on with an assumed value |
| `by` | Node without `audience:`, answered | The `team.md` handle of the person who answered, or who allowed the assumption |
| `via` | With `by:`, when the person in `by:` gave the answer outside the repo | The `team.md` handle of the teammate who passed the answer on. A member, never a stakeholder, and another person than `by:` |
| `parent` | Every node except the root | The node this one came from |
| `children` | Answer opens new questions | A list of node IDs; each child has `parent:` set to this node |
| `reqs` | Node is a leaf | A list of requirement IDs; each requirement has `refine: RF-<slug>#N<k>` naming this node |
| `out_of_scope` | Parts cut from this release | A list, in the words of the options that were cut |
| `no_requirement` | Answered, nothing to build | A one-line reason |
| `audience` | Several people must answer | A list of `team.md` handles. Never `team` |
| `policy` | With `audience` | `first`, `quorum-<n>` or `all` |
| `deadline` | With `audience` | `YYYY-MM-DD` |
| `closed_with_missing` | Deadline passed, policy not met | The audience members who did not answer |
| `decision` | Team answers disagree | `vote: CONFLICT-<slug>` |
| `prototype` | UI branch with a wireframe | `refine/<slug>/<nid>.html`: this file's slug and this node's ID. The file must exist |

Delete `owner:` when the node gets its answer.

`owner:`, `by:` and `audience:` take any handle of `team.md`, also a person with `role: stakeholder`: such a person is asked and answers, and does not vote, approve or decide. An answer that a stakeholder gave by mail, in a meeting or in a document is written down by a teammate, and the node says so:

```text
## N3 · Refund window
question: For how many days after the delivery can a customer ask for a refund?
options: [14 days, 30 days]
answer: 30 days
source: suggestion
by: selin
via: ayse
reqs: [REQ-pay-refund-window]
```

`pr-text` lists these nodes under `## Answers passed on`, so the person who approves the pull request sees which answers nobody of the team gave.

## The need node

Every tree starts with `## N0 · Need`. It records why the request exists, in the person's words: what goes wrong today, for whom, and how they will know that it works (`questions/need.md`). For a `bug` it says what is wrong today and who meets it; for a `constraint`, who or what sets the limit.

- It is the root: it has no `parent:`, and its `children:` names the scope question.
- It is a question about the person's own work, so it takes no `recommended:`. Its source is `user`, or `assumption` when the person lets the work go on without knowing.
- The `## Rationale` of every requirement of the tree comes from this answer and from the answers on the way to its leaf.

A tree written before kit 2.2.2 has no `N0`. The check does not ask for one, and the first node of such a tree is its scope question.

## The small-change lane

A `change` that becomes one requirement of size `XS` with `risk: low`, and that nothing depends on, takes one question round (`SKILL.md` step 3a). Its tree has `lane: small` in the frontmatter and two nodes: the need, and one leaf with the change. It has no scope question, because the request has one part.

```text
---
id: RF-pay-button-label
source: inbox/ayse-2026-12-16.md#L1
author: ayse
status: open
lane: small
---
## Request
Change the label of the Pay now button to "Pay order".

## N0 · Need
question: What goes wrong today, for whom, and how will you know that it works?
answer: "Two users asked support whether Pay now charges the card at once. It works when the label says what is paid."
source: user
by: ayse
children: [N1]

## N1 · Button label
parent: N0
question: Which label does the button get?
options: ["Pay order", "Pay this order"]
recommended: ["Pay order"]
answer: "Pay order"
source: suggestion
by: ayse
reqs: [REQ-orders-pay-button-3]
```

The check fails on a lane tree that links to more than one requirement, or to a requirement that is not `size: XS` and `risk: low`. The way out is always the same: delete `lane: small` and ask the scope question. The lane shortens the questions only. The answer sources, the review, the comparison, the approval and the test markers stay as they are.

## Open points and assumptions

An open point is a node without an answer. It has an `owner:`. A requirement file holds no open-question list.

When nobody knows the answer, the person picks one of three exits:
- Ask someone: the node stays open under that owner.
- Cut it: the part goes to `out_of_scope:`.
- Go on with an assumption: `answer:` holds the assumed value, `source: assumption`, and `by:` names the person who allowed it. Every requirement that comes from this node, or from a node below it, lists the assumption under `## Assumptions`. Such a requirement needs `review_by:` before it is approved, and the release file collects the assumptions in one section.

## Team nodes

Use a team node when a question belongs to several people. Do not write `owner`, `by` or a node-level `source` on it.

- `audience:` lists explicit handles. When the user says "team", read `team.md` now and write every handle. The file keeps that list even if `team.md` changes later. List each handle once.
- `policy:` `first` resolves on the first answer. If a second, different answer arrives before the node is resolved, the answers differ and the node needs a vote. `quorum-<n>` needs `n` answers, with `n` from 1 to the audience size. `all` needs every member.
- `deadline:` is a date. The check does not compare it with today. It is a team rule.
- Each person adds their own line below the keys: `- <handle>: <answer> (source: suggestion|user)`. Never write a line for someone else. Write the answer in the exact words of the options when the source is `suggestion`.
- When the policy is met and the answers agree, write `answer:` with that answer. Then resolve the node like any other: `children:`, `reqs:`, `out_of_scope:` or `no_requirement:`.
- When the answers differ, write `decision: vote: CONFLICT-<slug>` and run the vote (`req-decide`). After the result, `answer:` equals the winner's `answer:` text.
- After the deadline, with fewer answers than the policy asks, the tree author writes `closed_with_missing: [<handles>]`. It must list exactly the audience members who did not answer. It works with any policy and needs `deadline:`. If it lists the whole audience, the node has no `answer:` and resolves only with `out_of_scope:` or `no_requirement:`.

## Values

- Lists are inline: `options: [card, bank transfer]`.
- A `#` with a space before it and a space (or the end of the line) after it starts a comment. A `#` right before a character is part of the value: `#1A73E8`, `bug #12`, `inbox/x.md#L3`. A `,` separates list items.
- Put double quotes around a value or a list item that holds `,`, or a `#` that stands alone: `options: ["Pay, then ship", "Ship first"]`, `answer: "issue # 12"`. A colour code needs no quotes; the samples quote it, and both forms read the same.
- With `source: suggestion`, every part of the answer must be the exact text of an option. An answer that is one option as a whole is one value, also with a comma in it: `answer: "1.500,00 TL"`, `answer: "Pay, then ship"`. Any other answer that is not a list is split at every `,`.
- Several chosen options: `answer: card, bank transfer`. Several chosen options of which one holds a comma: write the answer as a list, `answer: ["Pay, then ship", card]`.
- An amount in the Turkish form holds a comma (`1.500,00 TL`). Quote it wherever it stands: in `options:`, in `recommended:` and in `answer:`. Tools older than 2.6.0 split `answer: "1.500,00 TL"` at its comma.

## Rules the check enforces

Each broken rule is an error.

- The file name is a slug (lowercase letters, digits and `-`); `id` equals `RF-<file name>`; only the frontmatter keys above; `status` is `open` or `closed`; `author` is in `team.md`; `source` is set; `## Request` is present and not empty.
- Node headings match `## N<k> · <title>`; no duplicate node; only the node keys above.
- Every node has `question:`.
- `N0`, when the tree has it, has no `parent:` and no `recommended:`.
- `lane:` is `small`. A lane tree links to one requirement that is not cancelled or superseded, and that requirement has `size: XS` and `risk: low`.
- `prototype:` is `refine/<slug>/<nid>.html` for this file and node, and that file exists with exactly that case.
- A node without `audience:` and without an answer has `owner:` with a `team.md` handle.
- A node without `audience:` and with an answer has `source:` (`suggestion`, `user` or `assumption`), `by:` (a `team.md` handle) and at least one of `children:`, `reqs:`, `out_of_scope:` or `no_requirement:`. `via:` is allowed only on such a node: it names a member of `team.md` who is not a stakeholder and is not the person in `by:`. A team node is checked by the team rule below; it takes no `owner`, `by` or node-level `source`.
- `recommended:` items are in `options:`. With `source: suggestion`, the answer parts are in `options:`.
- `parent:` names an existing node, and the parent chain has no cycle. Each entry in `children:` exists and has `parent:` set to this node.
- Each ID in `reqs:` exists, and that requirement's `refine:` names this file and node. Each requirement's `refine:` names an existing file and node that lists it in `reqs:`.
- `status: closed` needs every node answered. A team node whose whole audience is in `closed_with_missing` counts as settled; it needs `out_of_scope:` or `no_requirement:`.
- A requirement with status `approved`, `in-progress` or `done` needs its refine file `closed`.
- A requirement whose leaf node, or a node above it, has `source: assumption` has at least one `- ` line under `## Assumptions`. With assumptions, `approved` needs `review_by:`.
- `continues:` names an existing node, and `continues_item:` is in that node's `out_of_scope:`.
- A team node: `audience` handles are in `team.md`, are not `team` and have no duplicates; `policy` and `deadline` are set; every answer line is from an audience member and is not empty (an empty line does not count toward the policy); `answer:` is set only after the policy is met; `closed_with_missing` is exactly the audience minus the answerers.

The check does not judge whether a node is really a leaf or whether a named screen exists. You do that in `req-write`.

## Lifecycle

- A new file starts `open`. Nodes are added and answered over one or more sessions and people.
- `req-write` leaves the tree `open`, also when every node is answered. `req-check` has the requirements reviewed first: a finding may need one more question, and a closed tree takes none.
- `req-check` sets `status: closed` when every node is answered and leads to children, requirements, cuts or a `no_requirement` reason, and every review finding is fixed or kept with a reason.
- Never delete a refine file. The PR check (`check --base`) fails when one is deleted.
- A closed file takes no edit. To change it, the author opens it again: `status: open`, and the tree's `approved` requirements go back to `draft` until `req-check` has reviewed the change and closed the tree again. The check fails on an approved requirement whose tree is open.
- That works until a requirement that links to the tree is in a baseline (a `req/<X>` tag). From then on the check fails when the file changes or is deleted, and a change is a new requirement with `supersedes:`, written from a new tree.
- Cut work comes back as a new inbox item and a new refine file with `continues:` and `continues_item:`.

## Worked sample: a button colour change

Ayse writes one inbox line, `inbox/ayse-2026-12-08.md` line 1:

```text
- Change the colour of the button under the summary section on the order detail page to the new brand blue.
```

Facts first: `reqs/orders/REQ-orders-pay-button.md` already states the button and its grey colour, so triage classes the item `change`. The same Pay now button also shows on the order list page. N0 records the need in Ayse's words; it holds a `,`, so it is quoted. Two questions follow. N1 asks for the scope and cuts the order list page. N2 asks for the exact colour. The samples quote the colour codes; they would read the same without quotes.

The tree, `refine/pay-button-colour.md`, as it is after `req-check` reviewed the requirement and closed it:

```markdown
---
id: RF-pay-button-colour
source: inbox/ayse-2026-12-08.md#L1
author: ayse
status: closed
---
## Request
Change the colour of the button under the summary section on the order detail page to the new brand blue.

## N0 · Need
question: What goes wrong today, for whom, and how will you know that it works?
answer: "The Pay now button is grey, and users with an unpaid order do not see it as the next step. It works when the button has the brand blue of the other main buttons."
source: user
by: ayse
children: [N1]

## N1 · Release scope
parent: N0
question: Which Pay now buttons change colour in this release?
options: [Pay now button on the order detail page, Pay now button on the order list page]
recommended: [Pay now button on the order detail page]
answer: Pay now button on the order detail page
source: suggestion
by: ayse
children: [N2]
out_of_scope: [Pay now button on the order list page]

## N2 · Button colour
parent: N1
question: Which background colour should the Pay now button have?
options: ["#1A73E8", "#174EA6"]
recommended: ["#1A73E8"]
answer: "#1A73E8"
source: suggestion
by: ayse
reqs: [REQ-orders-pay-button-2]
```

N2 is a leaf. Its requirement, `reqs/orders/REQ-orders-pay-button-2.md`, supersedes the old one. Its ID is the old slug with the next number: an ID names the thing, never the value, so `...-pay-button-blue` would be wrong the day the colour changes again. It restates everything of the old requirement that still holds, because the old one stops counting. Its Rationale comes from the answer in N0:

```markdown
---
id: REQ-orders-pay-button-2
title: Brand blue Pay now button on the order detail page
area: orders
type: functional
status: draft
size: XS
author: ayse
release:
screen: orders/order-detail#summary
refine: RF-pay-button-colour#N2
depends_on: []
supersedes: REQ-orders-pay-button
source: inbox/ayse-2026-12-08.md#L1
review_by:
---
## Statement
While an order is unpaid, the system shall show a Pay now button with background colour #1A73E8 under the summary section of the order detail page.

## Rationale
Users with an unpaid order do not see the grey button as the next step. The brand blue of the other main buttons shows it.

## Acceptance criteria
- [AC1] Given an unpaid order, when the user opens the order detail page, then the summary section shows a button labelled "Pay now". (test: e2e)
- [AC2] Given an unpaid order, when the Pay now button is shown, then its background colour is #1A73E8. (test: unit)
- [AC3] Given a paid order, when the user opens the order detail page, then the summary section shows no Pay now button. (test: e2e)

## Assumptions
```

The old requirement, `reqs/orders/REQ-orders-pay-button.md`. Its only edit is `status: superseded`:

```markdown
---
id: REQ-orders-pay-button
title: Pay now button on the order detail page
area: orders
type: functional
status: superseded
size: S
author: mehmet
release: 2026-S50
screen: orders/order-detail#summary
refine: RF-order-pay#N2
depends_on: []
supersedes:
source: inbox/mehmet-2026-11-02.md#L3
review_by:
---
## Statement
While an order is unpaid, the system shall show a Pay now button with background colour #5F6368 under the summary section of the order detail page.

## Rationale
A user with an unpaid order needs a place to start the payment.

## Acceptance criteria
- [AC1] Given an unpaid order, when the user opens the order detail page, then the summary section shows a button labelled "Pay now". (test: e2e)
- [AC2] Given an unpaid order, when the Pay now button is shown, then its background colour is #5F6368. (test: unit)
- [AC3] Given a paid order, when the user opens the order detail page, then the summary section shows no Pay now button. (test: e2e)

## Assumptions
```

The old requirement keeps its link to its own closed tree, `refine/order-pay.md`. Like every tree, it starts with the need and then the scope question. Mehmet answered N2 in his own words, so its source is `user`. The answer holds `#` and `,`, so it is quoted:

```markdown
---
id: RF-order-pay
source: inbox/mehmet-2026-11-02.md#L3
author: mehmet
status: closed
---
## Request
Users must be able to pay an unpaid order.

## N0 · Need
question: What goes wrong today, for whom, and how will you know that it works?
answer: "A user with an unpaid order has no place to pay it, so support takes the payment by phone. It works when the user pays from the order detail page alone."
source: user
by: mehmet
children: [N1]

## N1 · Release scope
parent: N0
question: Where can the user pay an unpaid order in this release?
options: [on the order detail page, from a reminder email]
recommended: [on the order detail page]
answer: on the order detail page
source: suggestion
by: mehmet
children: [N2]
out_of_scope: [from a reminder email]

## N2 · Pay button
parent: N1
question: Where on the order detail page does the user start the payment?
options: [a button under the summary section, a button in the page header]
recommended: [a button under the summary section]
answer: "A grey button, #5F6368, under the summary section, labelled Pay now"
source: user
by: mehmet
reqs: [REQ-orders-pay-button]
```

A week later, Zeynep asks for the cut part. Her inbox item gets a new tree that continues N1 of the button tree. She has answered the need; the tree is open, so its unanswered node names an owner:

```markdown
---
id: RF-order-list-pay-button
source: inbox/zeynep-2026-12-15.md#L1
author: zeynep
status: open
continues: RF-pay-button-colour#N1
continues_item: Pay now button on the order list page
---
## Request
Use the brand blue for the Pay now button on the order list page too.

## N0 · Need
question: What goes wrong today, for whom, and how will you know that it works?
answer: "The order list still has the grey button, so the same button looks different on two pages. It works when both pages show the same blue."
source: user
by: zeynep
children: [N1]

## N1 · Release scope
parent: N0
question: Which buttons on the order list page change colour in this release?
options: [Pay now button, all primary buttons]
recommended: [Pay now button]
owner: zeynep
```

Ayse also asks the team whether the Pay now button label should show the order total. That question belongs to three people, so the tree has a team node. Two of three answered, which meets `quorum-2`. The answers agree, so `answer:` states it. Zeynep has not answered and nobody waits for her. Nothing is built, so the node ends with `no_requirement:`. The team node is the child of the need node. The tree, `refine/button-label.md`:

```markdown
---
id: RF-button-label
source: inbox/ayse-2026-12-09.md#L1
author: ayse
status: closed
---
## Request
Ask the team whether the Pay now button label should show the order total.

## N0 · Need
question: What goes wrong today, for whom, and how will you know that it works?
answer: "Two users called support last month because they were not sure how much the button would charge. It works when nobody has to ask."
source: user
by: ayse
children: [N1]

## N1 · Button label
parent: N0
question: Does the Pay now button label show the order total?
options: [yes, no]
audience: [ayse, mehmet, zeynep]
policy: quorum-2
deadline: 2026-12-12
- ayse: no (source: suggestion)
- mehmet: no (source: suggestion)
answer: no
no_requirement: The label stays Pay now; the total is already shown above the button.
```

The inbox markers for these items: `→ RF-order-list-pay-button` on Zeynep's line while her tree has no requirement, `→ REQ-orders-pay-button-2` on Ayse's first line (`inbox/ayse-2026-12-08.md`, line 1), and `→ RF-button-label` on Ayse's line in `inbox/ayse-2026-12-09.md`, because that tree builds nothing.

Mehmet asks for refunds. Nobody in the session knows in which currency a refund is paid, and finance is away. Mehmet lets the work go on with an assumption: N2 has `source: assumption` and his handle in `by:`. The question is a policy question, so the node has no `recommended:`. The tree stays `open` after `req-write`, although every node is answered: `req-check` closes it after the review. The tree, `refine/refund-currency.md`:

```markdown
---
id: RF-refund-currency
source: inbox/mehmet-2026-12-10.md#L1
author: mehmet
status: open
---
## Request
Refund a paid order to the card that paid it.

## N0 · Need
question: What goes wrong today, for whom, and how will you know that it works?
answer: "Support refunds by bank transfer today, which takes a week and needs the user's bank details. It works when a refund goes back to the card with no call to support."
source: user
by: mehmet
children: [N1]

## N1 · Release scope
parent: N0
question: Which refunds are in this release?
options: [full refund of an order, partial refund of an order]
recommended: [full refund of an order]
answer: full refund of an order
source: suggestion
by: mehmet
children: [N2]
out_of_scope: [partial refund of an order]

## N2 · Refund currency
parent: N1
question: In which currency is a refund paid?
options: [the currency of the payment, TRY only, I do not know; ask someone, Not in this release]
answer: the currency of the payment
source: assumption
by: mehmet
reqs: [REQ-pay-refund-currency]
```

Its requirement, `reqs/pay/REQ-pay-refund-currency.md`, names the assumption. Before it is approved, Mehmet sets `review_by:` to the release that revisits it:

```markdown
---
id: REQ-pay-refund-currency
title: Refund in the currency of the payment
area: pay
type: functional
status: draft
size: S
author: mehmet
release:
screen:
refine: RF-refund-currency#N2
depends_on: []
supersedes:
source: inbox/mehmet-2026-12-10.md#L1
review_by:
---
## Statement
When a full refund of an order is approved, the system shall pay the refund in the currency of the payment.

## Rationale
A refund in another currency changes the amount the user gets back.

## Acceptance criteria
- [AC1] Given an order paid with 100.00 EUR, when its full refund is approved, then the refund is 100.00 EUR. (test: integration)

## Assumptions
- A refund is paid in the currency of the payment; finance has not confirmed it (RF-refund-currency#N2).
```
