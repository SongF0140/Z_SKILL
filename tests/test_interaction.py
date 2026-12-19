"""Install into temporary directories. Model behavior is evaluated separately."""
import contextlib
import io
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

import install


class EmbeddedProfileTests(unittest.TestCase):
    def test_offline_references_ship_together_and_check_detects_drift(self):
        with tempfile.TemporaryDirectory() as temp:
            dest = Path(temp) / "skills"
            command = [sys.executable, "-B", "-X", "utf8", str(Path(install.__file__).resolve()),
                       "--dest", str(dest), "--copy", "--profile", "embedded"]
            for flags in ([], ["--check"]):
                result = subprocess.run(command + flags, capture_output=True, encoding="utf-8", check=False)
                self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
            for skill, name in (("embedded-dev", "cc3200"), ("good-learning", "答辩")):
                ref = f"references/{name}.md"
                entry = (dest / skill / "SKILL.md").read_text(encoding="utf-8")
                self.assertIn(f"]({ref})", entry)
                self.assertTrue((dest / skill / ref).is_file())
            guide = dest / "good-learning/references/答辩.md"
            self.assertTrue(guide.resolve().is_relative_to(dest.resolve()))
            guide.write_text("本地改动", encoding="utf-8")
            result = subprocess.run(command + ["--check"], capture_output=True, encoding="utf-8", check=False)
            self.assertEqual(result.returncode, 1, result.stdout + result.stderr)
            self.assertIn("已漂移", result.stdout)
            self.assertEqual(guide.read_text(encoding="utf-8"), "本地改动")


class ProtocolIsolationTests(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        root = Path(temp.name).resolve()
        self.workspace = root / "work"
        self.targets = [root / ".claude/CLAUDE.md", root / ".codex/AGENTS.md", self.workspace / "AGENTS.md"]
        fake_home = patch.object(Path, "home", return_value=root)
        fake_home.start()
        self.addCleanup(fake_home.stop)
        self.assertEqual([p for _, p in install.protocol_targets(str(self.workspace))], self.targets)

    def run_install(self, check_only=False):
        with contextlib.redirect_stdout(io.StringIO()):
            return install.install_protocol(str(self.workspace), check_only=check_only)

    def test_protocol_preserves_surroundings_and_detects_drift(self):
        before, after = "个人说明\n", "\n项目说明\n"
        stale = f"{before}{install.MARK_BEGIN}\n旧版\n{install.MARK_END}{after}"
        for target in self.targets:
            target.parent.mkdir()
            target.write_text(stale, encoding="utf-8")
        self.assertEqual(self.run_install(True), 1)
        self.assertTrue(all(p.read_text(encoding="utf-8") == stale for p in self.targets))
        self.assertEqual(self.run_install(), 0)
        source = install.PROTOCOL_SRC.read_text(encoding="utf-8").strip()
        expected = f"{before}{install.MARK_BEGIN}\n{source}\n{install.MARK_END}{after}"
        self.assertEqual(self.run_install(), 0)
        self.assertEqual(self.run_install(True), 0)
        for path in self.targets:
            self.assertEqual(path.read_text(encoding="utf-8"), expected)
        self.targets[-1].write_text(stale, encoding="utf-8")
        self.assertEqual(self.run_install(True), 1)
        self.assertEqual(self.targets[-1].read_text(encoding="utf-8"), stale)

    def test_unbalanced_marker_is_never_repaired_by_overwriting(self):
        doc = self.targets[-1]
        doc.parent.mkdir()
        doc.write_text(install.MARK_BEGIN + "\n个人内容", encoding="utf-8")
        original = doc.read_bytes()
        self.assertEqual(self.run_install(), 1)
        self.assertEqual(doc.read_bytes(), original)
