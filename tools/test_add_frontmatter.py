#!/usr/bin/env python3
"""`updated:` must follow a file's commits, not freeze at its first one.
Run: python3 -m unittest discover tools
"""
import shutil
import subprocess
import sys
import tempfile
import unittest
from datetime import date
from pathlib import Path

TOOL = Path(__file__).with_name("add_frontmatter.py")
GIT = ["git", "-c", "user.name=t", "-c", "user.email=t@example.com", "-c", "core.hooksPath=/dev/null"]
OLD = "---\ntype: doc\nupdated: 2026-01-01\nlinks: []\n---\n\n# Doc\n"


class UpdatedFollowsCommits(unittest.TestCase):
    def setUp(self) -> None:
        self.tmp = Path(tempfile.mkdtemp())
        (self.tmp / "tools").mkdir()
        shutil.copy(TOOL, self.tmp / "tools")
        for name in ("a.md", "b.md", "caf\u00e9.md"):
            (self.tmp / name).write_text(OLD, encoding="utf-8")
        self.git("init", "-q")
        self.git("add", ".")
        self.git("commit", "-q", "-m", "init")

    def tearDown(self) -> None:
        shutil.rmtree(self.tmp, ignore_errors=True)

    def git(self, *args: str) -> None:
        subprocess.run([*GIT, *args], cwd=self.tmp, check=True, capture_output=True)

    def run_tool(self, *args: str) -> None:
        subprocess.run([sys.executable, "tools/add_frontmatter.py", *args], cwd=self.tmp,
                       check=True, capture_output=True)

    def updated(self, name: str) -> str:
        text = (self.tmp / name).read_text(encoding="utf-8")
        return next(ln.split(":", 1)[1].strip() for ln in text.splitlines() if ln.startswith("updated:"))

    def test_plain_run_leaves_updated_alone(self) -> None:
        self.run_tool()
        self.assertEqual(self.updated("a.md"), "2026-01-01")

    def test_stamp_staged_sets_today_on_staged_files_only(self) -> None:
        for name in ("b.md", "caf\u00e9.md"):
            (self.tmp / name).write_text(OLD + "more\n", encoding="utf-8")
            self.git("add", name)
        self.run_tool("--stamp-staged")
        self.assertEqual(self.updated("b.md"), date.today().isoformat())
        self.assertEqual(self.updated("caf\u00e9.md"), date.today().isoformat())
        self.assertEqual(self.updated("a.md"), "2026-01-01")


if __name__ == "__main__":
    unittest.main()
