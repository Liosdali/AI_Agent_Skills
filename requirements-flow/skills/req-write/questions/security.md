# Security questions

Read when the request signs a user in, keeps a session, takes input from outside (a form, a file, an API call), holds a secret or stores data that must be protected. The options are starting points: offer the ones that fit, and always allow an answer in the person's own words.

The sections follow chapters of the OWASP Application Security Verification Standard (ASVS) 5.0. The standard lists what to verify in code; this bank holds only the questions whose answer is a product decision. Who may do what is in `access.md`, and personal data is in `privacy.md`. What a law or a contract asks is a policy question (`SKILL.md` step 6.4): recommend nothing there.

## Sign-in (Authentication)

- How does a user prove who they are? Options: e-mail and password; a single sign-on provider, named; a one-time code by e-mail or SMS; a passkey.
- Is a second factor needed? Options: no; for every user; for some roles, named; for some actions, named, such as a payout.
- What happens after wrong attempts? Options: nothing; a delay that grows; the account is locked after a number of attempts, such as 5, for a time, such as 15 minutes. Say what the user sees, in quotes.
- How does a user get back in without the password? Options: a link by e-mail that works once and for a time, such as 30 minutes; through support only.
- What must a password meet? Options: a minimum length, such as 12 characters; a check against known leaked passwords; no rule beyond the provider's.

## Sessions (Session Management)

- How long does a session last without activity? Options: a time, such as 30 minutes or 14 days; until the user signs out.
- What ends every session of a user? Options: a password change; a role change; an admin action; nothing.
- May one account be signed in on several devices at once? Options: yes; yes, and the user sees the list and can end one; no, a new sign-in ends the old one.

## Input and business rules (Validation and Business Logic)

- What happens to a request with a value outside the allowed range, sent without the screen? Options: it is refused and nothing changes; it is refused and recorded. This answer gets its own acceptance criterion.
- What is the limit on how often one user may do this? Options: no limit; a number in a time, such as 5 per minute; one at a time. Say what the user sees at the limit, in quotes.
- Which steps must happen in order, so that a later one is refused without the earlier one? Name them, such as "pay" before "ship".

## Files (File Handling)

- Which files may a user upload? Options: the types, named; the largest size, such as 10 MB; the largest number.
- Who may download an uploaded file? Options: only the uploader; the people who may see the record; anyone with the link, for a time.
- What happens to a file that fails the checks? Options: it is refused with a message, in quotes; it is kept apart for an admin.

## API (API and Web Service)

- Who may call it? Options: signed-in users of the product; other systems with a key, named; the public.
- What is the limit per caller? Options: a number in a time, such as 100 per minute; none.

## Secrets and transport (Cryptography, Secure Communication)

- Which data must be unreadable in storage, also for an admin of the database? Options: none beyond passwords; the fields, named.
- Which secrets of other systems does it hold, and who may see or change them? Options: nobody sees them after they are saved; admins.

## Security logs and errors (Security Logging and Error Handling)

- Which events must be recorded for a later inquiry? Options: sign-ins and failed sign-ins; changes of roles and permissions; every refused request.
- What may an error message show to the user? Options: a fixed text and a reference number, in quotes; the reason, when it is the user's own input.
- Who is told when something looks like an attack, such as many failed sign-ins? Options: nobody; an admin, by a channel, named.
