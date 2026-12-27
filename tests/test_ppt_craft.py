import contextlib
import importlib.util
import io
import json
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SCRIPT = ROOT / "deliverables/ppt-craft/scripts/ppt_kit.py"
EXAMPLE = ROOT / "deliverables/ppt-craft/assets/deck-example.json"


def load_kit():
    spec = importlib.util.spec_from_file_location("ppt_kit", SCRIPT)
    mod = importlib.util.module_from_spec(spec)
    sys.modules["ppt_kit"] = mod
    spec.loader.exec_module(mod)
    return mod


class PptCraftTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        try:
            cls.kit = load_kit()
        except ModuleNotFoundError as exc:
            raise unittest.SkipTest(f"可选依赖缺失：{exc}")

    def test_all_themes_meet_wcag_aa(self):
        for name, theme in self.kit.THEMES.items():
            pairs = (
                ("text", "bg"),
                ("text", "surface"),
                ("muted", "surface"),
                ("on_primary", "primary"),
                ("primary", "soft"),
                ("cover_text", "cover_bg"),
            )
            for fg, bg in pairs:
                ratio = self.kit.contrast_ratio(theme[fg], theme[bg])
                self.assertGreaterEqual(ratio, 4.5, f"{name} {fg}/{bg}={ratio:.2f}")

    def test_example_deck_passes_check(self):
        deck = json.loads(EXAMPLE.read_text(encoding="utf-8"))
        rep = self.kit.validate_deck(deck, EXAMPLE.parent, mode="final", strict=True)
        self.assertTrue(rep["ok"], rep["errors"])
        self.assertEqual(rep["slide_count"], 8)
        self.assertEqual(rep["placeholders"], 0)

    def test_gates_block_hallucination_emoji_and_missing_image(self):
        with tempfile.TemporaryDirectory() as tmp:
            tdir = Path(tmp)
            bad = {
                "title": "测试",
                "theme": "blueprint-blue",
                "audience": "测试者",
                "goal": "测试门禁",
                "demo": False,
                "slides": [
                    {
                        "layout": "native_chart",
                        "title": "🚀 无来源假图表",
                        "chart": {"type": "column", "categories": ["A"], "series": [{"name": "S", "values": [10]}]},
                    },
                    {
                        "layout": "asymmetric_focus",
                        "title": "引用不存在原图应当被拦截",
                        "subtitle": "副标题禁止图标 🔥",
                        "main": {"image": "assets/missing.png", "desc": "描述禁用 🎯"},
                        "side": {"points": ["要点禁用 ✅"]},
                    },
                ],
            }
            rep = self.kit.validate_deck(bad, tdir, mode="final", strict=True)
            self.assertFalse(rep["ok"])
            joined = "\n".join(rep["errors"])
            self.assertIn("Emoji", joined)
            self.assertIn("subtitle", joined)
            self.assertIn("desc", joined)
            self.assertIn("points[0]", joined)
            self.assertIn("source", joined)
            self.assertIn("不存在", joined)

    def test_monotony_and_placeholder_warnings(self):
        deck = {
            "title": "节奏测试",
            "theme": "editorial-light",
            "audience": "评委",
            "goal": "检查告警",
            "slides": [
                {"layout": "two_col_compare", "title": "第一页比较结论明确", "left": {"points": ["a"]}, "right": {"points": ["b"]}},
                {"layout": "two_col_compare", "title": "第二页比较结论明确", "left": {"points": ["a"]}, "right": {"points": ["b"]}},
                {"layout": "two_col_compare", "title": "第三页比较结论明确", "left": {"points": ["a"]}, "right": {"points": ["b"]}},
            ],
        }
        rep = self.kit.validate_deck(deck, ROOT, mode="final", strict=False)
        self.assertTrue(rep["ok"])
        self.assertTrue(any("连续 3 页" in w for w in rep["warnings"]))

    def test_init_build_audit_and_inspect(self):
        with tempfile.TemporaryDirectory() as tmp:
            tdir = Path(tmp)
            ws = tdir / "ws"
            with contextlib.redirect_stdout(io.StringIO()):
                rc = self.kit.cmd_init(self.kit.build_parser().parse_args(["init", str(ws), "--title", "示例"]))
                self.assertEqual(rc, 0)
                self.assertEqual(self.kit.cmd_init(self.kit.build_parser().parse_args(["init", str(ws), "--title", "示例"])), 1)

                out_draft = tdir / "draft"
                self.assertEqual(self.kit.cmd_build(self.kit.build_parser().parse_args(["build", str(EXAMPLE), "--out", str(out_draft), "--mode", "draft"])), 0)
                self.assertTrue((out_draft / "deck-draft.pptx").exists())
                self.assertTrue((out_draft / "preview-draft.html").exists())

                out_final = tdir / "final"
                self.assertEqual(self.kit.cmd_build(self.kit.build_parser().parse_args(["build", str(EXAMPLE), "--out", str(out_final), "--mode", "final", "--svg"])), 0)
            pptx = out_final / "deck.pptx"
            html_out = out_final / "preview.html"
            self.assertTrue(pptx.exists())
            self.assertTrue(html_out.exists())
            self.assertEqual(len(list((out_final / "svg").glob("*.svg"))), 8)
            self.assertNotIn("http://", html_out.read_text(encoding="utf-8"))
            self.assertNotIn("https://", html_out.read_text(encoding="utf-8"))

            stats = self.kit.audit_pptx(pptx)
            self.assertEqual(stats["slides"], 8)
            self.assertEqual(stats["out_of_bounds"], [])
            self.assertEqual(stats["native_charts"], 1)
            self.assertEqual(stats["native_tables"], 1)
            self.assertEqual(stats["slides_with_notes"], 8)
            self.assertGreaterEqual(stats["ea_font_coverage"], 0.99)

            with contextlib.redirect_stdout(io.StringIO()):
                self.assertEqual(self.kit.cmd_inspect_template(self.kit.build_parser().parse_args(["inspect-template", str(pptx)])), 0)


if __name__ == "__main__":
    unittest.main()
