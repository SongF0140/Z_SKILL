"""把 z_SKILL 下的全部 skill 安装到各 Agent 的自动加载目录。

用法：
    python install.py --init                   # 克隆后先跑这个：启用 .githooks 提交门禁
    python install.py --check                  # 看每个 skill 在每处的安装状态与是否已漂移
    python install.py --scope dsh              # 只装到 DSH（$DSH_HOME/skills，自动探测）
    python install.py --scope claude           # 只装到 Claude Code（~/.claude/skills）
    python install.py --scope all --force      # 全部装，覆盖已漂移的副本
    python install.py --dest D:\\skills\\foo     # 装到任意目录，给不认识的 agent 用

与各 skill 自带的 scripts/骨架/install_skill.py 的区别：
    那个只管自己一个 skill、只认 trae/claude/project；
    这个管 z_SKILL 下所有 skill，多了 dsh / codex 目标、任意目录目标，并做哈希比对。

约定：
    安装副本是**逐字节拷贝**，不是链接。改 skill 只改本仓库里的源，再跑一次本脚本；
    不要在安装目录里直接改 —— 那样下次安装会被覆盖，而且 --check 会先报出漂移。
"""

from __future__ import annotations

import argparse
import hashlib
import os
import shutil
import subprocess
import sys
from pathlib import Path

SKILL_ROOT = Path(__file__).resolve().parent
IGNORE = shutil.ignore_patterns("__pycache__", "*.pyc", ".DS_Store", "node_modules")


def _dsh_home() -> Path | None:
    """找 DSH 的数据目录。优先 DSH_HOME，其次探测几个常见位置；都找不到就返回 None。

    不再写死 D:\\DSH\\data —— 换台机器没有这个盘就装到空气里了。
    """
    env = os.environ.get("DSH_HOME")
    if env:
        return Path(env)
    for cand in (Path(r"D:\DSH\data"), Path.home() / ".dsh", Path.home() / ".deepseek-harness"):
        if (cand / "profiles").is_dir() or (cand / "skills").is_dir() or cand.is_dir():
            return cand
    return None


# 其它 agent 的 skills 目录（按需扩展；--dest 可以覆盖任何一套）
SCOPE_DIRS = {
    "claude": lambda: Path.home() / ".claude" / "skills",
    "trae": lambda: Path.home() / ".trae-cn" / "skills",
    "codex": lambda: Path.home() / ".codex" / "skills",
}


def scope_dir(scope: str) -> Path:
    """返回某个 scope 的 skills 根目录（其下每个 skill 一个子目录）。"""
    if scope == "dsh":
        home = _dsh_home()
        if home is None:
            raise SystemExit(
                "找不到 DSH 数据目录：请设置环境变量 DSH_HOME（例如 set DSH_HOME=D:\\DSH\\data），"
                "或用 --dest <目录> 直接指定安装位置。"
            )
        return home / "skills"
    fn = SCOPE_DIRS.get(scope)
    if fn is None:
        raise SystemExit(f"未知 scope: {scope}（可用：dsh / " + " / ".join(SCOPE_DIRS) + " / --dest）")
    return fn()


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


def ensure_hooks() -> int:
    """让 core.hooksPath 指向 .githooks —— 这个设置**不会随 clone 带过来**，新机器上必须重新开一次。"""
    hooks = SKILL_ROOT / ".githooks" / "pre-commit"
    if not hooks.exists():
        print("· 没有 .githooks/pre-commit，跳过门禁检查")
        return 0
    try:
        cur = subprocess.run(
            ["git", "-C", str(SKILL_ROOT), "config", "--get", "core.hooksPath"],
            capture_output=True, text=True,
        ).stdout.strip()
    except FileNotFoundError:
        print("· 找不到 git，跳过门禁检查")
        return 1
    if cur == ".githooks":
        print("✓ 提交门禁已启用（core.hooksPath=.githooks）")
        return 0
    subprocess.run(["git", "-C", str(SKILL_ROOT), "config", "core.hooksPath", ".githooks"], check=False)
    print("+ 已启用提交门禁：core.hooksPath=.githooks")
    return 0


PROTOCOL_SRC = SKILL_ROOT / "protocol" / "开场协议.md"
MARK_BEGIN = "<!-- z_SKILL:protocol:begin（由 D:\\Z_SKILL\\install.py --protocol 维护，勿手改本段） -->"
MARK_END = "<!-- z_SKILL:protocol:end -->"


def protocol_targets(workspace: str | None) -> list[tuple[str, Path]]:
    """协议要写进哪些全局指令文件。

    这三个是各 harness 每次会话自动注入的位置，和 skills 目录是两个概念：
    skills 是按需加载，指令文件是常驻。
    """
    out = [
        ("claude", Path.home() / ".claude" / "CLAUDE.md"),
        ("codex", Path.home() / ".codex" / "AGENTS.md"),
    ]
    if workspace:
        out.append(("dsh-workspace", Path(workspace).expanduser() / "AGENTS.md"))
    return out


def install_protocol(workspace: str | None, check_only: bool = False) -> int:
    """把协议正文写进各目标文件。用标记块包裹，重复执行幂等，不动用户已有内容。"""
    if not PROTOCOL_SRC.exists():
        print(f"✗ 找不到协议源文件：{PROTOCOL_SRC}")
        return 1
    body = PROTOCOL_SRC.read_text(encoding="utf-8").strip()
    block = f"{MARK_BEGIN}\n{body}\n{MARK_END}\n"

    failed = 0
    for name, path in protocol_targets(workspace):
        existing = path.read_text(encoding="utf-8") if path.exists() else ""
        if MARK_BEGIN in existing and MARK_END in existing:
            head, rest = existing.split(MARK_BEGIN, 1)
            mid, tail = rest.split(MARK_END, 1)
            same = (MARK_BEGIN + mid + MARK_END).strip() == block.strip()
            new = head + block + tail
            state = "= 一致" if same else "≠ 已漂移"
        elif existing.strip():
            # 已有内容但没有标记块：追加，不覆盖用户写的东西
            new = existing.rstrip() + "\n\n" + block
            state = "· 未同步（追加）"
        else:
            new = block
            state = "· 未安装"
        if state != "= 一致" and not check_only:
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_text(new, encoding="utf-8")
            state = state.replace("· 未安装", "+ 已安装").replace("· 未同步（追加）", "+ 已追加")
        print(f"   {state:<14} {name}: {path}")
        if not state.startswith(("=", "+")):
            failed += 1
    return 0 if failed == 0 else 1


def detect_scopes() -> list[str]:
    """探测本机装了哪些 harness，返回可用的 scope 列表。

    给"克隆下来直接丢给 agent 装"的场景用：agent 未必知道自己跑在哪个 harness 里，
    但目录和环境变量会说话。宁可多装一个，也别装错地方。
    """
    found: list[str] = []
    if _dsh_home() is not None:
        found.append("dsh")
    for scope, fn in SCOPE_DIRS.items():
        try:
            if fn().parent.exists():
                found.append(scope)
        except OSError:
            pass
    return found


def main() -> None:
    ap = argparse.ArgumentParser(description="安装 z_SKILL 全部 skill 到 Agent 自动加载目录")
    ap.add_argument("--scope", choices=["dsh", "claude", "trae", "codex", "all", "auto"], default="auto")
    ap.add_argument("--dest", help="直接指定安装目录（其下每个 skill 一个子目录），用于其它 agent")
    ap.add_argument("--check", action="store_true", help="只查看状态，不写任何文件")
    ap.add_argument("--force", action="store_true", help="覆盖已漂移的安装副本")
    ap.add_argument("--init", action="store_true", help="只做仓库初始化：启用 .githooks 提交门禁")
    ap.add_argument("--protocol", action="store_true", help="只同步开场协议到各 harness 的全局指令文件")
    ap.add_argument("--workspace", help="额外把协议写进该目录的 AGENTS.md（DSH 按工作区加载指令文件）")
    a = ap.parse_args()

    if a.init:
        sys.exit(ensure_hooks())

    if a.protocol:
        sys.exit(install_protocol(a.workspace, check_only=a.check))

    if a.dest:
        targets = [("dest", Path(a.dest).expanduser())]
    else:
        if a.scope == "all":
            scopes = ["dsh", "claude"]
        elif a.scope == "auto":
            scopes = detect_scopes()
            if not scopes:
                print("没探测到任何 agent 的 skills 目录。请显式指定：")
                print("  --scope dsh|claude|trae|codex   或   --dest <目录>")
                sys.exit(2)
            print(f"探测到：{', '.join(scopes)}\n")
        else:
            scopes = [a.scope]
        targets = [(s, scope_dir(s)) for s in scopes]

    ensure_hooks()

    if a.check:
        bad = 0
        skills = discover()
        print(f"\n源目录：{SKILL_ROOT}\n共 {len(skills)} 个 skill\n")
        for name, root in targets:
            print(f"── {name} → {root}")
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
        sys.exit(0 if bad == 0 else 1)

    failed = 0
    skills = discover()
    for name, root in targets:
        root.mkdir(parents=True, exist_ok=True)
        print(f"── {name} → {root}")
        for s in skills:
            target = root / s.name
            st = status(s, target)
            if st == "in-sync":
                print(f"   = 跳过（已一致）  {s.name}")
                continue
            if st == "drift" and not a.force:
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
    sys.exit(0 if failed == 0 else 1)


if __name__ == "__main__":
    main()
