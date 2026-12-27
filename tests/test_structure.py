import subprocess
import tempfile
import unittest
from pathlib import Path

from tools import check_structure


class StructureCheckTest(unittest.TestCase):
    def make_repo(self) -> Path:
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        root = Path(tmp.name)
        (root / "AGENTS.md").write_text("# root\n[ref](docs/ok.md#sec-one)\n[gh](docs/ok.md#4-a--b--c)\n", encoding="utf-8")
        (root / "docs").mkdir()
        (root / "docs/ok.md").write_text("# Title\n\n## Sec One\n\n### 4. A / B / C\n\nok\n", encoding="utf-8")
        skill = root / "engineering/demo"
        skill.mkdir(parents=True)
        (skill / "references").mkdir()
        (skill / "references/guide.md").write_text(
            "# Guide\n\n"
            "````md\n```md\n[nested-example](../missing.md)\n```\n````\n\n"
            "[ok](<../../../docs/ok.md>)\n",
            encoding="utf-8",
        )
        (skill / "SKILL.md").write_text(
            "---\nname: demo\ndescription: |\n  demo skill description\n---\n\n"
            "[guide](references/guide.md#guide)\n"
            "[ext](https://example.com/nope)\n"
            "```md\n[fake](references/missing-in-code.md)\n```\n",
            encoding="utf-8",
        )
        return root

    def test_real_repo_passes(self):
        errors = check_structure.check_repo(check_structure.ROOT)
        self.assertEqual(errors, [], "\n".join(errors))

    def test_clean_synthetic_repo_passes(self):
        self.assertEqual(check_structure.check_repo(self.make_repo()), [])

    def test_catches_broken_link_and_anchor(self):
        root = self.make_repo()
        (root / "AGENTS.md").write_text(
            "# root\n[bad](docs/ghost.md#sec)\n[anch](docs/ok.md#nope)\n[self](#missing)\n",
            encoding="utf-8",
        )
        errors = check_structure.check_repo(root)
        self.assertTrue(any("AGENTS.md:2" in e and "docs/ghost.md#sec" in e for e in errors), errors)
        self.assertTrue(any("AGENTS.md:3" in e and "标题锚点失效" in e for e in errors), errors)
        self.assertTrue(any("AGENTS.md:4" in e and "页内锚点失效" in e for e in errors), errors)

    def test_catches_broken_link_in_references(self):
        root = self.make_repo()
        ref = root / "engineering/demo/references/guide.md"
        ref.write_text("# Guide\n\n[broken](./ghost.md)\n", encoding="utf-8")
        errors = check_structure.check_repo(root)
        self.assertTrue(any("references/guide.md:3" in e for e in errors), errors)

    def test_catches_frontmatter_defects_including_empty_block_scalar(self):
        root = self.make_repo()
        skill_md = root / "engineering/demo/SKILL.md"
        skill_md.write_text("# no frontmatter\n", encoding="utf-8")
        self.assertTrue(any("frontmatter" in e for e in check_structure.check_repo(root)))
        skill_md.write_text("---\nname: wrong\ndescription: ok\n---\n", encoding="utf-8")
        self.assertTrue(any("不一致" in e for e in check_structure.check_repo(root)))
        skill_md.write_text("---\nname: demo\ndescription: |\n\n---\n", encoding="utf-8")
        self.assertTrue(any("description" in e for e in check_structure.check_repo(root)))

    def test_catches_always_on_budget_bloat(self):
        root = self.make_repo()
        (root / "AGENTS.md").write_text("x" * 1601, encoding="utf-8")
        errors = check_structure.check_repo(root)
        self.assertTrue(any("超过常驻预算" in e for e in errors), errors)

    def test_index_mode_checks_staged_not_working_tree(self):
        root = self.make_repo()
        subprocess.run(["git", "init", "-q"], cwd=root, check=True)
        (root / "AGENTS.md").write_text("# root\n[bad](docs/missing.md)\n", encoding="utf-8")
        subprocess.run(["git", "add", "."], cwd=root, check=True)
        (root / "AGENTS.md").write_text("# root\n[ref](docs/ok.md#sec-one)\n[gh](docs/ok.md#4-a--b--c)\n", encoding="utf-8")
        self.assertEqual(check_structure.check_repo(root, use_index=False), [])
        idx_errors = check_structure.check_repo(root, use_index=True)
        self.assertTrue(any("AGENTS.md:2" in e for e in idx_errors), idx_errors)

    def test_catches_banner_comment_outside_learning_only(self):
        root = self.make_repo()
        (root / "workflows/learning/demo").mkdir(parents=True)
        (root / "workflows/learning/demo/lesson.py").write_text("# ---- section ----\nx = 1\n", encoding="utf-8")
        self.assertEqual(check_structure.check_repo(root), [])
        bad = root / "engineering/demo/run.py"
        bad.write_text("# ---- section ----\nx = 1\n", encoding="utf-8")
        errors = check_structure.check_repo(root)
        self.assertTrue(any("engineering/demo/run.py:1" in e and "横幅注释" in e for e in errors), errors)


if __name__ == "__main__":
    unittest.main()
