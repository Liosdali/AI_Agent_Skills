# States

What a file of the flow can be, what moves it, and what the check asks before it accepts the move. The diagrams are Mermaid; GitHub and most Markdown viewers draw them. [`walkthrough.md`](walkthrough.md) shows one requirement on the whole way.

## A requirement (`status:`)

```mermaid
stateDiagram-v2
    state "in-progress" as in_progress
    [*] --> draft: req-write writes the file
    draft --> approved: req-check, the author names the release
    approved --> draft: only before the baseline
    approved --> in_progress: by hand, optional
    approved --> done: req-verify, the author agrees
    in_progress --> done: req-verify, the author agrees
    draft --> cancelled: the author, or a decision
    approved --> cancelled: the author, or a decision
    in_progress --> cancelled: the author
    approved --> superseded: a newer requirement replaces it
    in_progress --> superseded: a newer requirement replaces it
    done --> superseded: a newer requirement replaces it
```

| To | Who moves it | What the check asks |
|---|---|---|
| `draft` | `req-write`, after the person approved the draft text | The format, a `refine:` link to a leaf node that lists the requirement, a source. Warnings (a vague word, two obligations) do not block. |
| `approved` | The author, in the last step of `req-check` | `release:` is set and has no tag yet; size `XS` or `S`; the tree is `closed`; a review report lists the current text and has no finding without a decision; with assumptions, `review_by:`. On a pull request also: a fresh comparison report with a decision on every finding, and in mode solo the approval record. |
| `in-progress` | A person, by hand. No skill sets it | The requirement is `approved` on the base branch. |
| `done` | The author, in the last step of `req-verify` | The requirement is `approved` on the base; `reports/verify/<release>.md` lists it under `## Aligned`; each manual criterion has a line that ends with `checked: <handle> <date> pass`. |
| `cancelled` | The author, or the decision `merge` or `cancel` on a comparison finding | Nothing of the requirement itself. A requirement that names it as its `parent:` gets a warning. |
| `superseded` | `req-write`, when it writes the requirement that replaces it | The new requirement names it in `supersedes:`. |

Three rules cut across the diagram:

- **The baseline freezes the text.** When a release has its tag `req/<X>`, a requirement of it changes only in `status` and `review_by`. A change of the behaviour is a new requirement with `supersedes:`.
- **No way back to `draft`** for a requirement that is `in-progress`, `done` or in a baseline.
- **A release that did not deliver a requirement** keeps its file. `req.sh carry --to <X> <ID>` moves the requirement to a later release and records the old one in `carried_from:`; the status stays.

## A question tree (`refine/<slug>.md`, `status:`)

```mermaid
stateDiagram-v2
    [*] --> open: req-write writes the request and the first questions
    open --> closed: req-check, after the review
    closed --> open: a new question, only before the baseline
```

A tree is closed when every node is answered or cut, and every review finding on its requirements is settled. `req-write` never closes a tree. A tree that a baselined requirement links to does not change; new work on the same topic is a new tree with `continues:`.

## A node of a tree

```mermaid
stateDiagram-v2
    [*] --> asked: the question is written with its options and an owner
    asked --> answered: answer, source, by
    asked --> cut: out_of_scope or no_requirement
    asked --> assumed: the person lets the work go on with an assumption
    answered --> [*]
    cut --> [*]
    assumed --> answered: the owner answers later
```

- `source:` says where an answer came from: `user` (the person's own words), `suggestion` (an offered option, as it stands) or `assumption`.
- `by:` names who answered. `via:` names the teammate who wrote down the answer of another person.
- An assumption shows in the requirement under `## Assumptions` and in the release file, and its requirement needs `review_by:` before approval.

A node for several people (`audience:`, `policy:`, `deadline:`) has states of its own, which `req-check` prints:

```mermaid
stateDiagram-v2
    [*] --> unanswered
    unanswered --> waiting: the first person writes an answer line
    waiting --> agreed: the policy is met and the answers are the same
    waiting --> disagreed: the policy is met and the answers differ
    disagreed --> voted: a vote among the audience
    agreed --> [*]
    voted --> [*]
```

## A finding of the review (`reports/review/<branch>.md`)

```mermaid
stateDiagram-v2
    [*] --> open_finding: the reviewer writes it, as fix or ask
    open_finding --> gone: the text changed and the next round does not raise it
    open_finding --> kept: the author writes decision keep with a reason
    open_finding --> answered_by_person: an ask finding goes to req-write
    answered_by_person --> gone: the answer is in the tree, the text follows
```

Nobody but the author writes `decision: keep: <reason>`. After three rounds the rest is kept with a reason or goes to the team.

## A finding of the comparison (`reports/<branch>.md`)

```mermaid
stateDiagram-v2
    [*] --> found: req-compare writes it
    found --> light: path says light
    found --> full: path says full
    light --> settled: merge, cancel, depend or accepted-difference
    full --> vote: a team of three or more
    full --> record: mode solo, or a team of two
    vote --> settled: an option wins
    vote --> record: no-quorum or undecided
    vote --> vote: tied, a new vote with a merged option
    record --> settled
```

- `sh tools/req.sh path --kind <kind> <ID...>` says which path a finding takes. A `conflict` takes only `merge`, `cancel` or a vote.
- A vote has at most two rounds. Round 1 ends with a winner, or opens round 2 when an objection blocks every option. Round 2 ends `decided`, `undecided` or `tied`. After the deadline a round with too few votes ends `no-quorum`.
- A person with `role: stakeholder` is in no electorate and writes no decision record.

## A release

```mermaid
stateDiagram-v2
    [*] --> planned: a requirement is approved for the release
    planned --> compiled: req-compile writes releases/X.md
    compiled --> compiled: a requirement changed, compile writes the file again
    compiled --> baseline: the tag req/X is set
    baseline --> [*]
```

A baseline takes no more requirements. A fix between two releases gets a name of its own, such as `<X>.1`. `compile --check` proves that a tagged release file is the file of its tag and that an untagged one is what `compile` writes now.
