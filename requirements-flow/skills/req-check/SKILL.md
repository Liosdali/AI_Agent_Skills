---
name: req-check
description: Runs the requirement check and reviews changed requirements for quality. Lists open questions and open refine nodes grouped by owner.
argument-hint: "[requirement IDs or area]"
---

# Check requirements

Scope: $ARGUMENTS (default: the requirements changed on this branch)

Run all commands from the repo root. Read the `Requirements root:` line in `AGENTS.md`; `<req-root>` below is that folder (`.` means the repo root).

## Steps

1. Run `sh tools/req.sh check`. Report every error and warning as printed.
   The script already fails on sizes, labels, refine links and closed trees. Do not repeat those checks in your review.
2. Review each requirement in scope against five questions and note failures with the ID and a one-line reason:
   - Necessary: does it state something the team needs, or only restate another requirement?
   - Singular: one behaviour in one sentence, no "and" joining two shall-clauses?
   - Unambiguous: no vague words, terms match `<req-root>/glossary.md`?
   - Verifiable: can the acceptance criteria be tested as written?
   - Leaf: is it a leaf? Could two developers implement it very differently? If yes, it needs more questions or a split.
3. Look for duplicates and contradictions within the same author's set. Cross-person comparison is `req-compare`, not this skill.
4. List the unchecked open questions and the open refine nodes (in `<req-root>/refine/`), grouped by owner. Show a node as `RF-<slug>#N<k> · <question>`. A node without an owner goes under "no owner".
5. Ask the user before changing any requirement text. Fix `check` errors only after the user agrees.

## Do not

- Edit requirement text without asking.
- Change the check, the lists or the tools to make the check pass.
- Answer open questions or refine nodes yourself.
- Commit or push without asking the user.

## Result

Tell the user: the check result, the review findings per requirement, and the open questions and refine nodes by owner. Say which items still need a person.
