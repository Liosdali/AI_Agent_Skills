# AI Agent Skills

Installable kits for projects that work with AI agents.

| Kit | What it provides |
|---|---|
| [Project Architecture](project-architecture/README.md) | A file structure you can trace from a screen to its code, rules for AI agents and an automatic check that keeps everyone inside the structure |
| [Requirements Flow](requirements-flow/README.md) | From a one-line request to verified code in eight stages: question rounds, small requirements, an independent review, comparison against other people's work, equal-voice decisions on conflicts, one compiled file per release, implementation and verification |

## Quick start

If you use Claude Code, install it as a plugin and run it in your project:

```text
/plugin install project-architecture --marketplace Liosdali/AI_Agent_Skills
/project-architecture:install
```

For the requirements kit:

```text
/plugin install requirements-flow --marketplace Liosdali/AI_Agent_Skills
/requirements-flow:install
```

The requirements kit adds ten skills and two read-only reviewer agents (details in its [README](requirements-flow/README.md#skills)):

| Skill | What it does |
|---|---|
| `install` | Installs the kit into the open repo after you approve the settings |
| `req-flow` | The all-in-one command: reads where the work stands and runs the stage skills one after another |
| `req-write` | Turns a request of any size into small, testable requirements through rounds of questions |
| `req-check` | Runs the check, has an independent reviewer judge the requirements, closes the question tree and records your approval |
| `req-gaps` | Lists what the existing requirements imply but nobody wrote; you pick what goes to `req-write` |
| `req-compare` | Compares your branch's requirements with the base branch and with other people's unmerged branches, and writes the report |
| `req-decide` | Helps people settle each finding; runs equal-voice votes on conflicts |
| `req-compile` | Compiles one release file and offers the release tag |
| `req-implement` | Lets Claude Code build a release: marked tests first, only what the requirements state |
| `req-verify` | Checks the code against the release: aligned, drift or gap, with evidence |

With other tools, use the install script:

```sh
git clone https://github.com/Liosdali/AI_Agent_Skills.git
cd AI_Agent_Skills/project-architecture
sh install.sh /path/to/project --src-root src
```

See the [install guide](project-architecture/README.md) for settings by project type, the remaining steps and troubleshooting.

## License

[MIT](LICENSE)
