"""Initialize a Logisim lab workspace and copy the report outline skeleton."""
from __future__ import annotations

import argparse
import shutil
from pathlib import Path


def main() -> int:
    parser = argparse.ArgumentParser(description="Initialize a Logisim lab directory and report skeleton.")
    parser.add_argument("name", help="Lab slug, e.g. lab1-数字逻辑")
    parser.add_argument("--dir", default=".", help="Parent directory (default: current directory)")
    args = parser.parse_args()

    skill_root = Path(__file__).resolve().parent.parent
    template = skill_root / "assets" / "lab-report-outline.md"

    base = Path(args.dir).resolve()
    lab_dir = base / args.name
    shot_dir = base / "报告" / "截图" / args.name
    src_dir = base / "报告" / "源稿"

    for d in (lab_dir, shot_dir, src_dir):
        d.mkdir(parents=True, exist_ok=True)

    dst_md = src_dir / f"{args.name}.md"
    if not dst_md.exists() and template.exists():
        shutil.copyfile(template, dst_md)
        print(f"Created outline: {dst_md}")
    else:
        print(f"Outline already exists (kept): {dst_md}")

    print(f"Lab dir:        {lab_dir}")
    print(f"Screenshot dir: {shot_dir}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
