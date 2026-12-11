"""把 z_SKILL 下的全部 skill 安装到各 Agent 的自动加载目录。

用法：
    python install.py --check                  # 看每个 skill 在每处的安装状态与是否已漂移
    python install.py --scope dsh              # 只装到 DSH（%DSH_HOME%/skills，默认 D:\\DSH\\data\\skills）
    python install.py --scope claude           # 只装到 Claude Code（~/.claude/skills）
    python install.py --scope all --force      # 两处都装，覆盖已漂移的副本

与各 skill 自带的 scripts/骨架/install_skill.py 的区别：
    那个只管自己一个 skill、只认 trae/claude/project；
    这个管 z_SKILL 下所有 skill，多了 dsh 目标，并做"源目录 vs 安装副本"的哈希比对。

约定：
    安装副本是**逐字节拷贝**，不是链接。改 skill 一律改 D:\\Z_SKILL 里的源，再跑一次本脚本，
    不要在安装目录里直接改 —— 那样下次安装会被覆盖，而且 --check 会先报出漂移。
"""

from __future__ import annotations

import argparse
import hashlib
import os
import shutil
import sys
from pathlib import Path

SKILL_ROOT = Path(__file__).resolve().parent
IGNORE = shutil.ignore_patterns("__pycache__", "*.pyc", ".DS_Store", "node_modules")


def scope_dir(scope: str) -> Path:
    """返回某个 scope 的 skills 根目录（其下每个 skill 一个子目录）。"""
    if scope == "dsh":
        home = os.environ.get("DSH_HOME") or r"D:\DSH\data"
        return Path(home) / "skills"
    if scope == "claude":
        return Path.home() / ".claude" / "skills"
    raise ValueError(f"未知 scope: {scope}")


def discover() -> list[Path]:
    """找出 z_SKILL 下所有含 SKILL.md 的目录（按 <分类>/<skill> 两层的约定）。"""
    found = []
    for md in sorted(SKILL_ROOT.rglob("SKILL.md")):
        if md.parent == SKILL_ROOT:
            continue
        found.append(md.parent)
    return found


def digest(root: Path) -> str:
    """整个目录的内容指纹：按相对路径排序后拼 路径+内容 再哈希。"""
    h = hashlib.sha256()
    for p in sorted(root.rglob("*")):
        if not p.is_file() or "__pycache__" in p.parts:
            continue
        h.update(p.relative_to(root).as_posix().encode())
        h.update(p.read_bytes())
    return h.hexdigest()


def status(src: Path, target: Path) -> str:
    if not target.exists():
        return "missing"
    if not (target / "SKILL.md").exists():
        return "broken"
    return "in-sync" if digest(src) == digest(target) else "drift"


def _is_linklike(p: Path) -> bool:
    """junction 和符号链接都算。Windows 上目录 junction 用 is_symlink() 不一定认，单独判 reparse point。"""
    if p.is_symlink():
        return True
    try:
        return bool(getattr(p.lstat(), "st_file_attributes", 0) & 0x400)  # FILE_ATTRIBUTE_REPARSE_POINT
    except OSError:
        return False


def remove_target(target: Path) -> None:
    """删旧副本。链接只拆链接本身，绝不跟进去删它指向的目录。"""
    if _is_linklike(target):
        # junction 要用 rmdir 拆；符号链接在 Windows 上 unlink 常报权限错，一并兜底。
        try:
            os.rmdir(target)
        except OSError:
            os.unlink(target)
        return
    shutil.rmtree(target)


def check(scopes: list[str]) -> int:
    skills = discover()
    print(f"源目录：{SKILL_ROOT}")
    print(f"共 {len(skills)} 个 skill\n")
    bad = 0
    for scope in scopes:
        root = scope_dir(scope)
        print(f"── {scope} → {root}")
        if not root.exists():
            print("   (目录不存在，尚未安装)\n")
            bad += len(skills)
            continue
        for s in skills:
            st = status(s, root / s.name)
            mark = {
                "in-sync": "✓ 一致",
                "drift": "≠ 已漂移",
                "missing": "· 未安装",
                "broken": "✗ 缺 SKILL.md",
            }[st]
            if st != "in-sync":
                bad += 1
            print(f"   {mark:<12} {s.name}")
        print()
    return 0 if bad == 0 else 1


def install(scopes: list[str], force: bool) -> int:
    skills = discover()
    failed = 0
    for scope in scopes:
        root = scope_dir(scope)
        root.mkdir(parents=True, exist_ok=True)
        print(f"── {scope} → {root}")
        for s in skills:
            target = root / s.name
            st = status(s, target)
            if st == "in-sync":
                print(f"   = 跳过（已一致）  {s.name}")
                continue
            if st == "drift" and not force:
                print(f"   ! 已漂移，未覆盖  {s.name}（确认覆盖加 --force）")
                failed += 1
                continue
            if target.exists() or _is_linklike(target):
                if _is_linklike(target):
                    print(f"   ~ 拆掉旧链接      {s.name} -> {os.readlink(target) if target.is_symlink() else '(junction)'}")
                remove_target(target)
            shutil.copytree(s, target, ignore=IGNORE)
            print(f"   + 已安装          {s.name}")
        print()
    return 0 if failed == 0 else 1


def main() -> None:
    ap = argparse.ArgumentParser(description="安装 z_SKILL 全部 skill 到 Agent 自动加载目录")
    ap.add_argument("--scope", choices=["dsh", "claude", "all"], default="all")
    ap.add_argument("--check", action="store_true", help="只查看状态，不写任何文件")
    ap.add_argument("--force", action="store_true", help="覆盖已漂移的安装副本")
    a = ap.parse_args()

    scopes = ["dsh", "claude"] if a.scope == "all" else [a.scope]
    sys.exit(check(scopes) if a.check else install(scopes, a.force))


if __name__ == "__main__":
    main()
