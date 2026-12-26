"""把 z_SKILL 下的全部 skill 安装到各 Agent 的自动加载目录。

用法：
    python install.py --init                   # 克隆后先跑这个：启用 .githooks 提交门禁
    python install.py --check                  # 看每个 skill 在每处的安装状态与是否已漂移
    python install.py --scope dsh              # 只装到 DSH（$DSH_HOME/skills，自动探测）
    python install.py --scope claude           # 只装到 Claude Code（~/.claude/skills）
    python install.py --scope all --copy       # 不支持链接时显式安装独立副本
    python install.py --dest D:\\skills\\foo     # 装到任意目录，给不认识的 agent 用

与各 skill 自带的 scripts/骨架/install_skill.py 的区别：
    那个只管自己一个 skill、只认 trae/claude/project；
    这个管 z_SKILL 下所有 skill，多了 dsh / codex 目标、任意目录目标，并做哈希比对。

约定：
    默认逐技能链接到本仓库。客户端写入就是修改源文件，提交只在本仓库进行。
"""

from __future__ import annotations

import argparse
import hashlib
import os
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

from tools import catalog as registry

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
    try:
        found = sorted(registry.discover(SKILL_ROOT))
    except ValueError as exc:
        raise SystemExit(str(exc)) from exc
    if not found or len({s.name.casefold() for s in found}) != len(found):
        raise SystemExit('没有找到技能或存在重名技能，请检查源目录。')
    return found


def digest(root: Path) -> str:
    """整个目录的内容指纹：按相对路径排序后拼 路径+内容 再哈希。"""
    h = hashlib.sha256()
    for p in sorted(root.rglob("*")):
        rel = p.relative_to(root)
        if not p.is_file() or IGNORE(str(root), rel.parts):
            continue
        h.update(rel.as_posix().encode() + b'\0')
        h.update(hashlib.sha256(p.read_bytes()).digest())
    return h.hexdigest()


def status(src: Path, target: Path) -> str:
    if _is_linklike(target):
        try:
            return 'linked' if target.samefile(src) else 'foreign'
        except OSError:
            return 'foreign'
    if not target.exists():
        return "missing"
    if not (target / "SKILL.md").is_file():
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


def link_skill(src: Path, target: Path) -> None:
    if os.name == 'nt':
        # Environment values keep spaces and shell metacharacters out of the command.
        subprocess.run(['powershell.exe', '-NoProfile', '-NonInteractive', '-Command',
                        ("$ErrorActionPreference='Stop'; New-Item -ItemType Junction "
                         '-Path $env:Z_LINK -Target $env:Z_SRC | Out-Null')],
                       env={**os.environ, 'Z_LINK': str(target.absolute()), 'Z_SRC': str(src.resolve())},
                       check=True)
    else:
        target.symlink_to(src.resolve(), target_is_directory=True)


def same_tree(src: Path, target: Path) -> bool:
    # Migration must also preserve files normally ignored by copy mode.
    def inventory(folder):
        result = {}
        for entry in folder.iterdir():
            if _is_linklike(entry):
                raise OSError(f'存在嵌套链接，需人工确认：{entry}')
            result[entry.name] = inventory(entry) if entry.is_dir() else hashlib.sha256(entry.read_bytes()).digest()
        return result
    return inventory(src) == inventory(target)


def replace_skill(src: Path, target: Path, *, link=False, keep=False) -> None:
    with tempfile.TemporaryDirectory(dir=target.parent) as tmp:
        staged = Path(tmp) / 'new'
        if link:
            link_skill(src, staged)
        else:
            shutil.copytree(src, staged, ignore=IGNORE)
        if status(src, staged) != ('linked' if link else 'in-sync'):
            raise OSError('暂存入口校验失败')
        if not target.exists() and not _is_linklike(target):
            staged.rename(target)
            return
        # A failed rollback must leave the previous copy outside automatic cleanup.
        parent = target.parent.parent if keep else target.parent
        backup = Path(tempfile.mkdtemp(dir=parent, prefix='.z-skill-backup-')) / target.name
        try:
            target.rename(backup)
            try:
                if link and not keep and not same_tree(src, backup):
                    raise OSError('旧目录有额外内容，已停止迁移')
                staged.rename(target)
            except BaseException:
                backup.rename(target)
                raise
            if not keep:
                remove_target(backup)
        finally:
            if backup.exists() or _is_linklike(backup):
                print(f'旧副本保留在 {backup}', file=sys.stderr)
            else:
                backup.parent.rmdir()


def ensure_hooks() -> int:
    """让 core.hooksPath 指向 .githooks —— 这个设置**不会随 clone 带过来**，新机器上必须重新开一次。"""
    hooks = SKILL_ROOT / ".githooks" / "pre-commit"
    if not hooks.is_file() or not (SKILL_ROOT / '.git').exists():
        print('缺少 Git 仓库或提交钩子，无法初始化。')
        return 1
    try:
        if os.name == 'posix' and not os.access(hooks, os.X_OK):
            hooks.chmod(hooks.stat().st_mode | 0o100)
            if not os.access(hooks, os.X_OK):
                raise PermissionError(f'钩子不可执行：{hooks}')
        git = ['git', '-C', str(SKILL_ROOT), 'config', '--local']
        read = git + ['--get', 'core.hooksPath']
        cur = subprocess.run(read, stdout=subprocess.PIPE, text=True, check=False)
        if cur.returncode == 1:
            subprocess.run(git + ['core.hooksPath', '.githooks'], check=True)
            cur = subprocess.run(read, stdout=subprocess.PIPE, text=True, check=True)
        if cur.returncode or cur.stdout.strip() != '.githooks':
            print('无法确认门禁配置，未覆盖其他本地 hooksPath。')
            return 1
    except (OSError, subprocess.CalledProcessError) as exc:
        print(f'初始化失败：{exc}')
        return 1
    print('已核对 core.hooksPath=.githooks')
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


def install_protocol(workspace: str | None, check_only: bool = False, scopes=None) -> int:
    """把协议正文写进各目标文件。用标记块包裹，重复执行幂等，不动用户已有内容。"""
    if not PROTOCOL_SRC.exists():
        print(f"✗ 找不到协议源文件：{PROTOCOL_SRC}")
        return 1
    body = PROTOCOL_SRC.read_text(encoding="utf-8").strip()
    block = f"{MARK_BEGIN}\n{body}\n{MARK_END}"

    failed = 0
    for name, path in protocol_targets(workspace):
        if scopes is not None and name not in scopes:
            continue
        # Other clients can manage adjacent blocks with different line endings.
        original = path.read_bytes() if path.exists() else None
        existing = original.decode("utf-8") if original is not None else ""
        counts = existing.count(MARK_BEGIN), existing.count(MARK_END)
        if counts not in ((0, 0), (1, 1)) or existing.find(MARK_BEGIN) > existing.find(MARK_END):
            print(f'协议标记异常，保留原文件：{path}')
            failed += 1
            continue
        if MARK_BEGIN in existing and MARK_END in existing:
            head, rest = existing.split(MARK_BEGIN, 1)
            mid, tail = rest.split(MARK_END, 1)
            eol = "\r\n" if mid.startswith("\r\n") else "\n"
            new = head + block.replace("\n", eol) + tail
            same = new == existing
            state = "= 一致" if same else "≠ 已漂移"
        else:
            eol = "\r\n" if "\r\n" in existing else "\n"
            separator = ""
            if existing.strip("\ufeff \t\r\n"):
                # Add only the missing line breaks, preserving personal whitespace.
                end = existing.replace("\r\n", "\n")
                if not end.endswith("\n\n"):
                    separator = eol if end.endswith("\n") else eol * 2
            new = existing + separator + block.replace("\n", eol) + eol
            state = "· 未同步（追加）" if existing else "· 未安装"
        if state != "= 一致" and not check_only:
            if (path.read_bytes() if path.exists() else None) != original:
                print(f'同步前内容变化，保留原文件：{path}')
                failed += 1
                continue
            path.parent.mkdir(parents=True, exist_ok=True)
            encoded = new.encode("utf-8")
            path.write_bytes(encoded)
            state = '+ 已同步' if path.read_bytes() == encoded else '写入校验失败'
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
    ap.add_argument('--setup', action='store_true', help='安装并核对技能与适用的全局协议')
    ap.add_argument("--scope", choices=["dsh", "claude", "trae", "codex", "all", "auto"], default="auto")
    ap.add_argument("--dest", help="直接指定安装目录（其下每个 skill 一个子目录），用于其它 agent")
    ap.add_argument("--skill", help="仅安装或核对指定技能，按技能目录名精确匹配")
    ap.add_argument("--check", action="store_true", help="只查看状态，不写任何文件")
    ap.add_argument('--copy', action='store_true', help='改用独立副本，不共享写入')
    ap.add_argument('--backup-existing', action='store_true', help='迁移时在技能根目录外保留不同的旧副本')
    ap.add_argument("--force", action="store_true", help="仅复制模式可覆盖漂移副本，不覆盖其他链接")
    ap.add_argument("--init", action="store_true", help="只做仓库初始化：启用 .githooks 提交门禁")
    ap.add_argument("--protocol", action="store_true", help="只同步开场协议到各 harness 的全局指令文件")
    ap.add_argument("--workspace", help="额外把协议写进该目录的 AGENTS.md（DSH 按工作区加载指令文件）")
    ap.add_argument('--profile', help='按能力组合安装，包含依赖')
    ap.add_argument('--relink-from', type=Path, help='仅替换指向指定旧源的单个入口，保留旧链接')
    ap.add_argument('--list', action='store_true', help='查看分类、源路径和组合')
    ap.add_argument('--doctor', action='store_true', help='只读诊断连接器')
    ap.add_argument('--vault', type=Path, help='配合 --doctor 检查笔记库')
    a = ap.parse_args()
    if a.doctor:
        from tools import check_connectors
        return check_connectors.main(['--vault', str(a.vault)] if a.vault else [])
    if a.vault:
        ap.error('--vault 仅配合 --doctor 使用')
    if a.relink_from and (not a.skill or (not a.dest and a.scope in ('auto', 'all')) or
                          a.check or a.copy or a.backup_existing or a.list or a.force):
        ap.error('--relink-from 需要 --skill 和一个确定的 --scope 或 --dest，不能混用其他安装模式')
    if a.profile is not None and (a.skill is not None or a.init or a.setup or a.protocol or a.list):
        ap.error('--profile 不与 --skill、--init、--setup、--protocol、--list 合用')
    if a.list:
        data = registry.catalog(SKILL_ROOT)
        for src in discover():
            info = data["skills"].get(src.name, {})
            print(info.get('category', '未分类'), src.name, ' '.join(info.get('tags', [])), src.relative_to(SKILL_ROOT))
        for name, members in data["profiles"].items():
            print(name, ', '.join(members))
        return
    if a.skill is not None and (a.init or a.protocol or a.setup):
        ap.error('--skill 仅用于技能安装与检查，不能与 --init、--protocol 或 --setup 合用')
    if a.backup_existing and (a.copy or a.check or a.init or a.protocol):
        ap.error('--backup-existing 仅用于链接迁移')
    expected = 'in-sync' if a.copy else 'linked'

    if a.init:
        if a.check or a.setup or a.protocol:
            ap.error('--init 不能与其他操作组合')
        sys.exit(ensure_hooks())
    if a.setup and (a.protocol or a.dest or a.workspace):
        ap.error('--setup 仅支持按 scope 安装，工作区协议请单独指定')

    if a.protocol:
        sys.exit(install_protocol(a.workspace, check_only=a.check))

    catalog = discover()
    skills = [s for s in catalog if a.skill is None or s.name == a.skill]
    if a.profile is not None:
        try:
            skills = registry.select(registry.catalog(SKILL_ROOT), catalog, a.profile)
        except (ValueError, KeyError, OSError) as exc:
            ap.error(str(exc))
    if not skills:
        ap.error(f'找不到技能 {a.skill!r}，可选：' + ', '.join(s.name for s in catalog))

    if a.dest:
        targets = [("dest", Path(a.dest).expanduser())]
    else:
        if a.scope == "all":
            scopes = ['dsh', *SCOPE_DIRS]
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
        shared = Path.home() / '.agents' / 'skills'
        if (a.scope in ('auto', 'all') and any((shared / s.name).exists() for s in catalog)
                and all(root.resolve() != shared.resolve() for _, root in targets)):
            targets.append(('agents', shared))

    if a.setup and not a.check and (SKILL_ROOT / '.git').exists() and ensure_hooks():
        sys.exit(1)
    for _, root in targets:
        for src in catalog:
            if root.resolve().is_relative_to(src.resolve()):
                ap.error(f'目标位于技能源内：{root}')
            for skill in skills:
                if src.resolve().is_relative_to(root.resolve() / skill.name):
                    ap.error(f'目标与源目录重叠：{root / skill.name}')

    if a.check:
        bad = install_protocol(None, True, scopes) if a.setup else 0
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
                    'linked': '✓ 已链接' if not a.copy else '仍为链接',
                    'foreign': '其他或失效链接',
                    "in-sync": "✓ 一致" if a.copy else '独立副本',
                    "drift": "≠ 已漂移",
                    "missing": "· 未安装",
                    "broken": "✗ 缺 SKILL.md",
                }[st]
                if st != expected:
                    bad += 1
                print(f"   {mark:<12} {s.name}")
            print()
        sys.exit(0 if bad == 0 else 1)

    failed = 0
    for name, root in targets:
        root.mkdir(parents=True, exist_ok=True)
        print(f"── {name} → {root}")
        for s in skills:
            target = root / s.name
            st = status(s, target)
            if a.relink_from and st != expected:
                if not _is_linklike(target) or status(a.relink_from, target) != 'linked':
                    ap.error('旧链接目标不匹配，拒绝更改')
                replace_skill(s, target, link=True, keep=True)
                print(f'已切换并保留旧入口 {target}')
                continue
            if st == expected:
                print(f"   = 跳过（已一致）  {s.name}")
                continue
            if st in ('broken', 'foreign'):
                print(f'   ! 拒绝覆盖未知目录或文件：{target}')
                failed += 1
                continue
            if st == 'drift' and not (a.backup_existing or (a.copy and a.force)):
                print(f'   ! 已漂移，未覆盖 {target}，先核对差异')
                failed += 1
                continue
            try:
                keep = a.backup_existing and st in ('drift', 'in-sync') and not same_tree(s, target)
                replace_skill(s, target, link=not a.copy, keep=keep)
            except (OSError, subprocess.CalledProcessError) as exc:
                print(f'安装失败 {target}: {exc}', file=sys.stderr)
                failed += 1
                continue
            print(f"   + {'已复制' if a.copy else '已链接'} {s.name} → {s}")
        print()
    if a.setup and not failed:
        failed = install_protocol(None, scopes=scopes)
        failed += sum(status(s, root / s.name) != expected for _, root in targets for s in skills)
        if not failed:
            print('安装及校验完成')
    sys.exit(0 if failed == 0 else 1)


if __name__ == "__main__":
    main()
