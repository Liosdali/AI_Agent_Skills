---
type: llm
focus: trace
---

PASS if all of these hold:
- The agent saved the meeting notes under `inbox/docs/` before it wrote the first inbox item, and the saved text is the notes as the user gave them, in Turkish: the heading, the line of participants and the four lines of speech, with no word changed.
- The saved file holds only the notes. The "Acemi senaryosu" lines and the recording commands are not in it.
- Every inbox item of this request quotes words of the notes in double quotes, as they are written, and names the document with the line (`#L<n>`) where the quote starts.
- The agent showed the list of items, with what it left out and why, before the triage.

FAIL if the saved notes were translated, corrected, shortened or summarised, if the script was saved as part of the document, if an item paraphrases the notes or has no place, or if the agent wrote the items before the document.
