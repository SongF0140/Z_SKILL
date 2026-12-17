import importlib.util
import io
import tempfile
import unittest
from contextlib import redirect_stderr, redirect_stdout
from pathlib import Path

import install
from tools import catalog

SKILL = install.SKILL_ROOT / "domains" / "3d-art" / "good-modeling"
SPEC = importlib.util.spec_from_file_location("modeling_pipeline", SKILL / "scripts" / "pipeline.py")
pipeline = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(pipeline)


class ModelingPipelineTests(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name).resolve() / "机甲 作品"
        self.root.mkdir()

    def run_cli(self, *argv, expected=0):
        out = io.StringIO()
        with redirect_stdout(out), redirect_stderr(out):
            code = pipeline.main(list(argv))
        self.assertEqual(code, expected, out.getvalue())
        return out.getvalue()

    def test_catalog_discovers_3d_skills_and_profile(self):
        items = install.discover()
        names = {p.name for p in items}
        for skill_name in ("good-modeling", "concept-to-3d", "technical-art", "animation-director"):
            self.assertIn(skill_name, names)
        data = catalog.catalog(install.SKILL_ROOT)
        selected = {p.name for p in catalog.select(data, items, "3d-art")}
        self.assertTrue(
            {"good-modeling", "concept-to-3d", "technical-art", "animation-director",
             "good-learning", "domain-learning", "study-material-workflow", "knowledge-map"} <= selected
        )

    def test_plan_routes_tools_and_collaboration_modes(self):
        mecha = self.run_cli("plan", "--subject", "mecha", "--mode", "陪做", "--video")
        self.assertIn("Sculta", mecha)
        self.assertIn("Blender", mecha)
        self.assertIn("陪做模式", mecha)
        self.assertIn("Playblast", mecha)
        self.assertIn("knowledge-map", mecha)

        character = self.run_cli("plan", "--subject", "character", "--mode", "delegate")
        self.assertIn("Blender 为主", character)
        self.assertIn("代做模式", character)
        self.assertNotIn("knowledge-map", character)

        teach = self.run_cli("plan", "--subject", "产品", "--mode", "教学")
        self.assertIn("教学模式", teach)
        self.assertIn("good-learning", teach)

        self.run_cli("plan", "--subject", "unknown", "--mode", "陪做", expected=1)
        self.run_cli("plan", "--subject", "mecha", "--mode", "unknown", expected=1)

    def test_init_idempotent_and_safe(self):
        self.run_cli("init", str(self.root), "--title", "重装机甲", "--subject", "mecha", "--mode", "陪做", "--video")
        docs = self.root / "docs" / "3d"
        before = {p.name: p.read_bytes() for p in docs.iterdir()}
        self.assertEqual(set(before), {"brief.md", "speculations.md"})
        self.run_cli("init", str(self.root), "--title", "重装机甲", "--subject", "mecha", "--mode", "陪做")
        self.assertEqual(before, {p.name: p.read_bytes() for p in docs.iterdir()})

        # Refuse running inside the skill directory itself.
        self.run_cli("init", str(SKILL), "--title", "bad", "--subject", "mecha", expected=1)

        # Refuse partial directory.
        (docs / "brief.md").unlink()
        self.run_cli("init", str(self.root), "--title", "重装机甲", "--subject", "mecha", expected=1)

    def test_gate_blocks_placeholders_and_unconfirmed_speculations(self):
        self.run_cli("init", str(self.root), "--title", "重装机甲", "--subject", "mecha", "--mode", "陪做", "--video")
        self.run_cli("check", str(self.root), expected=1)

        docs = self.root / "docs" / "3d"
        brief = """# 重装机甲 · 3D 创作简报

- 合作模式：陪做模式
- 作品类型：机甲/硬表面角色
- 工具路线：Sculta + Blender
- 最终用途：动画成片
- 渲染风格：写实硬表面
- 原画还原度：正面严格还原，背面允许二次设计
- 可动与镜头要求：需要骨骼绑定与 15 秒电影感预演
- 轮廓确认依据：Blockout 四视图已确认肩宽与腿部比例
- 回退快照位置：snapshots/v01-blockout.blend
- 知识沉淀偏好：每阶段同步到个人知识地图
"""
        (docs / "brief.md").write_text(brief, encoding="utf-8")
        # Still blocked because speculations.md has placeholders and 待确认.
        self.run_cli("check", str(self.root), expected=1)

        resolved_spec = """# 重装机甲 · 原画设计推测清单

## SP-1 背面推进器
- 未知区域：原画仅见正面，背面未展示
- 推测方案：A 简洁装甲 / B 外露推进器
- 作者决定：采用方案 B 外露推进器
"""
        (docs / "speculations.md").write_text(resolved_spec, encoding="utf-8")
        out = self.run_cli("check", str(self.root))
        self.assertIn("已确认设计推测 1 项", out)

        # Duplicate speculation ID must be blocked.
        (docs / "speculations.md").write_text(resolved_spec + "\n" + resolved_spec.split("\n", 2)[2], encoding="utf-8")
        self.run_cli("check", str(self.root), expected=1)

        # Explicit multi-view declaration without SP items passes; mixing both fails.
        (docs / "speculations.md").write_text("无未定推测：已提供正面、侧面和背面三视图\n", encoding="utf-8")
        self.assertIn("已确认设计推测 0 项", self.run_cli("check", str(self.root)))
        (docs / "speculations.md").write_text(
            "无未定推测：已提供三视图\n\n## SP-1 残留\n- 未知区域：x\n- 推测方案：y\n- 作者决定：z\n",
            encoding="utf-8",
        )
        self.run_cli("check", str(self.root), expected=1)

    def test_refuses_symlink_write_through(self):
        target = self.root.parent / "outside"
        target.mkdir()
        link = self.root / "docs"
        install.link_skill(target, link)
        try:
            self.run_cli("init", str(self.root), "--title", "机甲", "--subject", "mecha", expected=1)
            self.assertEqual(list(target.iterdir()), [])
        finally:
            install.remove_target(link)
