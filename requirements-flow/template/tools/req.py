#!/usr/bin/env python3
"""requirements-flow CLI. Run through req.sh. Python 3.8+, stdlib only.

Exit codes:
  0  done, nothing stands in the way
  1  the command ran and the answer is no: check found errors, trace found a criterion without a test, a
     release cannot be compiled, a vote has errors. The lines are on stdout.
  2  check --hook only: the edit is blocked. The lines are on stderr.
  3  the command could not run: a bad argument, git failed, a file cannot be read, uncommitted changes.
     The reason is on stderr."""
from __future__ import annotations

import argparse
import json
import os
import re
import shutil
import sys
import tempfile
import traceback
from datetime import date
from pathlib import Path
from typing import List, Optional, Tuple

REQ_ROOT = os.environ.get("REQ_ROOT", ".")
# REQ_REPO: the repo to work on when these tools are not the ones in its tools/ folder. CI sets it to run the tools
# of the base branch on the files of a pull request, so that a pull request cannot change its own judge.
REPO = Path(os.environ["REQ_REPO"]).resolve() if os.environ.get("REQ_REPO") else Path(__file__).resolve().parent.parent

OK, NO, BLOCK, FAILED = 0, 1, 2, 3

sys.path.insert(0, str(Path(__file__).resolve().parent))
try:
    from reqlib import __version__
    from reqlib.approval import approval_path, approval_text, check_approval, to_approve
    from reqlib.baseline import OPEN, baselined, carry_text, check_baseline, check_refine_baseline, tag_issues
    from reqlib.build import compile_current, compile_errors, compile_release, load_results
    from reqlib.checks import check_inbox, check_requirements
    from reqlib.export import export_data, history_lines, metrics_data, metrics_lines, open_nodes
    from reqlib.gitutil import GitError, baseline_tags, current_branch, dirty, git, read_files, read_tree
    from reqlib.guard import WHY, skips_hooks
    from reqlib.refine import check_refines, load_refines
    from reqlib.report import (KINDS, _baseline_ids, base_settings, check_pr, finding_path, hashes,
                               keep_decisions, report_path, set_hash)
    from reqlib.review import check_review, review_hash, to_review
    from reqlib.model import (RELEASE_RE, Issue, ParseError, _join, accepted_issues, config_issues, config_mode,
                              drop_accepted, load_absolutes, load_accepted, load_config, load_glossary,
                              load_requirements, load_smells, load_team, load_terms, parse_acs, read_text,
                              release_key, team_issues)
    from reqlib.records import decider_of, load_records
    from reqlib.overview import (LIMIT, answer_stats, candidate_lines, impact_lines, pr_lines, question_lines,
                                 remote_work, status_lines, summary_lines)
    from reqlib.results import judge, read_results
    from reqlib.trace import (DATA_DIRS, ReleaseReq, _trace_text, code_files, excluded, find_markers,
                              parse_release, trace_data)
    from reqlib.votes import NO_WINNER, start, tally
except Exception as e:  # tools/ is incomplete, or req.py and reqlib/ come from two kit versions
    sys.stderr.write("error: the requirements tools cannot be loaded (%s: %s). Replace tools/req.py, tools/req.sh "
                     "and tools/reqlib/ with the files of one kit version\n" % (type(e).__name__, e))
    sys.exit(BLOCK if "--hook" in sys.argv else FAILED)  # the hook must not pass an edit it could not check


class Stop(Exception):
    """The command cannot run. The message goes to stderr; the exit code is 3 (2 in hook mode)."""


def _json(data) -> None:
    """Print data for a program: JSON in UTF-8, keys in the order they were written. The exit code of the
    command stays what it is without --json."""
    print(json.dumps(data, ensure_ascii=False, indent=2))


def need_clean(*folders: str) -> None:
    """compare-hash, check --base and compile need their input folders committed."""
    issue = dirty_error(*folders)
    if issue:
        raise Stop(issue.message)


def dirty_error(*folders: str) -> Optional[Issue]:
    for name in folders:
        path = _join(REQ_ROOT, name)
        if dirty(REPO, path):
            return Issue("error", path, "%s has uncommitted changes; commit requirement changes first" % path)
    return None


def release_name(name: str) -> str:
    if not RELEASE_RE.match(name or ""):
        raise Stop("%s: release name may hold only letters, digits, '.', '_' and '-' "
                   "and must start with a letter or digit" % name)
    return name


def _mode_team() -> Tuple[str, list]:
    """(mode of req.config, members of team.md); a file that cannot be read gives the defaults, and `check`
    reports it."""
    try:
        return config_mode(load_config(REPO, REQ_ROOT)), load_team(REPO, REQ_ROOT)
    except ParseError:
        return "team", []


ACCEPTED_DROPPED = 0  # warnings that the last collect() left out because accepted.md accepts them


def collect(base: Optional[str] = None, approval: bool = True) -> Tuple[list, list, List[Issue]]:
    """Everything `check` reports: (requirements, refine files, issues). `compile` runs the same collection,
    so a release never holds a requirement that the check rejects. approval=False leaves out the approval record
    of mode solo: `approve` writes it for a branch that passes everything else."""
    global ACCEPTED_DROPPED
    reqs, issues = load_requirements(REPO, REQ_ROOT)
    baseline = baselined(REPO, REQ_ROOT)  # once; its cost does not grow with the number of requirements
    refines: list = []
    mode, team = "team", []
    accepted: list = []
    try:
        cfg = load_config(REPO, REQ_ROOT)
        lang = cfg.get("lang", "en")
        mode = config_mode(cfg)
        team = load_team(REPO, REQ_ROOT)
        issues += config_issues(cfg, REQ_ROOT, team) + team_issues(team, REQ_ROOT)
        issues += check_requirements(reqs, team, load_glossary(REPO, REQ_ROOT),
                                     load_smells(REPO, REQ_ROOT, lang), lang, REQ_ROOT,
                                     load_absolutes(REPO, REQ_ROOT, lang))
        refines, refine_issues = load_refines(REPO, REQ_ROOT)
        issues += refine_issues + check_refines(refines, reqs, team, REPO, REQ_ROOT)
        issues += check_refine_baseline(REPO, REQ_ROOT, refines, baseline)
        accepted = load_accepted(REPO, REQ_ROOT)
        issues += accepted_issues(accepted, reqs, team, REQ_ROOT)
    except ParseError as e:  # team.md, glossary.md, req.config or a word list; the message starts with the file
        where, _, msg = str(e).partition(": ")
        issues.append(Issue("error", where, msg))
    issues += check_inbox(REPO, REQ_ROOT, strict=bool(base))
    issues += check_baseline(REPO, REQ_ROOT, reqs, baseline)
    issues += tag_issues(REPO, REQ_ROOT, reqs)
    if base:
        issue = dirty_error("reqs", "refine")
        if issue:
            issues.append(issue)
        # who decides and who approves is read from the base: a branch does not change its own gates
        mode, team, notes = base_settings(REPO, REQ_ROOT, base, mode, team)
        issues += notes
        issues += check_pr(REPO, REQ_ROOT, base, reqs, baseline, mode, team)
        issues += check_review(REPO, REQ_ROOT, base, reqs)
        if mode == "solo" and approval:
            issues += check_approval(REPO, REQ_ROOT, base, reqs, team)
    issues, ACCEPTED_DROPPED = drop_accepted(issues, accepted, reqs)
    return reqs, refines, issues


def _edit_is_outside() -> bool:
    """check --hook --tool-input: Claude Code sends the tool call as JSON on stdin. True only when the edited
    file is certainly not requirement data; then the check has nothing new to say. Any doubt means a full check."""
    try:
        data = json.loads(sys.stdin.buffer.read().decode("utf-8", "replace") or "{}")
        raw = (data.get("tool_input") or {}).get("file_path")
        if not isinstance(raw, str) or not raw.strip():
            return False
        if os.name == "nt" and raw.startswith("/"):
            return False  # a POSIX-style path on Windows: not resolved here
        if not os.path.isabs(raw):
            raw = os.path.join(str(data.get("cwd") or os.getcwd()), raw)
        top = os.path.normcase(os.path.realpath(str(REPO)))
        rel = os.path.relpath(os.path.normcase(os.path.realpath(raw)), top).replace(os.sep, "/")
    except Exception:  # not JSON, no path, another drive: check everything
        return False
    if rel == ".." or rel.startswith("../"):
        return True  # outside this repo
    root = os.path.normcase(REQ_ROOT.strip("/")).replace(os.sep, "/")
    if root in ("", "."):
        return "/" in rel and rel.split("/", 1)[0] not in DATA_DIRS
    return not (rel == root or rel.startswith(root + "/"))


def _staged_tree() -> Tuple[Path, dict]:
    """check --staged: write the requirement data of the index to a temporary folder and point this run at it,
    so the pre-commit hook checks what the commit will hold and not what the working tree holds.
    Returns the folder and the state to restore."""
    global REPO
    top = REPO
    saved = {"REPO": top, "env": {k: os.environ.get(k) for k in ("GIT_DIR", "GIT_WORK_TREE", "GIT_INDEX_FILE")}}
    git_dir = git(top, "rev-parse", "--absolute-git-dir").decode("utf-8", "replace").strip()
    root = REQ_ROOT.strip("/")
    specs = [":(glob)*"] + list(DATA_DIRS) if root in ("", ".") else [root]
    names = git(top, "ls-files", "-z", "--", *specs)
    tmp = Path(tempfile.mkdtemp(prefix="req-staged-"))
    try:
        if names:
            git(top, "checkout-index", "-z", "--stdin", "--prefix=%s/" % tmp.as_posix(), input=names)
    except BaseException:
        shutil.rmtree(str(tmp), ignore_errors=True)
        raise
    index = os.environ.get("GIT_INDEX_FILE")  # git commit -a and git commit <path> use an index of their own
    if index and not os.path.isabs(index):
        os.environ["GIT_INDEX_FILE"] = os.path.abspath(os.path.join(str(top), index))
    os.environ["GIT_DIR"] = git_dir
    os.environ["GIT_WORK_TREE"] = str(tmp)
    REPO = tmp
    return tmp, saved


def _restore(tmp: Path, saved: dict) -> None:
    global REPO
    REPO = saved["REPO"]
    for k, v in saved["env"].items():
        if v is None:
            os.environ.pop(k, None)
        else:
            os.environ[k] = v
    shutil.rmtree(str(tmp), ignore_errors=True)


def cmd_check(args) -> int:
    if args.staged and args.base:
        raise Stop("--staged checks the commit being made; --base checks a branch. Give one of them")
    if args.json and args.hook:
        raise Stop("--json is for a program that reads the result; --hook is for the Claude Code hook. Give one "
                   "of them")
    if args.hook and args.tool_input and _edit_is_outside():
        return OK
    staged = _staged_tree() if args.staged else None
    try:
        _, _, issues = collect(args.base)
    finally:
        if staged:
            _restore(*staged)
    errors = [i for i in issues if i.level == "error"]
    if args.json:
        _json({"ok": not errors, "errors": len(errors), "warnings": len(issues) - len(errors),
               "accepted": ACCEPTED_DROPPED,
               "issues": [{"level": i.level, "where": i.where, "message": i.message} for i in issues]})
        return NO if errors else OK
    lines = ["%s: %s: %s" % (i.level, i.where, i.message) for i in issues]
    if args.hook:
        if errors:
            print("\n".join(lines), file=sys.stderr)
            return BLOCK
        return OK
    lines.append("Requirements check: %d error(s), %d warning(s)%s" % (
        len(errors), len(issues) - len(errors),
        ", %d accepted warning(s) not shown (accepted.md)" % ACCEPTED_DROPPED if ACCEPTED_DROPPED else ""))
    print("\n".join(lines))
    return NO if errors else OK


def cmd_compare_hash(args) -> int:
    need_clean("reqs")
    b, h = hashes(REPO, REQ_ROOT, args.base)
    print("base_hash: %s\nhead_hash: %s" % (b, h))
    return OK


def cmd_review_hash(args) -> int:
    """One '<ID> <hash>' line per requirement to review; the hash goes into the review report."""
    reqs, _ = load_requirements(REPO, REQ_ROOT)
    if args.ids:
        by_id = {r.id: r for r in reqs}
        unknown = [i for i in args.ids if i not in by_id]
        if unknown:
            raise Stop("unknown requirement id(s): %s" % ", ".join(unknown))
        rows = [(by_id[i], review_hash(by_id[i], by_id)) for i in args.ids]
    elif args.base:
        rows = to_review(REPO, REQ_ROOT, args.base, reqs)
    else:
        raise Stop("give --base <ref> or requirement IDs")
    print("\n".join("%s %s" % (r.id, h) for r, h in sorted(rows, key=lambda x: x[0].id)) or "nothing to review")
    return OK


def _remote(args) -> list:
    """Requirements on other unmerged remote branches, when --remote is given."""
    if not getattr(args, "remote", False):
        return []
    if not args.base:
        raise Stop("--remote needs --base <ref>")
    days = args.max_age
    if days is None:
        raw = load_config(REPO, REQ_ROOT).get("remote_max_age", "")
        if raw and not raw.isdigit():
            raise Stop("%s: remote_max_age must be a number of days" % _join(REQ_ROOT, "req.config"))
        days = int(raw) if raw else None
    return remote_work(REPO, REQ_ROOT, args.base, days or None)


def cmd_summary(args) -> int:
    reqs, _ = load_requirements(REPO, REQ_ROOT)
    print("\n".join(summary_lines(reqs, _remote(args))))
    return OK


def cmd_candidates(args) -> int:
    reqs, _ = load_requirements(REPO, REQ_ROOT)
    lang = load_config(REPO, REQ_ROOT).get("lang", "en")
    terms = sorted(load_terms(REPO, REQ_ROOT))
    if args.limit < 1:
        raise Stop("--limit must be 1 or more")
    print("\n".join(candidate_lines(REPO, REQ_ROOT, args.base, reqs, terms, lang, _remote(args), args.limit)))
    return OK


def cmd_keep_decisions(args) -> int:
    """After req-compare wrote the report of this branch again: keep the decisions that still fit."""
    reqs, _ = load_requirements(REPO, REQ_ROOT)
    lines, text = keep_decisions(REPO, REQ_ROOT, reqs)
    if text is not None:
        rel = report_path(REPO, REQ_ROOT, current_branch(REPO))
        with open(str(REPO / rel), "w", encoding="utf-8", newline="\n") as fh:
            fh.write(text)
        lines.append("wrote %s" % rel)
    print("\n".join(lines))
    return OK


def _folder(raw: Optional[str]) -> Optional[Path]:
    if not raw:
        return None
    path = Path(raw).resolve()
    if not path.is_dir():
        raise Stop("%s is not a folder" % raw)
    return path


def cmd_impact(args) -> int:
    reqs, _ = load_requirements(REPO, REQ_ROOT)
    if args.id not in [r.id for r in reqs]:
        raise Stop("unknown requirement id: %s" % args.id)
    print("\n".join(impact_lines(REPO, REQ_ROOT, args.id, reqs, _folder(args.code))))
    return OK


def cmd_pr_text(args) -> int:
    reqs, _ = load_requirements(REPO, REQ_ROOT)
    print("\n".join(pr_lines(REPO, REQ_ROOT, args.base, reqs, _mode_team()[0])))
    return OK


def cmd_questions(args) -> int:
    """The open questions as text to send to the person they wait for, such as a stakeholder outside the repo."""
    team = load_team(REPO, REQ_ROOT)
    if args.owner and args.owner not in [m.handle for m in team]:
        raise Stop("--owner %s: not a handle in %s" % (args.owner, _join(REQ_ROOT, "team.md")))
    refines, issues = load_refines(REPO, REQ_ROOT)
    if issues:
        raise Stop("\n".join("%s: %s" % (i.where, i.message) for i in issues))
    print("\n".join(question_lines(refines, team, args.owner or "")))
    return OK


def cmd_approve(args) -> int:
    """Mode solo: write the author's approval record of this branch. It is written only for a branch that passes
    the rest of the PR check, and it lists what the branch approves with the hash of each text."""
    if config_mode(load_config(REPO, REQ_ROOT)) != "solo":
        raise Stop("approve is for mode: solo (%s). In mode team a teammate approves the pull request"
                   % _join(REQ_ROOT, "req.config"))
    team = load_team(REPO, REQ_ROOT)
    if args.by not in [m.handle for m in team]:
        raise Stop("--by %s: not a handle in %s" % (args.by, _join(REQ_ROOT, "team.md")))
    if args.by not in [m.handle for m in team if m.role != "stakeholder"]:
        raise Stop("--by %s: a stakeholder of %s answers questions and does not approve"
                   % (args.by, _join(REQ_ROOT, "team.md")))
    reqs, _, issues = collect(args.base, approval=False)
    errors = [i for i in issues if i.level == "error"]
    if errors:
        print("\n".join("error: %s: %s" % (i.where, i.message) for i in errors))
        print("Not approved: the check has %d error(s). An approval is recorded for a branch that passes"
              % len(errors))
        return NO
    rows = to_approve(REPO, REQ_ROOT, args.base, reqs)
    if not rows:
        print("nothing to approve: this branch approves no requirement")
        return OK
    rel = approval_path(REPO, REQ_ROOT)
    out = REPO / rel
    out.parent.mkdir(parents=True, exist_ok=True)
    with open(str(out), "w", encoding="utf-8", newline="\n") as fh:
        fh.write(approval_text(current_branch(REPO), args.base, args.by, args.today or date.today(), rows))
    print("wrote %s: %s\nCommit it; the PR check reads the committed file"
          % (rel, ", ".join(r.id for r, _ in rows)))
    return OK


def _me(team: list, given: Optional[str]) -> str:
    """The handle of the person who asks: --as, else the member whose team.md e-mail is this clone's Git e-mail."""
    if given:
        if given not in [m.handle for m in team]:
            raise Stop("--as %s: not a handle in %s" % (given, _join(REQ_ROOT, "team.md")))
        return given
    try:
        email = git(REPO, "config", "user.email").decode("utf-8", "replace").strip().lower()
    except GitError:
        return ""
    return next((m.handle for m in team if email and email in m.emails()), "")


def cmd_status(args) -> int:
    reqs, _ = load_requirements(REPO, REQ_ROOT)
    mode, team = _mode_team()
    lines = status_lines(REPO, REQ_ROOT, args.base, reqs, args.today or date.today(), mode, team,
                         _me(team, getattr(args, "who", None)))
    if not args.json:
        print("\n".join(lines))
        return OK
    try:
        refines, _ = load_refines(REPO, REQ_ROOT)
    except ParseError:
        refines = []
    counts: dict = {}
    for r in reqs:
        counts[r.status] = counts.get(r.status, 0) + 1
    _json({"kit": __version__, "mode": mode, "next": lines[-1][len("Next: "):],
           "requirements": counts,
           "trees": {"open": sum(1 for rf in refines if rf.status == "open"), "total": len(refines)},
           "open_nodes": open_nodes(refines), "answers": answer_stats(refines),
           "lines": lines})  # 'lines' is the text of the command without --json: nothing is left out
    return OK


def cmd_path(args) -> int:
    reqs, _ = load_requirements(REPO, REQ_ROOT)
    print(finding_path(args.ids, reqs, _baseline_ids(REPO, REQ_ROOT), args.kind or ""))
    return OK


def cmd_guard(args) -> int:
    """The commit guard. With --hook it reads the tool call of Claude Code (JSON) from stdin and blocks a shell
    command that skips the Git hooks; with --command it judges the text given."""
    command = args.command
    if command is None:
        try:
            data = json.loads(sys.stdin.buffer.read().decode("utf-8", "replace") or "{}")
            command = (data.get("tool_input") or {}).get("command")
        except ValueError:
            command = None
    reason = skips_hooks(command) if isinstance(command, str) else None
    if not reason:
        return OK
    print("blocked: %s. %s" % (reason, WHY), file=sys.stderr if args.hook else sys.stdout)
    return BLOCK if args.hook else NO


def cmd_tally(args) -> int:
    today = args.today or date.today()
    try:
        if args.start:
            print("facilitator: %s" % start(REPO, REQ_ROOT, args.conflict, today))
            return OK
        r = tally(REPO, REQ_ROOT, args.conflict, args.close, today)
    except (ValueError, ParseError) as e:
        print("error: %s: %s" % (args.conflict, e))
        return NO
    lines = ["error: %s" % e for e in r["errors"]]
    lines.append("%s round %d: %d of %d voted (%s); quorum %s; deadline %s%s; can close: %s" % (
        args.conflict, r["round"], len(r["voted"]), len(r["electorate"]), ", ".join(r["voted"]) or "none",
        "met" if r["quorum_met"] else "not met", r["deadline"], " (passed)" if r["late"] else "",
        "yes" if r["can_close"] else "no"))
    if "status" in r:
        lines.append("result: %s%s%s" % (r["status"], " " + r["winner"] if r.get("winner") else "",
                                         " (reduced quorum)" if r.get("quorum") == "reduced" else ""))
        if r["status"] in NO_WINNER:
            lines.append("next: %s settles the finding with a decision record (after: %s), or the team votes "
                         "again in a new folder with other options" % (
                             decider_of(REPO, REQ_ROOT, args.conflict) or "the facilitator", args.conflict))
    print("\n".join(lines))
    return NO if r["errors"] else OK


def _compiled(release: str, state: Optional[tuple] = None) -> Tuple[Optional[str], List[str]]:
    """(text of the release file, []) or (None, the error lines that stop it)."""
    reqs, refines, issues = state or collect()
    lines: List[str] = []
    for i in [i for i in issues if i.level == "error"] + compile_errors(reqs, release, refines):
        line = "error: %s: %s" % (i.where, i.message)
        if line not in lines:
            lines.append(line)
    if lines:
        return None, lines
    try:
        base = set_hash(read_tree(REPO, "HEAD", _join(REQ_ROOT, "reqs")))
        return compile_release(reqs, load_results(REPO, REQ_ROOT), release, base, refines,
                               load_records(REPO, REQ_ROOT)), []
    except (ValueError, ParseError) as e:
        return None, ["error: %s: %s" % (release, e)]


def _lf(data: bytes) -> bytes:
    return data.replace(b"\r\n", b"\n")


def _no_hash(data: bytes) -> bytes:
    """A release file without its base_hash line: that line changes with every requirement file of the repo,
    also with drafts for a later release."""
    return b"\n".join(l for l in _lf(data).split(b"\n") if not l.startswith(b"base_hash: "))


def _compile_check(release: Optional[str]) -> int:
    """compile --check: every release file is what it must be. A tagged release is the file of its tag, byte for
    byte. A release without a tag is what compile writes now (the base_hash line apart)."""
    folder = REPO / _join(REQ_ROOT, "releases")
    if release:
        names = [release_name(release)]
    else:
        names = sorted((p.stem for p in folder.glob("*.md")), key=release_key) if folder.is_dir() else []
    tags = set(baseline_tags(REPO))
    if any("req/" + x not in tags for x in names):
        need_clean("reqs", "refine", "decisions")
    state = None
    lines: List[str] = []
    bad = 0
    for x in names:
        rel = _join(REQ_ROOT, "releases", x + ".md")
        path = REPO / rel
        tag = "req/" + x
        if not path.is_file():
            bad += 1
            lines.append("error: %s: not found; run compile --release %s" % (rel, x))
        elif tag in tags:
            frozen = read_files(REPO, tag, [rel]).get(rel)
            if frozen is None:
                bad += 1
                lines.append("error: %s: tag %s does not hold this file; a release is tagged after its file is "
                             "merged" % (rel, tag))
            elif _lf(frozen) != _lf(path.read_bytes()):
                bad += 1
                lines.append("error: %s: differs from the file in tag %s. A tagged release does not change; "
                             "restore it with: git checkout %s -- %s" % (rel, tag, tag, rel))
            else:
                lines.append("%s: same as tag %s" % (rel, tag))
        else:
            state = state or collect()
            text, errors = _compiled(x, state)
            if text is None:
                bad += 1
                lines += errors
            elif _no_hash(text.encode("utf-8")) != _no_hash(path.read_bytes()):
                bad += 1
                lines.append("error: %s: not what compile writes now; run compile --release %s and commit the "
                             "file. If this release is tagged already, the tag is missing here: fetch the tags, "
                             "or push it with: git push origin %s" % (rel, x, tag))
            else:
                lines.append("%s: up to date, not tagged" % rel)
    lines.append("Release check: %d file(s), %d error(s)" % (len(names), bad))
    print("\n".join(lines))
    return NO if bad else OK


def cmd_compile(args) -> int:
    if args.check:
        return _compile_check(args.release)
    if args.current:
        # a view of the files as they are: every requirement in force, whatever its release. Nothing is written.
        reqs, _refines, issues = collect()
        errors = ["error: %s: %s" % (i.where, i.message) for i in issues if i.level == "error"]
        if errors:
            print("\n".join(errors))
            return NO
        sys.stdout.flush()
        sys.stdout.buffer.write(compile_current(reqs).encode("utf-8"))  # bytes: no CRLF translation on Windows
        return OK
    if args.release is None:
        raise Stop("give --release <X>, or --current for everything in force")
    release = release_name(args.release)
    need_clean("reqs", "refine", "decisions")  # decisions feed the Decisions section
    text, errors = _compiled(release)
    if text is None:
        print("\n".join(errors))
        return NO
    if args.stdout:
        sys.stdout.flush()
        sys.stdout.buffer.write(text.encode("utf-8"))  # bytes: no CRLF translation on Windows
        return OK
    out = REPO / _join(REQ_ROOT, "releases", release + ".md")
    rel = out.relative_to(REPO).as_posix()
    tag = "req/" + release
    if tag in baseline_tags(REPO) and not args.force:
        if out.is_file() and _lf(out.read_bytes()) == text.encode("utf-8"):
            print("%s is up to date" % rel)
            return OK
        raise Stop("release %s is tagged (%s): %s is the baseline and is not rewritten. A change goes into a new "
                   "release. To see what compile writes now, add --stdout; to rewrite the file anyway, add --force"
                   % (release, tag, rel))
    out.parent.mkdir(parents=True, exist_ok=True)
    with open(str(out), "w", encoding="utf-8", newline="\n") as fh:
        fh.write(text)
    print("wrote %s" % rel)
    return OK


def cmd_trace(args) -> int:
    if bool(args.release) == bool(args.all_done):
        raise Stop("give --release <X>, or --all-done for every requirement that is done")
    every, issues = load_requirements(REPO, REQ_ROOT)
    moved: dict = {}
    if args.all_done:
        # What is done stays done: every requirement with status done, whatever its release. In CI this shows a
        # marked test that was deleted or skipped after its requirement was verified.
        if issues:
            raise Stop("\n".join("%s: %s" % (i.where, i.message) for i in issues))
        reqs = [ReleaseReq(r.id, parse_acs(r.sections.get("Acceptance criteria", ""))[0])
                for r in sorted(every, key=lambda r: r.id) if r.status == "done"]
        if args.id and args.id not in [r.id for r in reqs]:
            raise Stop("%s is not a requirement with status done" % args.id)
    else:
        release = release_name(args.release)
        rel = REPO / _join(REQ_ROOT, "releases", release + ".md")
        if not rel.is_file():
            raise Stop("%s not found; run compile first" % rel.relative_to(REPO).as_posix())
        try:
            reqs = parse_release(read_text(rel))
        except ParseError as e:
            raise Stop("%s: %s" % (rel.relative_to(REPO).as_posix(), e))
        if args.id and args.id not in [r.id for r in reqs]:
            raise Stop("%s is not in release %s" % (args.id, release))
        # a requirement that was carried over stays in the file of a tagged release, and is work of its new release
        moved = {r.id: r.release for r in every if release in r.carried_from and r.release != release}
    code_dir = _folder(args.code) or REPO
    same = code_dir == REPO
    files = [f for f in code_files(code_dir) if not excluded(f, REQ_ROOT, same)]
    # with an unreadable requirement file the list of IDs has a hole; then no marker is called an orphan for its ID
    known = None if issues else {r.id for r in every} | {r.id for r in reqs}
    results, note = None, ""
    if args.results:
        try:
            cases, n = read_results(args.results)
        except ParseError as e:
            raise Stop(str(e))
        # a result file names its tests, and a test name may hold a marker: it is no test file
        given = [Path(p).resolve() for p in args.results]
        files = [f for f in files
                 if not any((code_dir / f).resolve() == g or g in (code_dir / f).resolve().parents for g in given)]
    markers = find_markers(code_dir, files)
    if args.results:
        results = judge(code_dir, markers, cases)
        note = "Results: %d test(s) read from %d file(s); a criterion is covered when its marked test passed" % (
            len(cases), n)
    data = trace_data(reqs, markers, args.id, known, moved, results)
    lines, ok = _trace_text(data)
    if args.all_done and not reqs:
        lines = ["Trace: no requirement has status done"]
    if args.json:
        data.update(release=args.release or "", results=bool(args.results), lines=lines + ([note] if note else []))
        _json(data)
    else:
        print("\n".join(lines + ([note] if note else [])))
    return OK if ok else NO


def cmd_carry(args) -> int:
    """Carry requirements that were not delivered over to a later release: the ID and the text stay, 'release:'
    names the new release and 'carried_from:' records the one it leaves."""
    release = release_name(args.to)
    tags = set(baseline_tags(REPO))
    if "req/" + release in tags:
        raise Stop("release %s has its tag req/%s and takes no more requirements; name a release without a tag"
                   % (release, release))
    reqs, issues = load_requirements(REPO, REQ_ROOT)
    by_id = {r.id: r for r in reqs}
    unknown = [i for i in args.ids if i not in by_id]
    if unknown:
        raise Stop("unknown requirement id(s): %s%s" % (", ".join(unknown), "".join(
            "\n%s: %s" % (i.where, i.message) for i in issues if i.level == "error")))
    rows = [by_id[i] for i in dict.fromkeys(args.ids)]
    for r in rows:
        if r.status not in OPEN:
            raise Stop("%s is %s: only a requirement that is approved or in-progress is carried over"
                       % (r.id, r.status))
        if not r.release or release_key(release) <= release_key(r.release):
            raise Stop("%s is in release %s: a requirement is carried over to a later release only"
                       % (r.id, r.release or "none"))
    for r in rows:
        path = REPO / r.path
        text = carry_text(read_text(path), release)  # read before the file is opened for writing
        with open(str(path), "w", encoding="utf-8", newline="\n") as fh:
            fh.write(text)
        print("%s: release %s -> %s" % (r.id, r.release, release))
    moved = {r.id for r in rows}
    for d in sorted(reqs, key=lambda d: d.id):
        needs = sorted(moved & set(d.depends_on))
        if needs and d.id not in moved and d.status in ("approved", "in-progress", "done") and d.release and \
                release_key(d.release) < release_key(release):
            print("note: %s (release %s) depends on %s; carry it over too, or it is delivered without what it "
                  "depends on" % (d.id, d.release, ", ".join(needs)))
    for x in sorted({r.release for r in rows}, key=release_key):
        if "req/" + x not in tags and (REPO / _join(REQ_ROOT, "releases", x + ".md")).is_file():
            print("note: release %s has no tag; compile it again (compile --release %s)" % (x, x))
    print("Commit the change. The requirements keep their status; release %s is compiled with them" % release)
    return OK


def _vkey(version: str) -> List[int]:
    return [int(x) for x in re.findall(r"\d+", version)]


def cmd_export(args) -> int:
    """The requirement set as JSON, for a report, a sheet or another tool. It reads the files as they are."""
    reqs, issues = load_requirements(REPO, REQ_ROOT)
    if issues:
        raise Stop("\n".join("%s: %s" % (i.where, i.message) for i in issues))
    _json(export_data(reqs, __version__, release_name(args.release) if args.release else "", args.status or ""))
    return OK


def cmd_metrics(args) -> int:
    """The measures of this repo: how long open nodes wait, how long a requirement takes from its first commit
    to done, and where the answers came from."""
    reqs, issues = load_requirements(REPO, REQ_ROOT)
    refines, more = load_refines(REPO, REQ_ROOT)
    if issues or more:
        raise Stop("\n".join("%s: %s" % (i.where, i.message) for i in issues + more))
    data = metrics_data(REPO, REQ_ROOT, reqs, refines, args.today or date.today())
    if args.json:
        _json(data)
    else:
        print("\n".join(metrics_lines(data)))
    return OK


def cmd_history(args) -> int:
    """What a requirement replaced and what replaced it, with the change of the text at each step."""
    reqs, _ = load_requirements(REPO, REQ_ROOT)
    if args.id not in [r.id for r in reqs]:
        raise Stop("unknown requirement id: %s" % args.id)
    print("\n".join(history_lines(args.id, reqs)))
    return OK


def cmd_version(args) -> int:
    """Prints the version of these tools. With --need: stops unless they are at least that version, so a newer
    skill does not run on older tools without saying so."""
    if args.need and _vkey(__version__) < _vkey(args.need):
        raise Stop("the tools in tools/ are version %s; this step needs %s or later. Update tools/ from the kit "
                   "(README, 'Update an installed repo')" % (__version__, args.need))
    print(__version__)
    return OK


class _Parser(argparse.ArgumentParser):
    hook = False  # set by main(): in hook mode a wrong argument must block too

    def error(self, message: str):
        self.print_usage(sys.stderr)
        sys.stderr.write("%s: error: %s\n" % (self.prog, message))
        raise SystemExit(BLOCK if _Parser.hook else FAILED)


def _parser() -> argparse.ArgumentParser:
    ap = _Parser(prog="req")
    ap.add_argument("--version", action="version", version=__version__)
    sub = ap.add_subparsers(dest="cmd", required=True)
    c = sub.add_parser("check", help="check requirements")
    c.add_argument("--hook", action="store_true", help="for the Claude Code hook: errors on stderr, exit 2")
    c.add_argument("--tool-input", action="store_true",
                   help="with --hook: read the tool call (JSON) from stdin; an edit outside the requirement "
                        "data needs no check")
    c.add_argument("--staged", action="store_true", help="check the index, not the working tree (pre-commit)")
    c.add_argument("--base", help="git ref to compare against (PR checks)")
    c.add_argument("--json", action="store_true", help="print the result as JSON")
    c.set_defaults(fn=cmd_check)
    ch = sub.add_parser("compare-hash", help="print set hashes for the comparison report")
    ch.add_argument("--base", required=True)
    ch.set_defaults(fn=cmd_compare_hash)
    rh = sub.add_parser("review-hash", help="print the hashes for the quality-review report")
    rh.add_argument("--base", help="git ref: list the requirements this branch must have reviewed")
    rh.add_argument("ids", nargs="*", help="requirement IDs (instead of --base)")
    rh.set_defaults(fn=cmd_review_hash)
    su = sub.add_parser("summary", help="one line per requirement: id, status, area, screen, title, statement")
    ca = sub.add_parser("candidates", help="requirements to compare with the ones this branch changed")
    su.add_argument("--base", help="git ref the remote branches are measured against (with --remote)")
    ca.add_argument("--base", required=True)
    ca.add_argument("--limit", type=int, default=LIMIT, metavar="N",
                    help="candidates listed under one requirement (default %d)" % LIMIT)
    kd = sub.add_parser("keep-decisions", help="give a rewritten comparison report the earlier decisions that "
                                               "still fit")
    kd.set_defaults(fn=cmd_keep_decisions)
    for x in (su, ca):
        x.add_argument("--remote", action="store_true", help="also requirements on other unmerged remote branches")
        x.add_argument("--max-age", type=int, metavar="DAYS",
                       help="with --remote: leave out branches whose last commit is older "
                            "(default: remote_max_age in req.config, else no limit)")
    su.set_defaults(fn=cmd_summary)
    ca.set_defaults(fn=cmd_candidates)
    im = sub.add_parser("impact", help="what a change of one requirement touches")
    im.add_argument("id")
    im.add_argument("--code", help="code directory to search for the requirement's test markers")
    im.set_defaults(fn=cmd_impact)
    pt = sub.add_parser("pr-text", help="a pull-request description from this branch's requirement files")
    pt.add_argument("--base", required=True)
    pt.set_defaults(fn=cmd_pr_text)
    qs = sub.add_parser("questions", help="the open questions as text to send to the person they wait for")
    qs.add_argument("--owner", metavar="HANDLE", help="only the questions that wait for this person")
    qs.set_defaults(fn=cmd_questions)
    ap2 = sub.add_parser("approve", help="mode solo: record the author's approval of this branch")
    ap2.add_argument("--base", required=True)
    ap2.add_argument("--by", required=True, metavar="HANDLE", help="the author's handle in team.md")
    ap2.add_argument("--today", type=date.fromisoformat, help="YYYY-MM-DD (default: today)")
    ap2.set_defaults(fn=cmd_approve)
    st = sub.add_parser("status", help="where the work stands and the next step")
    st.add_argument("--base", help="git ref: also show this branch's review and comparison state")
    st.add_argument("--today", type=date.fromisoformat, help="YYYY-MM-DD (default: today)")
    st.add_argument("--as", dest="who", metavar="HANDLE",
                    help="whose next step to name (default: the team.md member with this clone's Git e-mail)")
    st.add_argument("--json", action="store_true", help="print the facts as JSON; 'lines' holds the text")
    st.set_defaults(fn=cmd_status)
    p = sub.add_parser("path", help="print light or full path for requirement IDs")
    p.add_argument("ids", nargs="+")
    p.add_argument("--kind", choices=KINDS, help="the kind of the finding; without it, the answer for a conflict")
    p.set_defaults(fn=cmd_path)
    g = sub.add_parser("guard", help="say whether a shell command skips the Git hooks")
    g.add_argument("--hook", action="store_true", help="for the Claude Code hook: read the tool call from stdin")
    g.add_argument("--command", help="the command line to judge (instead of stdin)")
    g.set_defaults(fn=cmd_guard)
    t = sub.add_parser("tally", help="start, inspect or close a conflict vote")
    t.add_argument("conflict", help="CONFLICT-<slug>")
    mode = t.add_mutually_exclusive_group(required=True)
    mode.add_argument("--start", action="store_true", help="assign the facilitator")
    mode.add_argument("--status", action="store_true", help="show votes and whether the round can close")
    mode.add_argument("--close", action="store_true", help="close the round and write the result")
    t.add_argument("--today", type=date.fromisoformat, help="YYYY-MM-DD (default: today)")
    t.set_defaults(fn=cmd_tally)
    co = sub.add_parser("compile", help="compile a release into one Markdown file")
    co.add_argument("--release", help="release name; needed unless --check or --current is given")
    co.add_argument("--current", action="store_true",
                    help="print every requirement in force (approved, in-progress, done), whatever its release; "
                         "writes nothing")
    co.add_argument("--stdout", action="store_true", help="print the file, write nothing")
    co.add_argument("--force", action="store_true", help="rewrite the file of a release that has its req/<X> tag")
    co.add_argument("--check", action="store_true",
                    help="write nothing: verify the release files (one with --release, else all) against their "
                         "tags, or against what compile writes now")
    co.set_defaults(fn=cmd_compile)
    cy = sub.add_parser("carry", help="carry requirements that were not delivered over to a later release")
    cy.add_argument("--to", required=True, metavar="X", help="the release that takes them; it has no tag yet")
    cy.add_argument("ids", nargs="+", metavar="REQ-id")
    cy.set_defaults(fn=cmd_carry)
    tr = sub.add_parser("trace", help="find test markers for each acceptance criterion of a release")
    tr.add_argument("--release", help="the release to trace; its file must be compiled")
    tr.add_argument("--all-done", action="store_true", dest="all_done",
                    help="in place of --release: every requirement with status done, whatever its release")
    tr.add_argument("--results", nargs="+", metavar="PATH",
                    help="JUnit XML files (or folders of them) that the test run wrote; with them a criterion is "
                         "covered only when its marked test ran and passed")
    tr.add_argument("--code", help="code directory (default: this repo)")
    tr.add_argument("--id", help="only this requirement")
    tr.add_argument("--json", action="store_true", help="print one row per criterion as JSON")
    tr.set_defaults(fn=cmd_trace)
    ex = sub.add_parser("export", help="the requirement set as JSON")
    ex.add_argument("--release", help="only the requirements of this release")
    ex.add_argument("--status", help="only the requirements with this status")
    ex.set_defaults(fn=cmd_export)
    me = sub.add_parser("metrics", help="age of open nodes, time from first commit to done, source of answers")
    me.add_argument("--json", action="store_true", help="print the measures as JSON")
    me.add_argument("--today", type=date.fromisoformat, help="YYYY-MM-DD (default: today)")
    me.set_defaults(fn=cmd_metrics)
    hi = sub.add_parser("history", help="what a requirement replaced and what replaced it, with the text changes")
    hi.add_argument("id")
    hi.set_defaults(fn=cmd_history)
    v = sub.add_parser("version", help="print the version of these tools")
    v.add_argument("--need", metavar="X.Y.Z", help="stop unless the tools are at least this version")
    v.set_defaults(fn=cmd_version)
    return ap


def main(argv: Optional[List[str]] = None) -> int:
    for s in (sys.stdout, sys.stderr):
        if hasattr(s, "reconfigure"):
            s.reconfigure(encoding="utf-8", errors="replace")
    argv = sys.argv[1:] if argv is None else argv
    hook = _Parser.hook = "--hook" in argv
    failed = BLOCK if hook else FAILED  # the hook fails closed: whatever goes wrong blocks, and says why
    try:
        args = _parser().parse_args(argv)
        return args.fn(args)
    except Stop as e:
        print("error: %s" % e, file=sys.stderr)
    except GitError as e:
        print("error: git: %s" % e, file=sys.stderr)
    except ParseError as e:
        print("error: %s" % e, file=sys.stderr)
    except Exception:  # a bug in the tools must not pass as a clean check
        traceback.print_exc()
        print("error: the requirements tools failed; the lines above say where", file=sys.stderr)
    return failed


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
