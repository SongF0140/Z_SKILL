"""生成新项目的目录骨架（三服务 + 规格 + 决策日志）。

只补缺失目录与占位文件，不覆盖已有内容。

用法：
    python scripts/骨架/scaffold_project.py --dest D:\\projects\\demo --name demo
    python scripts/骨架/scaffold_project.py --dest . --check
"""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

DIRS = [
    "specs/requirements",
    "docs/decisions",
    "docs/审查记录",
    "docs/决策日志",
    "logs",
    ".trae/rules",
    "campus-overflow-ai/backend/app/core",
    "campus-overflow-ai/backend/app/modules",
    "campus-overflow-ai/backend/tests",
    "campus-overflow-ai/backend/alembic/versions",
    "campus-overflow-ai/backend/scripts",
    "campus-overflow-ai/frontend/src/app",
    "campus-overflow-ai/frontend/src/features",
    "campus-overflow-ai/frontend/src/components",
    "campus-overflow-ai/agent/src/orchestrator",
    "campus-overflow-ai/agent/src/agents",
    "campus-overflow-ai/agent/src/tools",
    "campus-overflow-ai/agent/src/loop",
    "campus-overflow-ai/agent/src/tasks",
    "campus-overflow-ai/agent/src/mcp",
    "campus-overflow-ai/agent/src/approvals",
    "campus-overflow-ai/agent/src/observability",
    "campus-overflow-ai/agent/tests",
    "campus-overflow-ai/deploy/nginx",
    "campus-overflow-ai/scripts",
    "campus-overflow-ai/tests",
]

DOCS = {
    "README.md": "# {name}\n\n一句话说明项目定位。\n",
    ".gitignore": (
        ".env\n"
        ".env.*\n"
        "!.env.example\n"
        "node_modules/\n"
        ".venv/\n"
        "__pycache__/\n"
        "*.py[cod]\n"
        "*.log\n"
        "dist/\n"
        ".next/\n"
        ".tmp/\n"
        "z_测试反馈/\n"
    ),
    "AGENTS.md": (
        "# AGENTS.md\n\n"
        "## 项目概述\n\n{name}\n\n"
        "## 工作流\n\n"
        "先读 docs/决策日志 最新一条，再决定需求对话、设计或实现。\n"
    ),
    "specs/constitution.md": "# 宪法\n\n长期原则，优先级最高。\n",
    "specs/spec.md": "# 需求（WHAT）\n\n用户故事与验收口径。\n",
    "specs/plan.md": "# 方案（HOW）\n\n技术选型、接口、数据、目录。\n",
    "specs/tasks.md": "# 任务\n\n原子任务、验收、证据链接。\n",
    "specs/status.md": "# 状态\n\n唯一进度源：阶段、完成、未完成、阻塞。\n",
    "specs/analyze.md": "# 一致性分析\n\nspec / plan / tasks 的一致性检查。\n",
    "docs/decisions/.gitkeep": "",
    "docs/审查记录/.gitkeep": "",
    "docs/决策日志/.gitkeep": "",
    "logs/日志规范.md": (
        "# 日志规范\n\n"
        "- 每次运行在 logs/<被测试功能>/ 下建子目录。\n"
        "- 日志文件命名 `YYYY-MM-DD-HHmm-<场景>.log`。\n"
        "- 每执行一条命令追加：命令 → 结果 → 小结分析（结论/证据/根因假设/下一步）。\n"
        "- 每个功能目录维护一份 `问题总结.md`，与 `.log` 同级。\n"
    ),
    "campus-overflow-ai/backend/alembic/versions/.gitkeep": "",
    "campus-overflow-ai/agent/tests/.gitkeep": "",
}


def target_root(dest: str) -> Path:
    return Path(dest).expanduser().resolve()


def missing_items(root: Path) -> list[Path]:
    items: list[Path] = []
    for name in DIRS:
        path = root / name
        if not path.is_dir():
            items.append(path)
    for relative in DOCS:
        path = root / relative
        if not path.exists():
            items.append(path)
    return items


def build(root: Path, name: str) -> int:
    created = 0
    for relative in DIRS:
        path = root / relative
        if not path.is_dir():
            path.mkdir(parents=True, exist_ok=True)
            created += 1
    for relative, content in DOCS.items():
        path = root / relative
        if not path.exists():
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_text(content.format(name=name), encoding="utf-8")
            print(f"[创建文件] {relative}")
            created += 1
    if created == 0:
        print("骨架已完整，无需创建。")
    else:
        print(f"[完成] 共创建 {created} 项，根目录：{root}")
    missing = missing_items(root)
    if missing:
        print("仍缺失：")
        for path in missing:
            print(f"  - {path.relative_to(root)}")
        return 1
    return 0


def check(root: Path) -> int:
    missing = missing_items(root)
    if not missing:
        print(f"骨架校验通过：{root}")
        return 0
    print(f"骨架缺失（{root}）：")
    for path in missing:
        print(f"  - {path.relative_to(root)}")
    return 1


def main() -> None:
    parser = argparse.ArgumentParser(description="生成新项目目录骨架")
    parser.add_argument("--dest", default=".", help="目标目录，默认当前目录")
    parser.add_argument("--name", default="", help="项目名，默认取目标目录名")
    parser.add_argument("--check", action="store_true", help="只校验，不创建")
    args = parser.parse_args()
    root = target_root(args.dest)
    name = args.name.strip() or root.name
    if args.check:
        sys.exit(check(root))
    root.mkdir(parents=True, exist_ok=True)
    sys.exit(build(root, name))


if __name__ == "__main__":
    main()
