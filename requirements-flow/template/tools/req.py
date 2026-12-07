#!/usr/bin/env python3
"""requirements-flow CLI. Run through req.sh. Python 3.8+, stdlib only."""
from __future__ import annotations

import argparse
import os
import sys
from pathlib import Path
from typing import List, Optional

REQ_ROOT = os.environ.get("REQ_ROOT", ".")
REPO = Path(__file__).resolve().parent.parent

sys.path.insert(0, str(Path(__file__).resolve().parent))
from reqlib.baseline import check_baseline  # noqa: E402
from reqlib.checks import check_inbox, check_requirements  # noqa: E402
from reqlib.report import _baseline_ids, check_pr, finding_path, hashes  # noqa: E402
from reqlib.model import (load_config, load_glossary, load_requirements,  # noqa: E402
                          load_smells, load_team)


def cmd_check(args) -> int:
    reqs, issues = load_requirements(REPO, REQ_ROOT)
    lang = load_config(REPO, REQ_ROOT).get("lang", "en")
    issues += check_requirements(reqs, load_team(REPO, REQ_ROOT), load_glossary(REPO, REQ_ROOT),
                                 load_smells(REPO, REQ_ROOT, lang), lang)
    issues += check_inbox(REPO, REQ_ROOT)
    issues += check_baseline(REPO, REQ_ROOT, reqs)
    if args.base:
        issues += check_pr(REPO, REQ_ROOT, args.base, reqs)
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
    b, h = hashes(REPO, REQ_ROOT, args.base)
    print("base_hash: %s\nhead_hash: %s" % (b, h))
    return 0


def cmd_path(args) -> int:
    reqs, _ = load_requirements(REPO, REQ_ROOT)
    print(finding_path(args.ids, reqs, _baseline_ids(REPO, REQ_ROOT)))
    return 0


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
    p = sub.add_parser("path", help="print light or full path for requirement IDs")
    p.add_argument("ids", nargs="+")
    p.set_defaults(fn=cmd_path)
    args = ap.parse_args(argv)
    return args.fn(args)


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
