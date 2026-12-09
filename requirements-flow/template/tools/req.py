#!/usr/bin/env python3
"""requirements-flow CLI. Run through req.sh. Python 3.8+, stdlib only."""
from __future__ import annotations

import argparse
import os
import re
import sys
from datetime import date
from pathlib import Path
from typing import List, Optional

REQ_ROOT = os.environ.get("REQ_ROOT", ".")
REPO = Path(__file__).resolve().parent.parent
RELEASE_RE = re.compile(r"^[A-Za-z0-9][A-Za-z0-9._-]*$")  # also keeps the output path inside releases/

sys.path.insert(0, str(Path(__file__).resolve().parent))
from reqlib.baseline import baselined, check_baseline, check_refine_baseline  # noqa: E402
from reqlib.build import compile_errors, compile_release, load_results  # noqa: E402
from reqlib.checks import check_inbox, check_requirements  # noqa: E402
from reqlib.gitutil import GitError, dirty, read_tree  # noqa: E402
from reqlib.refine import check_refines, load_refines  # noqa: E402
from reqlib.report import _baseline_ids, check_pr, finding_path, hashes, set_hash  # noqa: E402
from reqlib.review import check_review, content_hash, to_review  # noqa: E402
from reqlib.model import (Issue, ParseError, _join, load_absolutes, load_config, load_glossary,  # noqa: E402
                          load_requirements, load_smells, load_team, load_terms)
from reqlib.overview import (candidate_lines, impact_lines, pr_lines, remote_work, status_lines,  # noqa: E402
                             summary_lines)
from reqlib.trace import code_files, excluded, find_markers, parse_release, trace_lines  # noqa: E402
from reqlib.votes import start, tally  # noqa: E402


def dirty_error(*folders: str) -> Optional[Issue]:
    """compare-hash, check --base and compile need their input folders committed."""
    for name in folders:
        path = _join(REQ_ROOT, name)
        if dirty(REPO, path):
            return Issue("error", path, "%s has uncommitted changes; commit requirement changes first" % path)
    return None


def cmd_check(args) -> int:
    reqs, issues = load_requirements(REPO, REQ_ROOT)
    baseline = baselined(REPO, REQ_ROOT)  # once: one git call per requirement, and the hook runs on every edit
    try:
        lang = load_config(REPO, REQ_ROOT).get("lang", "en")
        team = load_team(REPO, REQ_ROOT)
        issues += check_requirements(reqs, team, load_glossary(REPO, REQ_ROOT),
                                     load_smells(REPO, REQ_ROOT, lang), lang, REQ_ROOT,
                                     load_absolutes(REPO, REQ_ROOT, lang))
        refines, refine_issues = load_refines(REPO, REQ_ROOT)
        issues += refine_issues + check_refines(refines, reqs, team, REPO, REQ_ROOT)
        issues += check_refine_baseline(REPO, REQ_ROOT, refines, baseline)
    except ParseError as e:  # team.md, glossary.md, req.config or a smell list; message starts with the file
        where, _, msg = str(e).partition(": ")
        issues.append(Issue("error", where, msg))
    issues += check_inbox(REPO, REQ_ROOT, strict=bool(args.base))
    issues += check_baseline(REPO, REQ_ROOT, reqs, baseline)
    if args.base:
        issue = dirty_error("reqs", "refine")
        if issue:
            issues.append(issue)
        issues += check_pr(REPO, REQ_ROOT, args.base, reqs)
        issues += check_review(REPO, REQ_ROOT, args.base, reqs)
    errors = [i for i in issues if i.level == "error"]
    lines = ["%s: %s: %s" % (i.level, i.where, i.message) for i in issues]
    if args.hook:
        if errors:
            print("\n".join(lines), file=sys.stderr)
            return 2
        return 0
    lines.append("Requirements check: %d error(s), %d warning(s)" % (len(errors), len(issues) - len(errors)))
    print("\n".join(lines))
    return 1 if errors else 0


def cmd_compare_hash(args) -> int:
    issue = dirty_error("reqs")
    if issue:
        print("error: %s" % issue.message)
        return 1
    b, h = hashes(REPO, REQ_ROOT, args.base)
    print("base_hash: %s\nhead_hash: %s" % (b, h))
    return 0


def cmd_review_hash(args) -> int:
    """One '<ID> <hash>' line per requirement to review; the hash goes into the review report."""
    reqs, _ = load_requirements(REPO, REQ_ROOT)
    if args.ids:
        by_id = {r.id: r for r in reqs}
        unknown = [i for i in args.ids if i not in by_id]
        if unknown:
            print("error: unknown requirement id(s): %s" % ", ".join(unknown))
            return 1
        rows = [(by_id[i], content_hash(by_id[i].fields, by_id[i].sections)) for i in args.ids]
    elif args.base:
        rows = to_review(REPO, REQ_ROOT, args.base, reqs)
    else:
        print("error: give --base <ref> or requirement IDs")
        return 1
    print("\n".join("%s %s" % (r.id, h) for r, h in sorted(rows, key=lambda x: x[0].id)) or "nothing to review")
    return 0


def _remote(args) -> list:
    """Requirements on other unmerged remote branches, when --remote is given."""
    if not getattr(args, "remote", False):
        return []
    if not args.base:
        raise ParseError("--remote needs --base <ref>")
    return remote_work(REPO, REQ_ROOT, args.base)


def cmd_summary(args) -> int:
    reqs, _ = load_requirements(REPO, REQ_ROOT)
    print("\n".join(summary_lines(reqs, _remote(args))))
    return 0


def cmd_candidates(args) -> int:
    reqs, _ = load_requirements(REPO, REQ_ROOT)
    lang = load_config(REPO, REQ_ROOT).get("lang", "en")
    terms = sorted(load_terms(REPO, REQ_ROOT))
    print("\n".join(candidate_lines(REPO, REQ_ROOT, args.base, reqs, terms, lang, _remote(args))))
    return 0


def cmd_impact(args) -> int:
    reqs, _ = load_requirements(REPO, REQ_ROOT)
    if args.id not in [r.id for r in reqs]:
        print("error: unknown requirement id: %s" % args.id)
        return 1
    code_dir = Path(args.code).resolve() if args.code else None
    if code_dir is not None and not code_dir.is_dir():
        print("error: %s is not a folder" % args.code)
        return 1
    print("\n".join(impact_lines(REPO, REQ_ROOT, args.id, reqs, code_dir)))
    return 0


def cmd_pr_text(args) -> int:
    reqs, _ = load_requirements(REPO, REQ_ROOT)
    print("\n".join(pr_lines(REPO, REQ_ROOT, args.base, reqs)))
    return 0


def cmd_status(args) -> int:
    reqs, _ = load_requirements(REPO, REQ_ROOT)
    print("\n".join(status_lines(REPO, REQ_ROOT, args.base, reqs, args.today or date.today())))
    return 0


def cmd_path(args) -> int:
    reqs, _ = load_requirements(REPO, REQ_ROOT)
    print(finding_path(args.ids, reqs, _baseline_ids(REPO, REQ_ROOT)))
    return 0


def cmd_tally(args) -> int:
    today = args.today or date.today()
    try:
        if args.start:
            print("facilitator: %s" % start(REPO, REQ_ROOT, args.conflict, today))
            return 0
        r = tally(REPO, REQ_ROOT, args.conflict, args.close, today)
    except (ValueError, ParseError) as e:
        print("error: %s: %s" % (args.conflict, e))
        return 1
    lines = ["error: %s" % e for e in r["errors"]]
    lines.append("%s round %d: %d of %d voted (%s); quorum %s; can close: %s" % (
        args.conflict, r["round"], len(r["voted"]), len(r["electorate"]), ", ".join(r["voted"]) or "none",
        "met" if r["quorum_met"] else "not met", "yes" if r["can_close"] else "no"))
    if "status" in r:
        lines.append("result: %s%s" % (r["status"], " " + r["winner"] if r.get("winner") else ""))
    print("\n".join(lines))
    return 1 if r["errors"] else 0


def cmd_compile(args) -> int:
    if not RELEASE_RE.match(args.release):
        print("error: %s: release name may hold only letters, digits, '.', '_' and '-' "
              "and must start with a letter or digit" % args.release)
        return 1
    issue = dirty_error("reqs", "refine", "decisions")  # decisions feed the Decisions section
    if issue:
        print("error: %s" % issue.message)
        return 1
    reqs, issues = load_requirements(REPO, REQ_ROOT)
    try:
        refines, refine_issues = load_refines(REPO, REQ_ROOT)
    except ParseError as e:
        print("error: %s" % e)
        return 1
    issues = ([i for i in issues if i.level == "error"] + [i for i in refine_issues if i.level == "error"]
              + compile_errors(reqs, args.release, refines))
    if issues:
        print("\n".join("error: %s: %s" % (i.where, i.message) for i in issues))
        return 1
    try:
        base = set_hash(read_tree(REPO, "HEAD", _join(REQ_ROOT, "reqs")))
        text = compile_release(reqs, load_results(REPO, REQ_ROOT), args.release, base, refines)
    except (ValueError, ParseError) as e:
        print("error: %s: %s" % (args.release, e))
        return 1
    if args.stdout:
        sys.stdout.flush()
        sys.stdout.buffer.write(text.encode("utf-8"))  # bytes: no CRLF translation on Windows
        return 0
    out = REPO / _join(REQ_ROOT, "releases", args.release + ".md")
    out.parent.mkdir(parents=True, exist_ok=True)
    with open(str(out), "w", encoding="utf-8", newline="\n") as fh:
        fh.write(text)
    print("wrote %s" % out.relative_to(REPO).as_posix())
    return 0


def cmd_trace(args) -> int:
    if not RELEASE_RE.match(args.release):
        print("error: %s: release name may hold only letters, digits, '.', '_' and '-' "
              "and must start with a letter or digit" % args.release)
        return 1
    rel = REPO / _join(REQ_ROOT, "releases", args.release + ".md")
    if not rel.is_file():
        print("error: %s not found; run compile first" % rel.relative_to(REPO).as_posix())
        return 1
    reqs = parse_release(rel.read_text(encoding="utf-8"))
    if args.id and args.id not in [r.id for r in reqs]:
        print("error: %s is not in release %s" % (args.id, args.release))
        return 1
    code_dir = Path(args.code).resolve() if args.code else REPO
    if not code_dir.is_dir():
        print("error: %s is not a folder" % args.code)
        return 1
    same = code_dir == REPO
    files = [f for f in code_files(code_dir) if not excluded(f, REQ_ROOT, same)]
    lines, ok = trace_lines(reqs, find_markers(code_dir, files), args.id)
    print("\n".join(lines))
    return 0 if ok else 1


def main(argv: Optional[List[str]] = None) -> int:
    for s in (sys.stdout, sys.stderr):
        s.reconfigure(encoding="utf-8", errors="replace")
    ap = argparse.ArgumentParser(prog="req")
    sub = ap.add_subparsers(dest="cmd", required=True)
    c = sub.add_parser("check", help="check requirements")
    c.add_argument("--hook", action="store_true", help="errors on stderr, exit 2")
    c.add_argument("--base", help="git ref to compare against (PR checks)")
    c.set_defaults(fn=cmd_check)
    ch = sub.add_parser("compare-hash", help="print set hashes for the comparison report")
    ch.add_argument("--base", required=True)
    ch.set_defaults(fn=cmd_compare_hash)
    rh = sub.add_parser("review-hash", help="print the hashes for the quality-review report")
    rh.add_argument("--base", help="git ref: list the requirements this branch must have reviewed")
    rh.add_argument("ids", nargs="*", help="requirement IDs (instead of --base)")
    rh.set_defaults(fn=cmd_review_hash)
    su = sub.add_parser("summary", help="one line per requirement: id, status, area, screen, title, statement")
    su.add_argument("--remote", action="store_true", help="also requirements on other unmerged remote branches")
    su.add_argument("--base", help="git ref the remote branches are measured against (with --remote)")
    su.set_defaults(fn=cmd_summary)
    ca = sub.add_parser("candidates", help="requirements to compare with the ones this branch changed")
    ca.add_argument("--base", required=True)
    ca.add_argument("--remote", action="store_true", help="also requirements on other unmerged remote branches")
    ca.set_defaults(fn=cmd_candidates)
    im = sub.add_parser("impact", help="what a change of one requirement touches")
    im.add_argument("id")
    im.add_argument("--code", help="code directory to search for the requirement's test markers")
    im.set_defaults(fn=cmd_impact)
    pt = sub.add_parser("pr-text", help="a pull-request description from this branch's requirement files")
    pt.add_argument("--base", required=True)
    pt.set_defaults(fn=cmd_pr_text)
    st = sub.add_parser("status", help="where the work stands and the next step")
    st.add_argument("--base", help="git ref: also show this branch's review and comparison state")
    st.add_argument("--today", type=date.fromisoformat, help="YYYY-MM-DD (default: today)")
    st.set_defaults(fn=cmd_status)
    p = sub.add_parser("path", help="print light or full path for requirement IDs")
    p.add_argument("ids", nargs="+")
    p.set_defaults(fn=cmd_path)
    t = sub.add_parser("tally", help="start, inspect or close a conflict vote")
    t.add_argument("conflict", help="CONFLICT-<slug>")
    mode = t.add_mutually_exclusive_group(required=True)
    mode.add_argument("--start", action="store_true", help="assign the facilitator")
    mode.add_argument("--status", action="store_true", help="show votes and whether the round can close")
    mode.add_argument("--close", action="store_true", help="close the round and write the result")
    t.add_argument("--today", type=date.fromisoformat, help="YYYY-MM-DD (default: today)")
    t.set_defaults(fn=cmd_tally)
    co = sub.add_parser("compile", help="compile a release into one Markdown file")
    co.add_argument("--release", required=True)
    co.add_argument("--stdout", action="store_true")
    co.set_defaults(fn=cmd_compile)
    tr = sub.add_parser("trace", help="find test markers for each acceptance criterion of a release")
    tr.add_argument("--release", required=True)
    tr.add_argument("--code", help="code directory (default: this repo)")
    tr.add_argument("--id", help="only this requirement")
    tr.set_defaults(fn=cmd_trace)
    args = ap.parse_args(argv)
    try:
        return args.fn(args)
    except GitError as e:
        print("error: git: %s" % e)
        return 1
    except ParseError as e:
        print("error: %s" % e)
        return 1


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
