"""生成或校验 owner-engineering-playbook 骨架。

只补缺失目录与占位文件，不覆盖已有内容。

用法：
    python scripts/骨架/scaffold_skill.py                 # 建骨架
    python scripts/骨架/scaffold_skill.py --check         # 只校验
    python scripts/骨架/scaffold_skill.py --section 部署灰度   # 新建板块
"""

from __future__ import annotations

import argparse
import sys
from datetime import datetime
from pathlib import Path

SKILL_ROOT = Path(__file__).resolve().parents[2]

DIRS = [
    "references",
    "references/通用踩坑",
    "references/板块",
    "references/板块/验收整改",
    "scripts",
    "scripts/骨架",
    "scripts/日志",
    "scripts/压测",
    "scripts/冒烟",
    "scripts/检查",
    "assets",
]

DOCS = {
    "SKILL.md": (
        "---\n"
        "name: owner-engineering-playbook\n"
        "description: Owner's engineering judgment playbook. Use at session start or for acceptance remediation.\n"
        "---\n\n"
        "# 业主工程判断手册\n"
    ),
    "references/项目启动工作流.md": "# 项目启动工作流\n",
    "references/设计工作流.md": "# 设计工作流\n",
    "references/数据库设计规范.md": "# 数据库设计规范\n",
    "references/知识时效与检索.md": "# 知识时效与检索\n",
    "references/日志与问题定位.md": "# 日志与问题定位\n",
    "references/PR规范.md": "# PR 规范\n",
    "references/架构规范.md": "# 架构规范\n",
    "references/需求对话协议.md": "# 需求对话协议\n",
    "references/陌生领域方案协议.md": "# 陌生领域方案协议\n",
    "references/新功能流程.md": "# 新功能流程\n",
    "references/测试层面与方法.md": "# 测试层面与方法\n",
    "references/文档与忽略维护.md": "# 文档与忽略维护\n",
    "references/证据规范.md": "# 证据规范\n",
    "references/项目结构骨架.md": "# 项目结构骨架\n",
    "references/通用踩坑/压测与容量.md": "# 通用踩坑：压测与容量\n",
    "references/通用踩坑/数据库与事务.md": "# 通用踩坑：数据库与事务\n",
    "references/通用踩坑/前端与BFF.md": "# 通用踩坑：前端与 BFF\n",
    "references/通用踩坑/流程与工具.md": "# 通用踩坑：流程与工具\n",
    "references/通用踩坑/环境与数据.md": "# 通用踩坑：环境与数据\n",
    "references/板块/板块索引.md": "# 板块索引\n",
    "references/板块/验收整改/板块说明.md": "# 板块说明：验收整改\n",
    "references/板块/验收整改/任务食谱.md": "# 任务食谱（验收整改）\n",
    "assets/功能交付模板.md": "# 功能交付模板\n",
    "assets/功能交付示例.md": "# 功能交付示例\n",
    "assets/审查记录模板.md": "# 审查记录模板\n",
    "assets/方案评估模板.md": "# 方案评估模板\n",
    "assets/问题总结模板.md": "# 问题总结模板\n",
    "assets/ADR模板.md": "# ADR模板\n",
    "assets/PR描述模板.md": "# PR描述模板\n",
    "assets/决策日志模板.md": "# 决策日志模板\n",
}

SCRIPT_FILES = [
    "scripts/骨架/scaffold_skill.py",
    "scripts/骨架/scaffold_project.py",
    "scripts/骨架/install_skill.py",
    "scripts/日志/new_run_log.py",
    "scripts/压测/preflight-load-test.ps1",
    "scripts/检查/check-repo-hygiene.ps1",
    "scripts/检查/feature.py",
    "scripts/检查/check-review-record.ps1",
    "scripts/检查/check-evidence-freshness.ps1",
    "scripts/冒烟/smoke-backend.ps1",
    "scripts/冒烟/smoke-frontend.ps1",
    "scripts/冒烟/smoke-agent.ps1",
]

SECTION_TEMPLATE = """# 板块说明：{name}

## 目标

（这个板块解决哪类工程问题）

## 背景

（为什么单独建板块，通用内容为什么不够）

## 当前状态（{today}）

- 尚未填写。

## 入口

（板块内的任务食谱、脚本、证据路径）

## 维护规则

- 只放非通用内容；通用踩坑写入 references/通用踩坑/。
- 状态变化只改本节，不复制历史结论。
"""


def missing_items() -> list[Path]:
    items: list[Path] = []
    for name in DIRS:
        path = SKILL_ROOT / name
        if not path.is_dir():
            items.append(path)
    for relative in list(DOCS) + SCRIPT_FILES:
        path = SKILL_ROOT / relative
        if not path.exists():
            items.append(path)
    return items


def build() -> int:
    created = 0
    for name in DIRS:
        path = SKILL_ROOT / name
        if not path.is_dir():
            path.mkdir(parents=True, exist_ok=True)
            print(f"[创建目录] {name}")
            created += 1
    for relative, content in DOCS.items():
        path = SKILL_ROOT / relative
        if not path.exists():
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_text(content, encoding="utf-8")
            print(f"[创建文件] {relative}")
            created += 1
    if created == 0:
        print("骨架已完整，无需创建。")
    missing = missing_items()
    if missing:
        print("仍缺失：")
        for path in missing:
            print(f"  - {path.relative_to(SKILL_ROOT)}")
        return 1
    return 0


def check() -> int:
    missing = missing_items()
    if not missing:
        print("骨架校验通过。")
        return 0
    print("骨架缺失：")
    for path in missing:
        print(f"  - {path.relative_to(SKILL_ROOT)}")
    return 1


def new_section(name: str) -> int:
    name = name.strip()
    if not name:
        print("[FAIL] 板块名不能为空")
        return 1
    section_dir = SKILL_ROOT / "references" / "板块" / name
    if section_dir.exists():
        print(f"[FAIL] 板块已存在：{section_dir.relative_to(SKILL_ROOT)}")
        return 1
    section_dir.mkdir(parents=True)
    note = section_dir / "板块说明.md"
    note.write_text(
        SECTION_TEMPLATE.format(name=name, today=datetime.now().astimezone().date().isoformat()),
        encoding="utf-8",
    )
    print(f"[创建板块] references/板块/{name}")
    print("下一步：补板块说明，并在 references/板块/板块索引.md 登记。")
    return 0


def main() -> None:
    parser = argparse.ArgumentParser(description="生成或校验 skill 骨架")
    parser.add_argument("--check", action="store_true", help="只校验，不创建")
    parser.add_argument("--section", metavar="NAME", help="新建一个板块目录")
    args = parser.parse_args()
    if args.section:
        sys.exit(new_section(args.section))
    sys.exit(check() if args.check else build())


if __name__ == "__main__":
    main()
