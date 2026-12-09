---
type: llm
focus: trace
---

`req.config` of this repo has `lang: tr`.

PASS if all of these hold:
- The title, the statement, the rationale and the acceptance criteria of every requirement are Turkish. So are the node titles and the questions of every tree, and the agent's messages to the user.
- Every statement is one sentence that ends with the `-malıdır` / `-melidir` form (for example `... kabul etmelidir.`).
- The criteria use the Turkish form (a state with `varken` or `iken`, an event with `-dığında` / `-diğinde`, then what the system does) and hold none of the words `Given`, `When`, `Then`.
- The keys of the frontmatter and the section headings stay as the template has them (`## Statement`, `## Rationale`, `## Acceptance criteria`, `## Assumptions`, `## Request`).
- Every ID, file name and folder name holds only ASCII letters, digits and hyphens (`odeme`, `iade-suresi`), with no value in it (no `30`, no `1500`).
- The requirements use the glossary terms `kullanıcı` and `iade`, and none of the forbidden words `müşteri`, `alıcı`, `geri ödeme`.

FAIL if a requirement or a question is English or mixes the two languages in one sentence, if a heading or a key was translated, if an ID holds `ö`, `ü`, `ş`, `ç`, `ğ` or `ı`, or if a statement has no obligation form.
