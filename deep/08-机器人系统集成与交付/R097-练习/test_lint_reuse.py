import unittest
from lint_reuse import ROOT, lint

class ReuseTest(unittest.TestCase):
    page = (ROOT / "一页技术发现.md").read_text(encoding="utf-8")

    def test_sample(self):
        self.assertTrue(lint(self.page)["format_ok"])

    def test_integrity_not_reliability(self):
        self.assertFalse(lint(self.page)["evidence_verified"])
        self.assertFalse(lint(self.page)["transfer_approved"])

    def test_missing_boundary(self):
        self.assertIn("missing:不可外推", lint(self.page.replace("## 不可外推", "## 口号"))["problems"])

    def test_duplicated_sections(self):
        self.assertIn("duplicate:观察", lint(self.page + "\n## 观察\n第二段。")["problems"])

    def test_empty_content(self):
        self.assertIn("empty:观察", lint("## 观察\n123")["problems"])

    def test_too_long(self):
        self.assertIn("outside_teaching_length", lint(self.page + "后" * 550)["problems"])
