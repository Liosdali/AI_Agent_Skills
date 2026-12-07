from __future__ import annotations

import unittest

from helpers import base_files, git, make_repo, req_text, write
from reqlib.baseline import check_baseline
from reqlib.gitutil import changed_files, latest_baseline_tag
from reqlib.model import load_requirements
from reqlib.report import _baseline_ids, finding_path

PATH = "reqs/pay/REQ-pay-a.md"


def reload(repo):
    return load_requirements(repo, ".")[0]


def approved(**kw):
    return req_text(id="REQ-pay-a", status="approved", release="2026-S50", **kw)


def tagged_repo(tag="req/2026-S50", text=None):
    repo = make_repo({**base_files(), PATH: text or approved()})
    git(repo, "tag", tag)
    return repo


def commit(repo, msg="change"):
    git(repo, "add", "-A")
    git(repo, "commit", "-m", msg)


class BaselineTests(unittest.TestCase):
    def test_no_tag_no_issues(self):
        repo = make_repo({**base_files(), PATH: req_text(id="REQ-pay-a")})
        self.assertEqual(check_baseline(repo, ".", reload(repo)), [])

    def test_status_change_allowed(self):
        repo = tagged_repo()
        write(repo, PATH, req_text(id="REQ-pay-a", status="in-progress", release="2026-S50"))
        commit(repo)
        self.assertEqual(check_baseline(repo, ".", reload(repo)), [])

    def test_crlf_blob_not_flagged(self):
        repo = make_repo({**base_files()})
        p = repo / PATH
        p.parent.mkdir(parents=True)
        p.write_bytes(approved().replace("\n", "\r\n").encode())
        commit(repo)
        git(repo, "tag", "req/2026-S50")
        write(repo, PATH, approved())
        commit(repo)
        self.assertEqual(check_baseline(repo, ".", reload(repo)), [])

    def test_statement_change_rejected(self):
        repo = tagged_repo()
        write(repo, PATH, approved(statement="The system shall do something else."))
        commit(repo)
        self.assertTrue(any("supersedes" in i.message for i in check_baseline(repo, ".", reload(repo))))

    def test_deleted_file_rejected(self):
        repo = tagged_repo()
        git(repo, "rm", PATH)
        commit(repo)
        self.assertTrue(any("never deleted" in i.message for i in check_baseline(repo, ".", reload(repo))))

    def edited(self, text):
        repo = tagged_repo(text=text)
        write(repo, PATH, text.replace("reject refunds", "refuse refunds"))
        commit(repo)
        reqs = reload(repo)
        return check_baseline(repo, ".", reqs), finding_path(["REQ-pay-a"], reqs, _baseline_ids(repo, "."))

    def test_draft_at_tag_stays_editable(self):
        self.assertEqual(self.edited(req_text(id="REQ-pay-a", release="2026-S50")), ([], "light"))

    def test_released_in_tag_is_frozen(self):
        issues, path = self.edited(approved())
        self.assertTrue(any("supersedes" in i.message for i in issues))
        self.assertEqual(path, "full")

    def test_later_release_stays_editable(self):
        self.assertEqual(self.edited(req_text(id="REQ-pay-a", status="approved", release="2026-S51")), ([], "light"))

    def test_latest_tag_by_name(self):
        repo = tagged_repo("req/2026-S49")
        git(repo, "tag", "req/2026-S50")
        self.assertEqual(latest_baseline_tag(repo), "req/2026-S50")

    def test_changed_files(self):
        repo = make_repo({**base_files(), "reqs/pay/REQ-pay-old.md": req_text(id="REQ-pay-old")})
        git(repo, "checkout", "-b", "feat")
        write(repo, "reqs/pay/REQ-pay-new.md", req_text(id="REQ-pay-new"))
        git(repo, "rm", "reqs/pay/REQ-pay-old.md")
        commit(repo)
        self.assertEqual(changed_files(repo, "main", "reqs"),
                         (["reqs/pay/REQ-pay-new.md"], ["reqs/pay/REQ-pay-old.md"]))


if __name__ == "__main__":
    unittest.main()
