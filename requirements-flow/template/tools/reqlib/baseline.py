from __future__ import annotations

from pathlib import Path
from typing import Dict, List, Optional, Tuple

from .gitutil import baseline_tags, latest_baseline_tag, read_tree
from .model import (Issue, ParseError, Requirement, _cut_comment, _join, parse_frontmatter, parse_sections,
                    release_key)
from .refine import Refine, parse_ref, parse_refine

_IGNORED = ("status", "review_by")
_CARRY = ("release", "carried_from")
OPEN = ("approved", "in-progress")  # released and not delivered: such a requirement may move to a later release


def _canon(fm: dict, sections: dict, ignored: Tuple[str, ...] = _IGNORED):
    # an empty carried_from line is the same as no line: the template has the line, older files do not
    return {k: v for k, v in fm.items() if k not in ignored and not (k == "carried_from" and not v)}, sections


def carry_error(was: Requirement, now: Requirement, tagged: set) -> Optional[str]:
    """None when the change of a baselined requirement is a carry-over: it is not delivered, its release is now a
    later one without a tag, and carried_from records the release it left. Else the reason."""
    if now.status not in OPEN:
        return ("release changed from %s to %s, but the requirement is %s: only a requirement that is approved "
                "or in-progress is carried over. A change of a delivered requirement is a new requirement with "
                "supersedes" % (was.release, now.release or "none", now.status))
    if not now.release or release_key(now.release) <= release_key(was.release):
        return ("release changed from %s to %s: a requirement is carried over to a later release only"
                % (was.release, now.release or "none"))
    if now.release in tagged:
        return ("release %s has its tag req/%s and takes no more requirements; carry the requirement over to a "
                "release without a tag" % (now.release, now.release))
    want = was.carried_from + [was.release]
    if now.carried_from != want:
        return ("release changed from %s to %s on a baselined requirement. A carry-over records the release it "
                "leaves: carried_from: [%s] (req.sh carry --to %s %s writes both lines)"
                % (was.release, now.release, ", ".join(want), now.release, now.id))
    return None


def _field_line(line: str, value: str) -> str:
    """A frontmatter line with a new value; the comment at its end stays."""
    key, _, raw = line.partition(":")
    old = _cut_comment(raw)
    rest = raw.strip()[len(old):].strip()  # the comment, when there is one
    return "%s: %s%s" % (key.rstrip(), value, "  " + rest if rest else "")


def carry_text(text: str, release: str) -> str:
    """The text of a requirement file after its carry-over to <release>: 'release:' names the new release and
    'carried_from:' gains the release it leaves. Nothing else changes."""
    fm, _ = parse_frontmatter(text)
    r = Requirement("", fm)
    left = "[%s]" % ", ".join(r.carried_from + [r.release])
    lines = text.split("\n")
    end = next(i for i in range(1, len(lines)) if lines[i].strip() == "---")
    at = {l.partition(":")[0].strip(): i for i, l in enumerate(lines[:end]) if i and ":" in l}
    lines[at["release"]] = _field_line(lines[at["release"]], release)
    if "carried_from" in at:
        lines[at["carried_from"]] = _field_line(lines[at["carried_from"]], left)
    else:
        lines.insert(at["release"] + 1, "carried_from: " + left)
    return "\n".join(lines)


def tree_requirements(repo: Path, ref: str, req_root: str,
                      tree: Optional[Dict[str, bytes]] = None) -> Dict[str, Tuple[dict, str]]:
    """Parsed requirement files at a git ref: path -> (frontmatter, body). Unparsable files are skipped.
    tree: the result of read_tree() for <req_root>/reqs at that ref, when the caller already has it."""
    out: Dict[str, Tuple[dict, str]] = {}
    if tree is None:
        tree = read_tree(repo, ref, _join(req_root, "reqs"))
    for path, blob in sorted(tree.items()):
        if not path.endswith(".md"):
            continue
        try:
            out[path] = parse_frontmatter(blob.decode("utf-8-sig").replace("\r\n", "\n"))
        except (ParseError, UnicodeDecodeError):
            continue  # unparsable file: nothing to compare against
    return out


def baselined(repo: Path, req_root: str) -> Tuple[Optional[str], Dict[str, Tuple[dict, str]]]:
    """Requirements frozen by the latest req/X tag: in the tagged blob, not draft and released in X or earlier.
    'Earlier' is the natural order of release names (v9 before v10); a release that has its own tag counts as
    released whatever its name."""
    tags = baseline_tags(repo)
    tag = latest_baseline_tag(repo, tags)
    if tag is None:
        return None, {}
    x = release_key(tag[len("req/"):])
    tagged = {t[len("req/"):] for t in tags}
    frozen = {}
    for path, (fm, body) in tree_requirements(repo, tag, req_root).items():
        r = Requirement(path, fm)
        if r.status != "draft" and r.release and (r.release in tagged or release_key(r.release) <= x):
            frozen[path] = (fm, body)
    return tag, frozen


def check_baseline(repo: Path, req_root: str, reqs: List[Requirement],
                   baseline: Optional[tuple] = None) -> List[Issue]:
    """baseline: the result of baselined(), when the caller already has it."""
    tag, frozen = baseline or baselined(repo, req_root)
    current = {r.path: r for r in reqs}
    issues: List[Issue] = []
    tagged = None
    both = _IGNORED + _CARRY
    for path, (fm, body) in sorted(frozen.items()):
        now = current.get(path)
        if now is None:
            issues.append(Issue("error", path, "requirement files are never deleted (baseline %s)" % tag))
            continue
        sections = parse_sections(body)
        if _canon(now.fields, now.sections) == _canon(fm, sections):
            continue
        if _canon(now.fields, now.sections, both) == _canon(fm, sections, both):
            # the text is the same and the release moved: a carry-over, when it is recorded as one
            if tagged is None:
                tagged = {t[len("req/"):] for t in baseline_tags(repo)}
            msg = carry_error(Requirement(path, fm), now, tagged)
            if msg:
                issues.append(Issue("error", path, "%s (baseline %s)" % (msg, tag)))
        else:
            issues.append(Issue("error", path, "baselined requirement changed; use supersedes (baseline %s)" % tag))
    return issues


def tag_issues(repo: Path, req_root: str, reqs: List[Requirement]) -> List[Issue]:
    """A release file whose tag req/<X> is not in this clone although the flow has moved past it: a later release
    has a file, or work on the release has started. Without the tag nothing of that release is frozen here, and
    every check that reads the baseline says nothing."""
    folder = Path(repo) / _join(req_root, "releases")
    files = sorted((p.stem for p in folder.glob("*.md")), key=release_key) if folder.is_dir() else []
    if not files:
        return []
    tags = set(baseline_tags(repo))
    out: List[Issue] = []
    for n, x in enumerate(files):
        if "req/" + x in tags:
            continue
        started = any(r.release == x and r.status in ("in-progress", "done") for r in reqs)
        if n < len(files) - 1 or started:
            out.append(Issue("warning", _join(req_root, "releases", x + ".md"),
                             "release %s has no tag req/%s in this clone, so nothing of it is frozen here. Fetch "
                             "the tags (git fetch --tags). If the release was never tagged, tag it and push the "
                             "tag (req-compile)" % (x, x)))
    return out


def _same_refine(a: Refine, b: Refine) -> bool:
    def canon(r: Refine):
        return r.fields, r.request, [(n.nid, n.title, n.fields, n.answers) for n in r.nodes]
    return canon(a) == canon(b)


def check_refine_baseline(repo: Path, req_root: str, refines: List[Refine],
                          baseline: Optional[tuple] = None) -> List[Issue]:
    """Refine files linked from baselined requirements may not change or disappear."""
    tag, frozen = baseline or baselined(repo, req_root)
    if tag is None:
        return []
    paths = set()
    for path, (fm, _body) in frozen.items():
        ref = parse_ref(str(Requirement(path, fm).refine or ""))
        if ref:
            paths.add(_join(req_root, "refine/%s.md" % ref[0][3:]))
    tree = read_tree(repo, tag, _join(req_root, "refine"))
    current = {r.path: r for r in refines}
    issues: List[Issue] = []
    for path in sorted(paths):
        blob = tree.get(path)
        if blob is None:
            continue  # not in the tagged tree: nothing frozen
        try:
            old = parse_refine(path, blob.decode("utf-8-sig").replace("\r\n", "\n"))
        except (ParseError, UnicodeDecodeError):
            continue
        now = current.get(path)
        if now is None:
            issues.append(Issue("error", path, "refine file linked from a baselined requirement deleted (baseline %s)" % tag))
        elif not _same_refine(now, old):
            issues.append(Issue("error", path, "refine file linked from a baselined requirement changed "
                                "(baseline %s); a tree is opened again only before the baseline. New work goes "
                                "through req-write as a change (supersedes:)" % tag))
    return issues
