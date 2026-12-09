"""The worked samples under tests/samples are what a team gets after req-write, req-check and req-compare (the
review is done, the trees are closed, the reports are written): they must pass the real check, also as a pull
request against the state before the branch."""
from __future__ import annotations

import shutil
import unittest
from pathlib import Path

import helpers  # noqa: F401  (sets up sys.path)
from helpers import TOOLS, git, make_repo, write
from reqlib.model import load_requirements
from reqlib.refine import NEED, list_value, load_refines
from reqlib.report import compared_files, hashes, parse_report, report_path
from reqlib.review import parse_review, to_review
from reqlib.votes import option_answers
from test_cli import run_req

SAMPLES = Path(__file__).resolve().parent / "samples"
SIZES_OK = ("XS", "S")
CONFIG = ("team.md", "glossary.md", "req.config", "smells-en.txt", "smells-tr.txt", "absolutes-tr.txt")
# 'iade' is the Turkish sample; ../test_turkish.py holds its tests
BRANCH = {"shop": "reqs/ayse-shop", "button": "reqs/ayse-pay-button-colour", "iade": "reqs/ayse-iade"}
# What the base held before the branch, next to the config files. The button change supersedes a requirement
# that was approved and released in 2026-S50.
BEFORE = {"shop": (), "iade": (), "button": ("inbox/mehmet-2026-11-02.md", "refine/order-pay.md",
                                             "reqs/orders/REQ-orders-pay-button.md")}


def _files(name: str) -> dict:
    root = SAMPLES / name
    return {p.relative_to(root).as_posix(): p.read_text(encoding="utf-8")
            for p in sorted(root.rglob("*")) if p.is_file() and p.name != ".gitkeep"}


def _repo(name: str) -> Path:
    repo = make_repo(_files(name))
    shutil.copytree(str(TOOLS), str(repo / "tools"), ignore=shutil.ignore_patterns("__pycache__"))
    return repo


def pr_repo(name: str) -> Path:
    """The sample as a pull request: 'main' holds the state before the branch, the branch holds the sample.
    Each vote file is committed by its voter, as the PR check asks."""
    files = _files(name)
    base = {p: t for p, t in files.items() if p in CONFIG + BEFORE[name]}
    for p in BEFORE[name]:
        base[p] = base[p].replace("status: superseded", "status: approved")
    repo = make_repo(base)
    if name == "button":
        git(repo, "tag", "req/2026-S50")
    git(repo, "checkout", "-b", BRANCH[name])
    votes = {p: t for p, t in files.items() if "/r1/" in p or "/r2/" in p}
    for p, t in files.items():
        if p not in votes:
            write(repo, p, t)
    git(repo, "add", "-A")
    git(repo, "commit", "-m", "requirements")
    for p, t in sorted(votes.items()):
        write(repo, p, t)
        git(repo, "add", "-A", email="%s@x.invalid" % Path(p).stem)
        git(repo, "commit", "-m", "vote", email="%s@x.invalid" % Path(p).stem)
    shutil.copytree(str(TOOLS), str(repo / "tools"), ignore=shutil.ignore_patterns("__pycache__"))
    return repo


def _depth(refine, nid: str) -> int:
    n, d = refine.node(nid), 1
    while n.fields.get("parent"):
        n, d = refine.node(n.fields["parent"]), d + 1
    return d


class SampleTest(unittest.TestCase):
    def _load(self, name):
        repo = _repo(name)
        refines, _ = load_refines(repo, ".")
        reqs, _ = load_requirements(repo, ".")
        return repo, refines, reqs

    def _common(self, name):
        repo, refines, reqs = self._load(name)
        code, out, _ = run_req(repo, "check")
        self.assertEqual(code, 0, out)
        self.assertIn("0 error(s), 0 warning(s)", out)  # a warning would teach bad style
        for r in refines:
            self.assertEqual(r.status, "closed", r.id)
            need = r.node(NEED)  # every tree starts with the need, in the person's words
            self.assertEqual((need.title, need.fields.get("source"), need.fields.get("children")),
                             ("Need", "user", ["N1"]), r.id)
            self.assertEqual(r.node("N1").fields.get("parent"), NEED, r.id)
            for n in r.nodes:  # after the need, a node with children opens with its scope question
                if n.fields.get("children") and n.nid != NEED:
                    self.assertTrue(n.title.endswith("scope"), (r.id, n.nid, n.title))
                if n.fields.get("source") == "suggestion":
                    opts = list_value(n.fields.get("options"))
                    ans = list_value(n.fields.get("answer"))
                    self.assertTrue(set(ans) <= set(opts), (r.id, n.nid))
        for q in reqs:
            self.assertIn(q.size, SIZES_OK, q.id)
            self.assertTrue(q.refine, q.id)
            self.assertTrue(q.sections.get("Rationale", "").strip(), q.id)
            self.assertNotRegex(q.id, r"blue|grey|eur|usd|\d{2,}", q.id)  # an ID names the thing, never a value
        for p in (repo / "inbox").glob("*.md"):  # every item carries a marker
            for line in p.read_text(encoding="utf-8").splitlines():
                if line.startswith("- "):
                    self.assertIn("→", line)
        return refines, reqs

    def _as_pull_request(self, name):
        """The reports of the sample are the ones its branch needs: the PR check passes, the review lists every
        requirement of the branch with its current hash, and the comparison is fresh."""
        repo = pr_repo(name)
        reqs, _ = load_requirements(repo, ".")
        code, out, err = run_req(repo, "check", "--base", "main")
        self.assertEqual(code, 0, out + err)
        self.assertIn("0 error(s), 0 warning(s)", out)
        review = parse_review((repo / report_path(repo, ".", BRANCH[name], "review")).read_text(encoding="utf-8"))
        want = {r.id: h for r, h in to_review(repo, ".", "main", reqs)}
        self.assertTrue(want)
        self.assertEqual(review.entries, want)
        self.assertEqual([f for f in review.findings if not f.decision], [])
        rep = parse_report((repo / report_path(repo, ".", BRANCH[name])).read_text(encoding="utf-8"))
        self.assertEqual((rep.base_hash, rep.head_hash), hashes(repo, ".", "main"))
        self.assertEqual(rep.open_work, "none")
        return repo, reqs, rep

    def test_shop_sample(self):
        refines, reqs = self._common("shop")
        tree = next(r for r in refines if r.id == "RF-shop")
        self.assertEqual(tree.node("N1").title, "Release scope")  # the scope question follows the need
        self.assertGreaterEqual(max(_depth(tree, n.nid) for n in tree.nodes), 4)
        self.assertTrue(any(n.fields.get("out_of_scope") for n in tree.nodes))
        self.assertTrue(any(q._s("type") == "constraint" for q in reqs))
        approved = [q for q in reqs if q.status == "approved"]  # exercises: needs a release and a closed tree
        self.assertTrue(approved and all(q.release for q in approved))
        decl = next(q for q in reqs if q.id == "REQ-checkout-card-declined")
        self.assertEqual(decl.depends_on, ["REQ-checkout-card-provider"])
        # one behaviour per requirement: the message and the state of the order are two leaves
        self.assertNotIn(" and keep ", decl.sections["Statement"])
        order = next(q for q in reqs if q.id == "REQ-checkout-declined-order")
        self.assertEqual(order.refine, "RF-shop#N12")
        coverage = tree.node("N13")  # the coverage question is on record, with the areas that were not chosen
        self.assertEqual((coverage.title, coverage.fields["parent"], coverage.fields["answer"]),
                         ("Coverage", "N1", "none of these"))
        self.assertTrue(coverage.fields["no_requirement"])
        team = tree.node("N11")  # a team node whose answers differ is settled by a vote
        self.assertEqual(team.fields["decision"], "vote: CONFLICT-charge-currency")
        self.assertEqual(len(list_value(team.fields["audience"])), 3)
        self.assertEqual(team.fields["reqs"], ["REQ-checkout-charge-currency"])  # the vote resolves into a requirement
        # chosen options are suggestions, and the vote options are the distinct answers (req-decide step 3)
        self.assertEqual({a.source for a in team.answers}, {"suggestion"})
        folder = SAMPLES / "shop" / "decisions" / "CONFLICT-charge-currency"
        self.assertEqual(sorted(option_answers(folder).values()), sorted({a.norm for a in team.answers}))

        leaves = [n for n in tree.nodes if n.fields.get("reqs")]
        self.assertEqual(sorted(i for n in leaves for i in list_value(n.fields["reqs"])),
                         sorted(q.id for q in reqs))

    def test_button_sample(self):
        refines, reqs = self._common("button")
        tree = next(r for r in refines if r.id == "RF-pay-button-colour")
        self.assertEqual([n.nid for n in tree.nodes], ["N0", "N1", "N2"])
        self.assertEqual(tree.node("N2").fields["answer"], "#1A73E8")  # quoted in the file
        new = next(q for q in reqs if q.supersedes)
        old = next(q for q in reqs if q.id == new.supersedes)
        self.assertEqual(new.id, old.id + "-2")  # the old slug with the next number; the colour is not in the ID
        self.assertEqual((old.status, old.release), ("superseded", "2026-S50"))
        self.assertEqual(new.fields["screen"], "orders/order-detail#summary")
        self.assertIn("#1A73E8", new.sections["Statement"])

    def test_shop_sample_as_a_pull_request(self):
        repo, reqs, rep = self._as_pull_request("shop")
        self.assertEqual(len(compared_files(repo, ".", "main")[0]), len(reqs))  # a first branch: everything is new

    def test_button_sample_as_a_pull_request(self):
        repo, reqs, rep = self._as_pull_request("button")
        # the old requirement only changed its status: it is not compared again and needs no new review
        self.assertEqual(compared_files(repo, ".", "main")[0], ["reqs/orders/REQ-orders-pay-button-2.md"])


if __name__ == "__main__":
    unittest.main()
