import unittest
from pathlib import Path


class RoutingTest(unittest.TestCase):
    def test_sop_routes_and_boundaries(self):
        root = Path(__file__).resolve().parents[1] / "workflows/collaboration/orca-multi-model"
        self.assertIn("(references/omp.md)", (root / "SKILL.md").read_text("utf8"))
        guide = (root / "references/omp.md").read_text("utf8")
        for route in ("S0", "S1", "S2", "R", "F", "P"):
            self.assertIn(f"| {route} ", guide)
        for rule in ("独立 Claude CLI", "failed()", "blocker", "major", "不得自审", "不派工"):
            self.assertIn(rule, guide)
