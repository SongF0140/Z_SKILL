"""把 skill 安装到可自动加载的位置。

用法：
    python scripts/骨架/install_skill.py --check     # 查看安装状态
    python scripts/骨架/install_skill.py             # 安装到用户级 Trae（~/.trae-cn/skills）
    python scripts/骨架/install_skill.py --scope claude    # 安装到 Claude Code（~/.claude/skills）
    python scripts/骨架/install_skill.py --scope project   # 安装到当前目录所在仓库 .trae/skills
    python scripts/骨架/install_skill.py --force     # 覆盖已有安装
"""

from __future__ import annotations

import argparse
import shutil
import sys
from pathlib import Path

SKILL_ROOT = Path(__file__).resolve().parents[2]
SKILL_NAME = SKILL_ROOT.name


def target_dir(scope: str) -> Path:
    if scope == "project":
        # 用当前工作目录，不从 skill 自身位置按层级反推：
        # 那个深度会随 z_SKILL 搬家而变（2026-12-11 搬到 D:\Z_SKILL 后 parents[2] 直接算到了 D:\）。
        return Path.cwd() / ".trae" / "skills" / SKILL_NAME
    if scope == "claude":
        return Path.home() / ".claude" / "skills" / SKILL_NAME
    return Path.home() / ".trae-cn" / "skills" / SKILL_NAME


def check(scope: str) -> int:
    target = target_dir(scope)
    if not target.exists():
        print(f"[未安装] {target}")
        print("执行 python scripts/骨架/install_skill.py 进行安装。")
        return 1
    files = [p for p in target.rglob("*") if p.is_file()]
    if not (target / "SKILL.md").exists():
        print(f"[异常] {target} 缺少 SKILL.md")
        return 1
    print(f"[已安装] {target}（{len(files)} 个文件）")
    return 0


def install(scope: str, force: bool) -> int:
    target = target_dir(scope)
    if target.exists():
        if not force:
            print(f"[FAIL] 目标已存在：{target}")
            print("确认覆盖请加 --force。")
            return 1
        shutil.rmtree(target)
        print(f"[清理] {target}")
    target.parent.mkdir(parents=True, exist_ok=True)
    shutil.copytree(
        SKILL_ROOT,
        target,
        ignore=shutil.ignore_patterns("__pycache__", "*.pyc"),
    )
    print(f"[安装完成] {target}")
    if scope == "project":
        print("注意：仓库 .gitignore 若忽略 /.trae/，该安装只在本机生效。")
    return 0


def main() -> None:
    parser = argparse.ArgumentParser(description="安装 skill 到自动加载目录")
    parser.add_argument(
        "--scope",
        choices=["global", "claude", "project"],
        default="global",
        help="global 安装到 ~/.trae-cn/skills；claude 安装到 ~/.claude/skills；project 安装到仓库 .trae/skills",
    )
    parser.add_argument("--check", action="store_true", help="只查看安装状态")
    parser.add_argument("--force", action="store_true", help="覆盖已有安装")
    args = parser.parse_args()
    if args.check:
        sys.exit(check(args.scope))
    sys.exit(install(args.scope, args.force))


if __name__ == "__main__":
    main()
