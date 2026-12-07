# Screen questions

Read for anything a user sees on a screen. Look up the screen and section names in the code repo first; ask only what you cannot find. The options are starting points: offer the ones that fit, and always allow an answer in the person's own words.

## Location

- On which screen does it appear? Options: the screens found in the code repo, by name.
- In which section of that screen? Options: the sections of that screen.
- In which row or position? Options: above a named element; below a named element; in place of a named element; at the end of the section.
- Write the place as screen › section › row. The requirement gets `screen: <menu>/<screen>#<section>`, and the row goes into the statement or a criterion.

## States

- What does the user see when there is no data yet? Options: a message with a next step, in quotes; an empty list; the section is hidden.
- What does the user see while it loads? Options: a spinner; placeholder rows; the old content until the new content arrives.
- What does the user see on success? Options: a short message, in quotes; the updated item; a move to another screen, named.
- What does the user see on an error? Options: a message in place with a retry button; a message at the top of the screen; a full error screen.

## Exact copy

- What is the exact text of each label, button and message? Options: your proposed text in quotes; the person may change it. The criteria quote the final text.
- In which languages must the text exist? Options: the language in `req.config`; the languages from the product questions.

## Destructive actions

- Does the action delete or change something that cannot be restored? Options: yes; no; it can be restored for a time, such as 30 days.
- What does the confirmation say? Options: a title that names the object, such as "Delete order 1042?", with the buttons "Delete" and "Cancel"; the user types the object's name for a large deletion.
- Recommend a confirm button that names the action. Do not offer "OK" or "Yes".

## Edits to verified values

- A user edits a value that was verified, such as an email address, a phone number or an approved amount. What is reset? Options: the value becomes unverified and needs a new check; the old value stays active until the new one is verified; the edit is blocked.
- Who is told about the edit? Options: nobody; the user, at the old address; an admin.
