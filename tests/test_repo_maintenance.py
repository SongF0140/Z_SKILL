import os
import subprocess
import tempfile
import unittest
from pathlib import Path

from tools import check_evolution, check_migration_refs, stage_safe


class StageSafeTest(unittest.TestCase):
    def make_repo(self) -> Path:
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        repo = Path(tmp.name)
        subprocess.run(["git", "init", "-q"], cwd=repo, check=True)
        subprocess.run(["git", "config", "user.email", "t@example.com"], cwd=repo, check=True)
        subprocess.run(["git", "config", "user.name", "t"], cwd=repo, check=True)
        (repo / "workflows/dev/demo").mkdir(parents=True)
        (repo / "workflows/dev/demo/SKILL.md").write_text("v1\n", encoding="utf-8")
        (repo / "evolution-log.md").write_text(
            "# log\n\n| 日期 | skill | 变更摘要 | 变更文件 |\n| --- | --- | --- | --- |\n",
            encoding="utf-8",
        )
        subprocess.run(["git", "add", "."], cwd=repo, check=True)
        subprocess.run(["git", "commit", "-qm", "init"], cwd=repo, check=True)
        return repo

    def test_stage_filters_interleaved_log_and_reorder_preserves_check_evolution(self):
        repo = self.make_repo()
        (repo / "a.txt").write_text("ours\n", encoding="utf-8")
        (repo / "b.txt").write_text("other\n", encoding="utf-8")
        evo = repo / "evolution-log.md"
        base = evo.read_text(encoding="utf-8")
        concurrent = "| 2026-12-27 | other | concurrent row | b.txt |\n"
        ours = "| 2026-12-27 | demo | our row | a.txt |\n"
        evo.write_text(base + concurrent + ours, encoding="utf-8")

        preview = stage_safe.stage_partial(repo, ["a.txt"], ("| other |",), apply=False)
        self.assertEqual(preview, {"files": ["a.txt"], "staged_rows": 1, "deferred_rows": 1, "applied": False})
        self.assertEqual(
            subprocess.check_output(["git", "diff", "--cached", "--name-only"], cwd=repo).decode("utf-8").strip(),
            "",
        )

        applied = stage_safe.stage_partial(repo, ["a.txt"], ("| other |",), apply=True)
        self.assertTrue(applied["applied"])
        staged = subprocess.check_output(["git", "diff", "--cached", "--name-only"], cwd=repo).decode("utf-8").splitlines()
        self.assertEqual(staged, ["a.txt", "evolution-log.md"])
        staged_evo = subprocess.check_output(["git", "show", ":evolution-log.md"], cwd=repo).decode("utf-8")
        self.assertIn("| demo |", staged_evo)
        self.assertNotIn("| other |", staged_evo)
        self.assertIn("| other |", evo.read_text(encoding="utf-8"))

        subprocess.run(["git", "commit", "-qm", "ours"], cwd=repo, check=True)
        reordered = stage_safe.reorder_log(repo, ("| other |",), apply=True)
        self.assertEqual(reordered["moved_to_tail"], 1)
        lines = evo.read_text(encoding="utf-8").splitlines()
        self.assertTrue(lines[-1].startswith("| 2026-12-27 | other |"))
        subprocess.run(["git", "add", "b.txt", "evolution-log.md"], cwd=repo, stderr=subprocess.DEVNULL, check=True)
        old_cwd = Path.cwd()
        try:
            os.chdir(repo)
            check_evolution.check()
        finally:
            os.chdir(old_cwd)


class MigrationRefsTest(unittest.TestCase):
    def test_catches_slash_encoded_split_and_broken_url(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            live = root / "ok.txt"
            live.write_text("ok", encoding="utf-8")
            (root / "sample.py").write_text(
                'a = "engineering/orca-multi-model"\n'
                'b = Path("x") / "engineering" / "orca-multi-model"\n'
                'c = "engineering%2Forca-multi-model"\n'
                f'd = "file:///{(root / "missing.md").as_posix()}"\n'
                f'e = "file:///{live.as_posix()}"\n'
                f'f = "{(root / "missing2.md").as_uri()}"\n'
                f'g = "{live.as_uri()}"\n'
                f"h = '{live.as_uri()}?q=1#L2'.\n"
                'i = "ok%0Aline"\n'
                'j = "engineering/orca-multi-model"\n',
                encoding="utf-8",
            )
            (root / "evolution-log.md").write_text("engineering/orca-multi-model\n", encoding="utf-8")

            hits = check_migration_refs.scan_roots(
                [root],
                ["engineering/orca-multi-model"],
                exclude_prefixes=("evolution-log.md",),
                url_root_prefix=root.as_posix(),
            )
            joined = "\n".join(hits)
            self.assertIn("sample.py:1", joined)
            self.assertIn("sample.py:2", joined)
            self.assertIn("sample.py:3", joined)
            self.assertIn("sample.py:4", joined)
            self.assertNotIn("sample.py:5", joined)
            self.assertIn("sample.py:6", joined)
            self.assertNotIn("sample.py:7", joined)
            self.assertNotIn("sample.py:8", joined)
            self.assertIn("sample.py:10", joined)
            self.assertNotIn("evolution-log.md", joined)

            other = (
                "file:///etc/nonexistent-zskill-check\n"
                if os.name == "nt"
                else "file:///Z:/nonexistent-zskill-check\n"
            )
            (root / "cross_os.md").write_text(other, encoding="utf-8")
            self.assertEqual(
                check_migration_refs.scan_roots([root], ["engineering/orca-multi-model"], exclude_prefixes=("sample.py", "evolution-log.md")),
                [],
            )

    def test_real_repo_has_no_migrated_legacy_refs(self):
        repo = Path(__file__).resolve().parents[1]
        legacy = [
            "knowledge/knowledge-map",
            "knowledge/study-material-workflow",
            "engineering/agents-md-guard",
            "engineering/owner-engineering-playbook",
            "engineering/orca-multi-model",
            "engineering/dsh-plugin-runtime-diagnosis",
            "documents/demo-video",
            "documents/lab-report-docx",
            "documents/ppt-craft",
        ]
        hits = check_migration_refs.scan_roots(
            [repo],
            legacy,
            exclude_prefixes=("evolution-log.md", "docs/审查记录", "tests/test_repo_maintenance.py"),
        )
        self.assertEqual(hits, [], "\n".join(hits))


if __name__ == "__main__":
    unittest.main()
