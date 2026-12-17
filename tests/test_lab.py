import io
import tempfile
import unittest
from contextlib import redirect_stderr, redirect_stdout
from pathlib import Path
from unittest.mock import patch

from evals import lab


class LabTests(unittest.TestCase):
    def setUp(self):
        work = tempfile.TemporaryDirectory()
        self.addCleanup(work.cleanup)
        self.root = Path(work.name).resolve()
        results = patch.object(lab, "RESULTS", self.root / "results")
        results.start()
        self.addCleanup(results.stop)
        self.cli("init", "pilot", "--budget", "10 min")
        self.path = lab.folder("pilot")
        self.file = self.root / "run.txt"
        self.file.write_text("test output")
        self.args = ["record", "pilot", "E01-A-1", "--models", "local-test", "--build", "fixture",
                     "--first", "pass", "--final", "pass", "--audit", "pending", "--evidence", str(self.file),
                     "--usd", "2.5", "--minutes", "15", "--interruptions", "1"]

    def cli(self, *args, expected=0):
        out = io.StringIO()
        with redirect_stdout(out), redirect_stderr(out):
            status = lab.main(args)
        self.assertEqual(status, expected, out.getvalue())
        return out.getvalue()

    def test_matrix(self):
        ids = lab.matrix(42)
        self.assertEqual(len(set(ids)), 60)
        self.assertEqual(ids, lab.matrix(42))
        self.assertNotEqual(ids, lab.matrix(43))
        self.assertEqual(set(ids), {f"{c}-{g}-{i}" for c in lab.CASES for g in "ABCD" for i in range(1, 4)})
        self.assertIn("0/60", self.cli("report", "pilot"))
        self.cli("init", "pilot", "--budget", "new", expected=1)
        self.cli("report", "../pilot", expected=1)

    def test_integrity(self):
        self.cli(*self.args)
        self.cli(*self.args, expected=1)
        self.file.write_text("tampered")
        self.cli("report", "pilot", expected=1)
        self.file.write_text("test output")
        plan = self.path / "plan.json"
        plan.write_bytes(plan.read_bytes() + b"\n")
        self.cli("report", "pilot", expected=1)

    def test_invalid_record(self):
        for key, value in [("--usd", "NaN"), ("--minutes", "-1"), ("--models", " "), ("--interruptions", "-1")]:
            self.cli(*self.args, key, value, expected=1)
        self.file.write_text(" ")
        self.cli(*self.args, expected=1)
        self.assertEqual(lab.collect(self.path)[1], [])

    def test_audit_is_append_only(self):
        self.cli(*self.args)
        original = self.path / "E01-A-1.json"
        before = original.read_bytes()
        self.assertIn("|A|1|1|0|0|0.00|0.00|", self.cli("report", "pilot"))
        evidence = self.root / "review.txt"
        evidence.write_text("verified")
        args = ["audit", "pilot", "E01-A-1", "--audit", "clean", "--evidence", str(evidence)]
        self.cli(*args)
        self.cli(*args, expected=1)
        self.assertEqual(original.read_bytes(), before)
        self.assertIn("|A|1|0|0|0|100.00|100.00|1|15.00|2.50|0.00|4.00|", self.cli("report", "pilot"))
        evidence.write_text("changed")
        self.cli("report", "pilot", expected=1)

    def test_veto_and_misses(self):
        for num, outcome in enumerate(("clean", "veto", "miss"), 1):
            self.args[2] = f"E01-A-{num}"
            self.cli(*self.args, "--audit", outcome)
        self.assertIn("|A|3|0|0|1|33.33|33.33|3|45.00|7.50|66.67|1.33|", self.cli("report", "pilot"))
