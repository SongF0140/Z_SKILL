import unittest
from datetime import datetime, timezone

from evals.learning import report


class OutcomesTest(unittest.TestCase):
    def test_first_delayed_retest_and_pending(self):
        def event(day, level, name="a"):
            return {"type": "add", "concept": name, "level": level, "evidence": "fixture",
                    "time": f"2026-01-{day:02d}T00:00:00+00:00"}
        history = [event(1, 3), event(7, 4), event(8, 2), event(9, 4),
                   event(1, 4, "b"), event(1, 3, "c"), event(9, 3, "c"),
                   {"type": "add", "concept": "d"}]
        now = datetime(2026, 1, 15, tzinfo=timezone.utc)
        self.assertEqual(report([], now)["七天后首次复测独立率"], "暂无证据")
        out = report(history, now)
        self.assertEqual(out["到期未复测"], ["b"])
        self.assertEqual(out["七天后首次复测独立率"], "50.0%")
        self.assertEqual(out["待验证"], 1)
        self.assertEqual(out["最近可迁移或更高"], 2)
