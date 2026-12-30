"""Updating replaces only machinery the owner never changed. Run: python3 -m unittest discover tools"""
import json
import os
import shutil
import subprocess
import sys
import tempfile
import unittest

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import update_vault as uv

OLD_TOOL, NEW_TOOL = "print('old')\n", "print('new')\n"


class UpdateVault(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.mkdtemp()
        self.addCleanup(shutil.rmtree, self.tmp)
        self.new, self.vault = os.path.join(self.tmp, "new"), os.path.join(self.tmp, "vault")
        old = {"CLAUDE.md": "rules v1\n", "tools/a.py": OLD_TOOL, "tools/gone.py": "x\n",
               ".githooks/pre-commit": "#!/bin/sh\n# old\n",
               ".claude/skills/s/SKILL.md": "---\nname: s\ndescription: old\n---\nbody\n",
               "START-HERE.md": "start\n"}
        new = dict(old, **{"CLAUDE.md": "rules v2\n", "tools/a.py": NEW_TOOL, "tools/b.py": "added\n",
                           ".githooks/pre-commit": "#!/bin/sh\n# new\n",
                           ".claude/skills/s/SKILL.md": "---\nname: s\ndescription: new\n---\nbody\n",
                           "START-HERE.md": "start v2\n", "cv.md": "TEMPLATE CV\n",
                           "evidence-ledger.md": "TEMPLATE\n"})
        for path, text in new.items():
            self.write(self.new, path, text)
        for path, text in old.items():
            if path != "tools/gone.py":
                self.write(self.vault, path, text)
        self.write(self.vault, "cv.md", "MY CV\n")
        self.write(self.vault, "evidence-ledger.md", "MY LEDGER\n")
        versions = {uv.FIRST_VERSION: old, uv.VERSION: {p: t for p, t in new.items() if uv.is_machinery(p)}}
        self.write(self.new, uv.RECORD, json.dumps({"version": uv.VERSION, "versions": {
            v: {p: uv.fingerprint(t.encode(), p) for p, t in files.items()} for v, files in versions.items()}}))
        self.addCleanup(setattr, uv, "NEW", uv.NEW)
        uv.NEW = self.new
        self.git("init", "-q")
        self.commit()

    def write(self, root, path, text):
        full = os.path.join(root, path)
        os.makedirs(os.path.dirname(full), exist_ok=True)
        with open(full, "w", encoding="utf-8", newline="") as f:
            f.write(text)

    def read(self, path):
        with open(os.path.join(self.vault, path), encoding="utf-8") as f:
            return f.read()

    def git(self, *args):
        subprocess.run(["git", "-C", self.vault, "-c", "user.name=t", "-c", "user.email=t@t",
                        "-c", "core.hooksPath=/dev/null", *args], check=True, capture_output=True)

    def commit(self):
        self.git("add", "-A")
        self.git("commit", "-qm", "x", "--allow-empty")

    def run_update(self, *flags):
        with open(os.devnull, "w") as null:
            out, sys.stdout = sys.stdout, null
            try:
                uv.main([self.vault, *flags])
            finally:
                sys.stdout = out

    def test_replaces_and_adds_machinery_only(self):
        self.run_update("--apply")
        self.assertEqual(self.read("tools/a.py"), NEW_TOOL)
        self.assertEqual(self.read("tools/b.py"), "added\n")
        self.assertIn("description: new", self.read(".claude/skills/s/SKILL.md"))
        self.assertEqual(self.read("cv.md"), "MY CV\n")
        self.assertEqual(self.read("evidence-ledger.md"), "MY LEDGER\n")
        self.assertTrue(os.access(os.path.join(self.vault, ".githooks/pre-commit"), os.X_OK))
        _, again = uv.plan(self.vault)
        self.assertEqual((again["replace"], again["add"]), ([], []))

    def test_without_apply_nothing_changes(self):
        self.run_update()
        self.assertEqual(self.read("tools/a.py"), OLD_TOOL)
        self.assertFalse(os.path.exists(os.path.join(self.vault, "tools/b.py")))

    def test_owner_edits_are_left_alone(self):
        self.write(self.vault, "CLAUDE.md", "rules v1\nmy own rule\n")
        self.commit()
        self.run_update("--apply")
        self.assertIn("my own rule", self.read("CLAUDE.md"))
        self.assertEqual(uv.plan(self.vault)[1]["yours"], ["CLAUDE.md"])

    def test_edited_skill_description_counts_as_an_edit(self):
        self.write(self.vault, ".claude/skills/s/SKILL.md", "---\nname: s\ndescription: mine\n---\nbody\n")
        self.assertIn(".claude/skills/s/SKILL.md", uv.plan(self.vault)[1]["yours"])

    def test_hook_frontmatter_and_line_endings_are_not_edits(self):
        self.write(self.vault, "START-HERE.md", "---\r\ntype: doc\r\nupdated: 2026-11-20\r\nlinks: []\r\n---\r\n\r\nstart\r\n")
        self.assertIn("START-HERE.md", uv.plan(self.vault)[1]["replace"])

    def test_file_the_owner_removed_stays_out(self):
        self.write(self.new, "tools/gone.py", "x v2\n")
        self.assertEqual(uv.plan(self.vault)[1]["removed"], ["tools/gone.py"])

    def test_refuses_when_it_could_not_be_undone(self):
        self.write(self.vault, "tools/a.py", "unsaved\n")
        with self.assertRaises(SystemExit):
            self.run_update("--apply")
        self.assertEqual(self.read("tools/a.py"), "unsaved\n")
        self.assertFalse(os.path.exists(os.path.join(self.vault, "tools/b.py")))

    def test_refuses_an_unknown_version_and_other_folders(self):
        self.write(self.vault, uv.RECORD, json.dumps({"version": "9.0", "versions": {}}))
        with self.assertRaises(SystemExit):
            self.run_update()
        with self.assertRaises(SystemExit):
            uv.main([self.tmp])

    def link(self, source, target):
        try:
            os.symlink(source, target)
        except OSError:
            self.skipTest("this computer doesn't allow symlinks")

    def test_symlinked_folder_is_not_written_through(self):
        outside, tools = os.path.join(self.tmp, "outside"), os.path.join(self.vault, "tools")
        shutil.move(tools, outside)
        self.link(outside, tools)
        self.commit()
        with self.assertRaises(SystemExit):
            self.run_update("--apply")
        self.assertEqual(os.listdir(outside), ["a.py"])

    def test_failure_partway_puts_everything_back(self):
        real, calls = shutil.copyfile, []

        def fail_third(src, dst):
            calls.append(dst)
            if len(calls) == 3:
                raise PermissionError("locked")
            return real(src, dst)
        self.addCleanup(setattr, uv.shutil, "copyfile", real)
        uv.shutil.copyfile = fail_third
        with self.assertRaises(SystemExit) as stop:
            self.run_update("--apply")
        self.assertIn("put back", str(stop.exception))
        status = subprocess.run(["git", "-C", self.vault, "status", "--porcelain"],
                                capture_output=True, text=True, check=True).stdout
        self.assertEqual(status, "")

    def test_refuses_without_its_own_history_or_a_saved_copy(self):
        self.write(self.vault, ".gitignore", ".claude/\n")
        self.git("rm", "-rq", "--cached", ".claude")
        self.commit()
        with self.assertRaises(SystemExit):
            self.run_update("--apply")
        shutil.rmtree(os.path.join(self.vault, ".git"))
        with self.assertRaises(SystemExit):
            self.run_update("--apply")
        self.assertEqual(self.read("tools/a.py"), OLD_TOOL)

    def test_symlinked_file_is_not_written_through(self):
        outside = os.path.join(self.tmp, "outside.py")
        with open(outside, "w", encoding="utf-8") as f:
            f.write(OLD_TOOL)
        target = os.path.join(self.vault, "tools/a.py")
        os.remove(target)
        self.link(outside, target)
        self.commit()
        self.run_update("--apply")
        with open(outside, encoding="utf-8") as f:
            self.assertEqual(f.read(), OLD_TOOL)


if __name__ == "__main__":
    unittest.main()
