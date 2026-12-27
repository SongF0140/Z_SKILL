import runpy
import shutil
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
GOOD = ROOT / "workflows/learning/good-learning"
LJG = runpy.run_path(str(GOOD / "scripts/ljg.py"))
MAP = runpy.run_path(str(ROOT / "workflows/learning/knowledge-map/scripts/learn.py"))


class FusionTests(unittest.TestCase):
    def test_methods(self):
        self.assertIn("5 项方法", LJG["load"]())
        for name in ("ljg-learn", "ljg-map", "ljg-teach", "ljg-read", "ljg-mechanism"):
            text = LJG["load"](name)
            self.assertIn("name: " + name, text)
            self.assertNotIn("~/Documents/notes", text)
            self.assertIn(name, (GOOD / "SKILL.md").read_text("utf8"))
        with tempfile.TemporaryDirectory() as tmp:
            base = Path(tmp) / "copy"
            shutil.copytree(GOOD / "ljg", base)
            (base / "ljg-read/method.md").write_text("changed")
            with self.assertRaises(ValueError):
                LJG["load"]("ljg-read", base)

    def test_relationships_update_without_mastery_or_relayout(self):
        with tempfile.TemporaryDirectory() as tmp:
            folder = MAP["directory"](Path(tmp).resolve(), "阅读")
            append = MAP["append"]
            append(folder, {"type": "start", "mode": "研究", "goal": "辨析因果"})
            edge = {"from": "甲", "to": "乙", "kind": "相关", "when": "同一组样本",
                    "status": "待证", "basis": "示例第一段"}
            with self.assertRaises(ValueError):
                append(folder, {"type": "relate", "edge": edge})
            for name in ("甲", "乙"):
                append(folder, {"type": "add", "concept": name, "parent": "", "note": "示例定义"})
            graph = (folder / MAP["GRAPH"]).read_bytes()
            for change in ({"status": "已证明"}, {"basis": " "}, {"to": "丙"}):
                with self.assertRaises(ValueError):
                    append(folder, {"type": "relate", "edge": {**edge, **change}})
            for status in ("待证", "原文"):
                append(folder, {"type": "relate", "edge": {**edge, "status": status}})
            events = MAP["load"](folder)["events"]
            self.assertEqual(len(events), 5)
            self.assertEqual(MAP["relations"](events), [{**edge, "status": "原文"}])
            self.assertEqual(MAP["summarize"](events)["甲"]["level"], 0)
            self.assertEqual(graph, (folder / MAP["GRAPH"]).read_bytes())
            note = (folder / MAP["NOTE"]).read_text("utf8")
            for expected in ("mermaid", "同一组样本", "示例第一段", "相关 · 原文"):
                self.assertIn(expected, note)
