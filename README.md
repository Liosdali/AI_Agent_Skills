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

With other tools, use the install script:

```sh
git clone https://github.com/Liosdali/AI_Agent_Skills.git
cd AI_Agent_Skills/project-architecture
sh install.sh /path/to/project --src-root src
```

See the [install guide](project-architecture/README.md) for settings by project type, the remaining steps and troubleshooting.

## License

[MIT](LICENSE)
