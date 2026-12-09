"""The commit guard: which shell commands skip the Git hooks.

Claude Code runs `req.py guard --hook` before a shell command (PreToolUse). The guard reads the command as a
shell would, word by word, so it blocks `git commit -n` and lets `grep -r "--no-verify" docs/` pass. It is a guard
for an agent that takes a shortcut, not a wall: a script, an alias or a variable can still hide the option.
The gate that cannot be skipped is the pull-request check."""
from __future__ import annotations

import re
import shlex
from typing import List, Optional

_SEPARATORS = {";", "&", "&&", "|", "||", "(", ")", "{", "}", "!", "|&", ";;"}
_WRAPPERS = {"command", "exec", "sudo", "time", "env", "nohup", "builtin", "call", "start", "cmd", "/c"}
_SHELLS = {"sh", "bash", "zsh", "dash", "ksh", "pwsh", "powershell"}
# git options before the subcommand that take the next word as their value
_GIT_VALUE = {"-C", "-c", "--git-dir", "--work-tree", "--namespace", "--exec-path", "--super-prefix",
              "--config-env"}
# subcommands that run a hook and take --no-verify
_NO_VERIFY = {"commit", "merge", "push", "pull", "am", "rebase"}
# `git commit` options that take the next word as their value
_COMMIT_VALUE = {"-m", "-F", "-C", "-c", "-t", "--message", "--file", "--reuse-message", "--reedit-message",
                 "--author", "--date", "--template", "--cleanup", "--fixup", "--squash", "--trailer",
                 "--pathspec-from-file"}
_VALUE_LETTERS = "mFCctSu"  # in a cluster of short options, the rest belongs to this letter
_FALLBACK = re.compile(r"\bgit\b[^|;&\n]*\b(commit|merge|push|pull|am|rebase)\b[^|;&\n]*"
                       r"(--no-verif|\s-[A-Za-z]*n[A-Za-z]*\b)|core\.hookspath", re.I)
WHY = ("The kit's rule: fix what the hook reports and commit again. Nothing is committed past the hooks "
       "(AGENTS.md, 'Never').")


def _name(word: str) -> str:
    return re.split(r"[\\/]", word)[-1].lower().replace(".exe", "")


def _git_words(words: List[str]) -> Optional[str]:
    """The reason why this one command, given as words, skips the hooks; None when it does not."""
    i = 0
    while i < len(words) and (re.match(r"^[A-Za-z_][A-Za-z0-9_]*=", words[i]) or _name(words[i]) in _WRAPPERS):
        i += 1
    if i >= len(words):
        return None
    head = _name(words[i])
    if head in _SHELLS:  # sh -c '<command>': read the inner command the same way
        for n in range(i + 1, len(words) - 1):
            if re.match(r"^-[a-z]*c$", words[n]) or words[n].lower() in ("-command", "-c"):
                return skips_hooks(words[n + 1])
        return None
    if head != "git":
        return None
    i += 1
    while i < len(words) and words[i].startswith("-"):  # options of git itself
        low = words[i].lower()
        value = words[i + 1] if words[i] in _GIT_VALUE and i + 1 < len(words) else low.partition("=")[2]
        if (words[i] == "-c" or low.startswith("--config-env")) and value.lower().startswith("core.hookspath"):
            return "`git -c core.hooksPath=...` runs the command without the repo's hooks"
        i += 2 if words[i] in _GIT_VALUE else 1
    if i >= len(words):
        return None
    sub, rest = words[i].lower(), words[i + 1:]
    if sub == "config":
        plain = [w for w in rest if not w.startswith("-")]
        verb = ""
        if plain and plain[0].lower() in ("set", "get", "unset", "list", "edit"):  # git 2.46: git config <verb>
            verb, plain = plain[0].lower(), plain[1:]
        if not (plain and plain[0].lower() == "core.hookspath"):
            return None
        unset = verb == "unset" or any(w in ("--unset", "--unset-all") for w in rest)
        reads = verb == "get" or any(w.startswith("--get") for w in rest) or (len(plain) == 1 and verb != "set")
        keeps = len(plain) > 1 and plain[1].rstrip("/") in (".githooks", "./.githooks")
        if unset or not (reads or keeps):
            return "`git config core.hooksPath` points Git away from .githooks, so the commit hook no longer runs"
        return None
    if sub not in _NO_VERIFY:
        return None
    n = 0
    while n < len(rest):
        w = rest[n]
        if w == "--":
            break
        if w.startswith("--"):
            if len(w) >= len("--no-ver") and "--no-verify".startswith(w):
                return "`git %s --no-verify` skips the hooks" % sub
            if w in _COMMIT_VALUE:
                n += 1
        elif w.startswith("-") and len(w) > 1:
            for ch in w[1:]:
                if ch in _VALUE_LETTERS:
                    if w.endswith(ch) and ch in "mFCct":
                        n += 1  # the value is the next word
                    break
                if ch == "n" and sub in ("commit", "am"):
                    return "`git %s -n` is --no-verify: it skips the hooks" % sub
        n += 1
    return None


def skips_hooks(command: str) -> Optional[str]:
    """The reason why a shell command line skips the Git hooks, or None. A command that cannot be read as words
    (an open quote, a here-document) is judged by a pattern, and in doubt it is blocked."""
    text = command.replace("\r", "").replace("\n", " ; ")
    try:
        lex = shlex.shlex(text, posix=True, punctuation_chars=True)
        lex.whitespace_split = True
        lex.commenters = ""
        tokens = list(lex)
    except ValueError:
        return "this command line skips the Git hooks, or hides whether it does" if _FALLBACK.search(command) else None
    words: List[str] = []
    for t in tokens + [";"]:
        if t in _SEPARATORS or (t and set(t) <= set(";&|()")):
            reason = _git_words(words) if words else None
            if reason:
                return reason
            words = []
        else:
            words.append(t)
    return None
