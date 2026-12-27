"""Read-only learner outcomes. Never mix them with model trials."""
import argparse
import json
import runpy
from datetime import datetime, timedelta
from pathlib import Path

MAP = runpy.run_path(str(Path(__file__).resolve().parents[1] / "workflows/learning/knowledge-map/scripts/learn.py"))


def report(events, now):
    timeline = {}
    for item in events:
        if item["type"] != "add":
            continue
        attempts = timeline.setdefault(item["concept"], [])
        if item.get("evidence", "").strip() and "level" in item:
            attempts.append((datetime.fromisoformat(item["time"]), item["level"]))
    totals = {"知识点": len(timeline), "待验证": 0, "最近独立完成或更高": 0,
              "最近可迁移或更高": 0, "到期未复测": [], "已复测": 0, "复测独立完成": 0}
    for name, attempts in timeline.items():
        if not attempts or attempts[-1][1] == 0:
            totals["待验证"] += 1
        if not attempts:
            continue
        totals["最近独立完成或更高"] += attempts[-1][1] >= 3
        totals["最近可迁移或更高"] += attempts[-1][1] >= 4
        first = next((t for t, level in attempts if level >= 3), None)
        if first is None:
            continue
        due = first + timedelta(days=7)
        retest = next((level for t, level in attempts if t >= due), None)
        if retest is not None:
            totals["已复测"] += 1
            totals["复测独立完成"] += retest >= 3
        elif now >= due:
            totals["到期未复测"].append(name)
    count = totals["已复测"]
    totals["七天后首次复测独立率"] = f"{totals['复测独立完成'] / count:.1%}" if count else "暂无证据"
    return totals


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("topic")
    parser.add_argument("--vault")
    args = parser.parse_args()
    try:
        folder = MAP["directory"](MAP["locate"](args.vault), args.topic)
        events = MAP["load"](folder)["events"]
        print(json.dumps(report(events, datetime.now().astimezone()), ensure_ascii=False, indent=2))
    except (OSError, KeyError, ValueError) as exc:
        parser.error(str(exc))
