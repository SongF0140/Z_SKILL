import contextlib
import io
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

import install
from tools import catalog


class CatalogTest(unittest.TestCase):
    def test_profiles_and_categories(self):
        data = catalog.catalog(install.SKILL_ROOT)
        items = install.discover()
        self.assertEqual({item.name for item in items}, set(data["skills"]))
        for item in items:
            self.assertEqual(catalog.owner(item.relative_to(install.SKILL_ROOT) / "SKILL.md"), item.name)
        for name in data["profiles"]:
            self.assertTrue(catalog.select(data, items, name))
        embedded = {p.name for p in catalog.select(data, items, "embedded")}
        self.assertTrue({"embedded-dev", "good-learning", "knowledge-map"}.issubset(embedded))
        with self.assertRaises(ValueError):
            catalog.select(data, items, "unknown")

    def test_nested_and_legacy(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            skill = root / "workflows/learning/test"
            skill.mkdir(parents=True)
            (skill / "SKILL.md").touch()
            self.assertEqual(list(catalog.discover(root)), [skill])
            old = root / "documents/TEST"
            old.mkdir(parents=True)
            (old / "SKILL.md").touch()
            with self.assertRaises(ValueError):
                list(catalog.discover(root))

    def test_relink_requires_exact_match_and_preserves_backup(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            old = root / "external"
            target = root / "client/test"
            new = root / "domains/mechanical/test"
            for path in (old, new, target.parent):
                path.mkdir(parents=True)
            (new / "SKILL.md").write_text("new")
            (old / "SKILL.md").write_text("original")
            install.link_skill(old, target)
            args = ["install", "--dest", str(target.parent), "--skill", "test", "--relink-from"]
            with patch.object(install, "SKILL_ROOT", root):
                for source, code in ((root, 2), (old, 0)):
                    with (
                        contextlib.redirect_stdout(io.StringIO()),
                        contextlib.redirect_stderr(io.StringIO()),
                        patch("sys.argv", [*args, str(source)]),
                        self.assertRaises(SystemExit) as exc,
                    ):
                        install.main()
                    self.assertEqual(exc.exception.code, code)
            self.assertTrue(target.samefile(new))
            self.assertTrue(next(root.glob(".z-skill-backup-*/test")).samefile(old))
            self.assertEqual((old / "SKILL.md").read_text(), "original")
