import io
import runpy
import tempfile
import unittest
from contextlib import redirect_stdout
from pathlib import Path

WORKFLOWS = Path(__file__).resolve().parents[1] / "workflows"
OWNER = WORKFLOWS / "development/owner-engineering-playbook"
FEATURE = runpy.run_path(str(OWNER / "scripts/检查/feature.py"))
TEAM = runpy.run_path(str(WORKFLOWS / "collaboration/orca-multi-model/scripts/team.py"))


class FeatureTests(unittest.TestCase):
    def setUp(self):
        work = tempfile.TemporaryDirectory()
        self.addCleanup(work.cleanup)
        self.root = Path(work.name).resolve()
        self.name = "R-012-resume.md"
        self.path = FEATURE["create"](self.root, self.name, "继续学习")
        self.example = (OWNER / "assets/功能交付示例.md").read_text("utf8")
        self.ready = self.example.replace("教学示例，仅演示已确认的格式，不能作为真实授权。", "测试夹具 1.0")

    def snapshot(self, text):
        self.path.write_text(text, encoding="utf8")
        return FEATURE["snapshot"](self.root, self.name)

    def test_draft_is_not_authorized(self):
        draft = self.path.read_text("utf8")
        self.assertIn("用户原始需求：继续学习", draft)
        with self.assertRaises(FileExistsError):
            FEATURE["create"](self.root, self.name, "其他需求")
        with self.assertRaises(ValueError):
            FEATURE["create"](self.root, "../bad.md", "其他需求")
        for text in (draft, self.example):
            with self.assertRaises(ValueError):
                self.snapshot(text)

    def test_rejects_incomplete_or_uncovered_items(self):
        for old, new in (("AC-1、AC-2", "AC-1"), ("AC-1、AC-2", "AC-3"),
                         ("### AC-2", "### AC-1"), ("### T-2", "### T-1"),
                         ("失败判定", "说明"), ("未决事项：无", "未决事项：权限待定"),
                         ("定稿依据：测试夹具 1.0", "定稿依据："), ("R-012", "R-999")):
            with self.subTest(old=old, new=new), self.assertRaises(ValueError):
                self.snapshot(self.ready.replace(old, new))

    def test_same_contract_for_orca_and_private_evaluation(self):
        spec, ac = self.snapshot(self.ready)
        self.assertIn("T-2", spec)
        self.assertIn("## AC-2", ac)
        with redirect_stdout(io.StringIO()):
            for role in ("implementer", "evaluator"):
                args = ["brief", str(self.root), role, "--round", "1", "--feature", self.name]
                if role == "evaluator":
                    args.extend(["--build", "测试版本 local"])
                self.assertEqual(TEAM["main"](args), 0)
        folder = self.root / "docs/orca/briefs"
        private = (folder / "r1-implementer.md").read_text("utf8")
        public = (folder / "r1-evaluator.md").read_text("utf8")
        self.assertIn("实现流程", private)
        self.assertNotIn("实现流程", public)
        self.assertNotIn("测试夹具", public)
        self.assertIn("用户原始需求：我说", public)
        self.assertIn("## AC-2", public)
        self.assertFalse((folder.parent / "spec.md").exists())
