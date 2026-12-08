# AI Agent Skills

Installable kits for projects that work with AI agents.

| Kit | What it provides |
|---|---|
| [Project Architecture](project-architecture/README.md) | A file structure you can trace from a screen to its code, rules for AI agents and an automatic check that keeps everyone inside the structure |
| [Requirements Flow](requirements-flow/README.md) | From a one-line request to verified code: question rounds, small requirements, comparison against other people's work, equal-voice decisions on conflicts, one compiled file per release, implementation and verification |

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

The requirements kit adds these skills (details in its [README](requirements-flow/README.md#skills)):

| Skill | What it does |
|---|---|
| `install` | Installs the kit into the open repo after you approve the settings |
| `req-write` | Turns a request of any size into small, testable requirements through rounds of questions |
| `req-check` | Runs the check and reviews requirements for quality; lists open questions by owner |
| `req-compare` | Compares your branch's requirements with `main` and open PRs and writes the report |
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
