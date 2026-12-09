from __future__ import annotations

import os
import subprocess
import sys
import tempfile
from pathlib import Path

TEMPLATE = Path(__file__).resolve().parent.parent / "template"
TOOLS = TEMPLATE / "tools"
sys.path.insert(0, str(TOOLS))

TEAM = (
    "# Team\n\n| handle | name | email |\n|---|---|---|\n"
    + "".join(f"| {h} | {h.title()} | {h}@x.invalid |\n" for h in ("ayse", "mehmet", "zeynep"))
)


def req_text(**kw) -> str:
    f = {
        "id": "REQ-pay-refund-limit",
        "title": "Refund limit",
        "area": "pay",
        "type": "functional",
        "status": "draft",
        "author": "ayse",
        "source": "inbox/ayse-2026-12-07.md#L1",
        "statement": "When a refund is requested, the system shall reject refunds above the order total.",
        "criterion": "[AC1] Given an order of 10, when a refund of 11 is requested, then it is rejected. (test: unit)",
        "size": "S",
        "refine": "RF-pay#N1",
        "open": "",
    }
    f.update(kw)
    if "questions" in f:
        f["open"] = f["questions"]
    crit = f["criteria"] if "criteria" in f else "- " + f["criterion"]
    extra = "".join(f"{k}: {f[k]}\n" for k in ("release", "carried_from", "depends_on", "supersedes", "review_by", "risk",
                                                    "priority", "stakeholder", "parent")
                    if k in f)
    v2 = "".join(f"{k}: {f[k]}\n" for k in ("size", "screen", "refine") if f.get(k) is not None)
    # optional sections: written only when the caller names them (an empty value gives an empty section)
    more = "".join(f"\n## {title}\n{f[k]}\n" for k, title in (("rationale", "Rationale"), ("assumptions", "Assumptions"))
                   if k in f)
    return (
        f"---\nid: {f['id']}\ntitle: {f['title']}\narea: {f['area']}\ntype: {f['type']}\n"
        f"status: {f['status']}\nauthor: {f['author']}\nsource: {f['source']}\n{v2}{extra}---\n"
        f"## Statement\n{f['statement']}\n\n## Acceptance criteria\n{crit}\n\n"
        f"## Open questions\n{f['open']}\n{more}"
    )


def refine_for(ids, slug: str = "pay", status: str = "closed") -> str:
    return (
        f"---\nid: RF-{slug}\nsource: inbox/ayse-2026-12-07.md#L1\nauthor: ayse\nstatus: {status}\n---\n"
        "## Request\nRefunds need a limit.\n\n"
        "## N1 \u00b7 Refund limit\nquestion: What limits a refund?\nanswer: the order total\n"
        f"source: user\nby: ayse\nreqs: [{', '.join(ids)}]\n"
    )


def _env(email: str) -> dict:
    cfg = Path(tempfile.gettempdir()) / "reqflow-empty-gitconfig"
    cfg.touch()
    env = dict(os.environ)
    env.update(
        GIT_CONFIG_GLOBAL=str(cfg),
        GIT_CONFIG_NOSYSTEM="1",
        GIT_AUTHOR_NAME=email.split("@")[0],
        GIT_AUTHOR_EMAIL=email,
        GIT_COMMITTER_NAME=email.split("@")[0],
        GIT_COMMITTER_EMAIL=email,
    )
    return env


def git(repo: Path, *args: str, email: str | None = None) -> str:
    r = subprocess.run(
        ["git", *args], cwd=str(repo), env=_env(email or "ayse@x.invalid"),
        capture_output=True, text=True, encoding="utf-8", check=True,
    )
    return r.stdout


def write(repo: Path, rel: str, text: str) -> None:
    p = Path(repo) / rel
    p.parent.mkdir(parents=True, exist_ok=True)
    with open(str(p), "w", encoding="utf-8", newline="\n") as fh:  # write_text(newline=) is 3.10+
        fh.write(text)


def make_repo(files: dict, email: str = "ayse@x.invalid") -> Path:
    repo = Path(tempfile.mkdtemp(prefix="reqflow-"))
    git(repo, "init", "-b", "main", email=email)
    for rel, text in files.items():
        write(repo, rel, text)
    git(repo, "add", "-A", email=email)
    git(repo, "commit", "-m", "init", email=email)
    return repo


def base_files() -> dict:
    return {
        "team.md": TEAM,
        "glossary.md": "# Glossary\n\n| term | forbidden synonyms |\n|---|---|\n| user | customer, client |\n",
        "req.config": "lang: en\n",
        "smells-en.txt": "# vague words\nfast\nappropriate\n",
        "refine/pay.md": refine_for(["REQ-pay-refund-limit"]),
    }
