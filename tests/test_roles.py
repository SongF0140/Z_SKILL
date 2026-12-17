import io
import tempfile
import unittest
from contextlib import redirect_stderr, redirect_stdout
from pathlib import Path
from unittest.mock import patch

from evals import lab, roles


class RoleTrials(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name).resolve()
        patcher = patch.object(lab, "RESULTS", self.root / "results")
        patcher.start()
        self.addCleanup(patcher.stop)
        self.source = self.root / "observations.txt"
        self.source.write_text("fixture", encoding="utf8")
        self.options = ("--budget", "10min", "--build", "v1", "--models", "x", "y")

    def cli(self, *args, code=0):
        out = io.StringIO()
        with redirect_stdout(out), redirect_stderr(out):
            self.assertEqual(roles.main(list(args)), code, out.getvalue())
        return out.getvalue()

    def record(self, slot, score, code=0):
        self.cli("record", "test", slot, "--minutes", "4", "--usd", "1",
                 "--score", score, "--evidence", str(self.source), code=code)

    def test_scoring_and_evidence(self):
        self.assertEqual(len(roles.JOBS), 7)
        self.cli("init", "test", "ui", *self.options)
        self.cli("init", "test", "ui", *self.options, code=1)
        self.record("B001", "111", code=1)
        self.record("B999", "1111", code=1)
        self.record("B001", "1111")
        self.record("B001", "1111", code=1)
        self.assertIn("保持盲态", self.cli("report", "test"))
        for slot in range(2, 7):
            self.record(f"B{slot:03}", "1111" if slot < 6 else "blocked")
        result = self.cli("report", "test")
        self.assertIn("8/12", result)
        self.assertIn("12/12", result)
        self.assertIn("阻塞 1", result)
        self.source.write_text("edited", encoding="utf8")
        self.cli("report", "test", code=1)

    def test_qa_misses_and_false_alarms(self):
        self.cli("init", "test", "qa", *self.options, "--truth", "1" * 20, code=1)
        self.cli("init", "test", "qa", *self.options, "--truth", "10" * 10)
        for slot in range(1, 7):
            self.record(f"B{slot:03}", "01" + "10" * 9)
        self.assertEqual(self.cli("report", "test").count("漏检% 10.00 误报% 10.00"), 2)
        plan = lab.folder("test") / "roles.json"
        with plan.open("a", encoding="utf8") as handle:
            handle.write(" ")
        self.cli("report", "test", code=1)
