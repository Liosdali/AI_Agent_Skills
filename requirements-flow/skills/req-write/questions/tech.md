# Technology questions

Read for a new product, or when the request names or needs a technology choice. In an existing code repo, read the choices from the code first. Ask only what the code does not decide.

Each choice becomes its own requirement with `type: constraint`, for example "The system shall store orders in PostgreSQL 16." Write names and versions as exact values. The options are starting points: offer the ones that fit, and always allow an answer in the person's own words.

## Language

- Which programming language does the code use? Options: the language the team uses today; TypeScript; Python; Java or Kotlin; C#.
- Which version? Options: the current long-term support version; the version in use today.

## Framework

- Which framework? Options: the framework the team uses today; two or three frameworks that fit the language and the platform, named.
- Which version? Options: the current stable version; the version in use today.

## Database

- Where is the data stored? Options: a relational database, such as PostgreSQL or MySQL; a document database; files; a database service of the hosting provider.
- Is there an existing database to use? Options: no, a new one; yes, named.

## Hosting

- Where does it run? Options: the company's servers; a cloud provider, named; a platform service, named; the user's device only.
- Must the data stay in one place? Options: no; in one country or region, named; on company servers only.

## Third-party services

- Which outside services does it use? Options for each need: payment, sign-in with an outside account, email sending, text messages, maps; name a provider for each.
- Is an account or a contract already in place for that service? Options: yes, named; no, choose one; a person decides, named.
- What happens when the service is not available? Options: the action fails with a message, in quotes; the action is queued and tried again; a second provider is used. This answer is behaviour, so it becomes a `type: functional` requirement.
