import importlib.util
import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

SCRIPT = Path(__file__).resolve().parents[1] / "workflows/development/agents-md-guard/scripts/run_constraints.py"
SPEC = importlib.util.spec_from_file_location("run_constraints", SCRIPT)
guard = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(guard)


class AgentsMdGuardTest(unittest.TestCase):
    def run_cli(self, root: Path, manifest: dict, *extra: str) -> subprocess.CompletedProcess[str]:
        mf = root / ".agents-constraints.json"
        mf.write_text(json.dumps(manifest, ensure_ascii=False), encoding="utf-8")
        return subprocess.run(
            [sys.executable, "-X", "utf8", str(SCRIPT), "--root", str(root), *extra],
            capture_output=True,
            text=True,
            encoding="utf-8",
            check=False,
        )

    def test_detects_violation_and_passes_clean(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            src = root / "src"
            src.mkdir()
            bad = src / "a.py"
            bad.write_text("import pymysql\n", encoding="utf-8")
            manifest = {
                "version": 1,
                "checks": [
                    {
                        "id": "no-mysql",
                        "description": "禁直连 MySQL",
                        "level": "block",
                        "type": "pattern",
                        "include": ["src/**/*.py"],
                        "pattern": r"\bpymysql\b",
                        "remediation": "改走白名单 API",
                    }
                ],
            }
            res = self.run_cli(root, manifest)
            self.assertEqual(res.returncode, 1, res.stdout)
            self.assertIn("src/a.py:1", res.stdout)
            self.assertIn("改走白名单 API", res.stdout)
            bad.write_text("x = 1\n", encoding="utf-8")
            res2 = self.run_cli(root, manifest)
            self.assertEqual(res2.returncode, 0, res2.stdout)
            self.assertIn("已扫描 1 个文件", res2.stdout)

    def test_zero_match_fails_unless_allow_empty(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            check = {
                "id": "typo-glob",
                "description": "路径写错的规则",
                "level": "block",
                "type": "pattern",
                "include": ["missing/**/*.py"],
                "pattern": r"forbidden",
            }
            res = self.run_cli(root, {"version": 1, "checks": [check]})
            self.assertEqual(res.returncode, 1, res.stdout)
            self.assertIn("空真", res.stdout)
            check["allow_empty"] = True
            res2 = self.run_cli(root, {"version": 1, "checks": [check]})
            self.assertEqual(res2.returncode, 0, res2.stdout)

    def test_all_excluded_fails_unless_allow_empty(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            src = root / "src"
            src.mkdir()
            (src / "a.py").write_text("import pymysql\n", encoding="utf-8")
            (src / "b.py").write_text("import pymysql\n", encoding="utf-8")
            check = {
                "id": "over-excluded",
                "description": "排除过宽",
                "level": "block",
                "type": "pattern",
                "include": ["src/**/*.py"],
                "exclude": ["src/**/*.py"],
                "pattern": r"\bpymysql\b",
            }
            res = self.run_cli(root, {"version": 1, "checks": [check]})
            self.assertEqual(res.returncode, 1, res.stdout)
            self.assertIn("空真", res.stdout)
            self.assertIn("全被 exclude 排除", res.stdout)
            check["allow_empty"] = True
            res2 = self.run_cli(root, {"version": 1, "checks": [check]})
            self.assertEqual(res2.returncode, 0, res2.stdout)
            self.assertIn("已扫描 0 个文件", res2.stdout)
            self.assertIn("排除 2 个", res2.stdout)

    def test_warn_level_does_not_block(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / "a.txt").write_text("TODO fix\n", encoding="utf-8")
            manifest = {
                "version": 1,
                "checks": [
                    {
                        "id": "warn-todo",
                        "level": "warn",
                        "type": "pattern",
                        "include": ["*.txt"],
                        "pattern": "TODO",
                    }
                ],
            }
            res = self.run_cli(root, manifest)
            self.assertEqual(res.returncode, 0, res.stdout)
            self.assertIn("[WARN]", res.stdout)

    def test_staged_filter_skips_unrelated_paths(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            subprocess.run(["git", "init", "-q"], cwd=root, check=True)
            (root / "docs.md").write_text("hello\n", encoding="utf-8")
            subprocess.run(["git", "add", "docs.md"], cwd=root, check=True)
            manifest = {
                "version": 1,
                "checks": [
                    {
                        "id": "only-src",
                        "level": "block",
                        "type": "pattern",
                        "paths": ["src/"],
                        "include": ["src/**/*.py"],
                        "pattern": "bad",
                    }
                ],
            }
            res = self.run_cli(root, manifest, "--staged")
            self.assertEqual(res.returncode, 0, res.stdout)
            self.assertIn("跳过 1", res.stdout)


if __name__ == "__main__":
    unittest.main()
