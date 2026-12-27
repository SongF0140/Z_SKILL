import importlib.util
import json
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
SPEC = importlib.util.spec_from_file_location("learn", ROOT / "workflows/learning/knowledge-map/scripts/learn.py")
learn = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(learn)


class LearningTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.vault = Path(tmp.name).resolve()
        self.folder = learn.directory(self.vault, "光学")
        self.start = {"type": "start", "mode": "探索", "goal": "区分折射与反射"}
        self.item = {"type": "add", "concept": "折射", "parent": "", "note": "跨介质"}

    def test_load_legacy_and_grow(self):
        self.assertEqual(learn.load(self.folder)["events"], [])
        self.assertFalse(self.folder.exists())
        (self.folder / "图").mkdir(parents=True)
        old = self.folder / "图/方法.excalidraw"
        old.write_text('{"elements":[{"type":"text","text":"legacy"}]}')
        saved = old.read_bytes()
        self.assertIn(["legacy"], learn.existing(self.folder).values())
        learn.append(self.folder, self.start)
        learn.append(self.folder, self.item)
        graph = self.folder / learn.GRAPH
        before = json.loads(graph.read_bytes())["elements"]
        learn.append(self.folder, {**self.item, "concept": "折射率", "parent": "折射"})
        after = json.loads(graph.read_bytes())["elements"]
        self.assertEqual(before, after[:len(before)])
        self.assertEqual(len(after), len({item["id"] for item in after}))
        self.assertEqual(saved, old.read_bytes())
        self.assertIn("图/方法.excalidraw", (self.folder / learn.NOTE).read_text("utf8"))

    def test_evidence_and_resume(self):
        with self.assertRaises(ValueError):
            learn.append(self.folder, self.item)
        learn.append(self.folder, self.start)
        with self.assertRaises(ValueError):
            learn.append(self.folder, {**self.item, "level": 4})
        learn.append(self.folder, {**self.item, "level": 2, "evidence": "测试用例"})
        learn.append(self.folder, self.start)
        learn.append(self.folder, self.item)
        summary = learn.summarize(learn.load(self.folder)["events"])
        self.assertEqual(summary["折射"]["level"], 2)
        self.assertEqual(summary["折射"]["evidence"], "测试用例")

    def test_edited_file_and_traversal(self):
        for topic in ("..", "hi/x", "NUL", r"..\test", ""):
            with self.assertRaises(ValueError):
                learn.directory(self.vault, topic)
        learn.append(self.folder, self.start)
        graph = self.folder / learn.GRAPH
        graph.write_text("manual")
        with self.assertRaises(ValueError):
            learn.append(self.folder, self.item)
        self.assertEqual(graph.read_text(), "manual")
        self.assertEqual(len(learn.load(self.folder)["events"]), 1)

    def test_rollback(self):
        learn.append(self.folder, self.start)
        before = {f.name: f.read_bytes() for f in self.folder.iterdir()}
        original = learn.write_file

        def simulate(file, data):
            if file.name == learn.STATE:
                raise OSError("simulated")
            original(file, data)

        with patch.object(learn, "write_file", simulate), self.assertRaises(OSError):
            learn.append(self.folder, self.item)
        self.assertEqual(before, {f.name: f.read_bytes() for f in self.folder.iterdir()})
