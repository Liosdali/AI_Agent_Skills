"""The worked samples under tests/samples are what a team gets after req-write and req-check (the review is done
and the trees are closed): they must pass the real check."""
from __future__ import annotations

import shutil
import unittest
from pathlib import Path

import helpers  # noqa: F401  (sets up sys.path)
from helpers import TOOLS, make_repo
from reqlib.model import load_requirements
from reqlib.refine import list_value, load_refines
from reqlib.votes import option_answers
from test_cli import run_req

SAMPLES = Path(__file__).resolve().parent / "samples"
SIZES_OK = ("XS", "S")


def _files(name: str) -> dict:
    root = SAMPLES / name
    return {p.relative_to(root).as_posix(): p.read_text(encoding="utf-8")
            for p in sorted(root.rglob("*")) if p.is_file() and p.name != ".gitkeep"}


def _repo(name: str) -> Path:
    repo = make_repo(_files(name))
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
            for n in r.nodes:  # a node with children opens with its scope question
                if n.fields.get("children"):
                    self.assertTrue(n.title.endswith("scope"), (r.id, n.nid, n.title))
                if n.fields.get("source") == "suggestion":
                    opts = list_value(n.fields.get("options"))
                    ans = list_value(n.fields.get("answer"))
                    self.assertTrue(set(ans) <= set(opts), (r.id, n.nid))
        for q in reqs:
            self.assertIn(q.size, SIZES_OK, q.id)
            self.assertTrue(q.refine, q.id)
        for p in (repo / "inbox").glob("*.md"):  # every item carries a marker
            for line in p.read_text(encoding="utf-8").splitlines():
                if line.startswith("- "):
                    self.assertIn("→", line)
        return refines, reqs

    def test_shop_sample(self):
        refines, reqs = self._common("shop")
        tree = next(r for r in refines if r.id == "RF-shop")
        self.assertEqual(tree.node("N1").title, "Release scope")  # the scope question is the root
        self.assertGreaterEqual(max(_depth(tree, n.nid) for n in tree.nodes), 3)
        self.assertTrue(any(n.fields.get("out_of_scope") for n in tree.nodes))
        self.assertTrue(any(q._s("type") == "constraint" for q in reqs))
        approved = [q for q in reqs if q.status == "approved"]  # exercises: needs a release and a closed tree
        self.assertTrue(approved and all(q.release for q in approved))
        decl = next(q for q in reqs if q.id == "REQ-checkout-card-declined")
        self.assertEqual(decl.depends_on, ["REQ-checkout-card-provider"])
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
        self.assertEqual(len(tree.nodes), 2)
        self.assertEqual(tree.node("N2").fields["answer"], "#1A73E8")  # quoted in the file
        new = next(q for q in reqs if q.supersedes)
        old = next(q for q in reqs if q.id == new.supersedes)
        self.assertEqual((old.status, old.release), ("superseded", "2026-S50"))
        self.assertEqual(new.fields["screen"], "orders/order-detail#summary")
        self.assertIn("#1A73E8", new.sections["Statement"])


if __name__ == "__main__":
    unittest.main()
