#!/usr/bin/env python3
"""执行 AGENTS.md 约束清单，供 pre-commit / CI 使用。

清单格式见 assets/constraints.example.json。
- pattern 检查：在 include 范围内按正则扫描，命中即失败。
- command 检查：执行外部命令，非零退出即失败。
- block 失败返回 1；warn 只提示，不拦截。
"""

from __future__ import annotations

import argparse
import json
import os
import re
import shutil
import subprocess
from pathlib import Path
from typing import Any

MAX_MATCHES = 50
MAX_OUTPUT_LINES = 20
DEFAULT_TIMEOUT = 30


def load_manifest(path: Path) -> dict[str, Any]:
    try:
        raw = path.read_text(encoding="utf-8")
    except FileNotFoundError:
        raise SystemExit(f"[agents-md-guard] 清单不存在: {path}")
    try:
        data = json.loads(raw)
    except json.JSONDecodeError as exc:
        raise SystemExit(f"[agents-md-guard] 清单 JSON 无效: {exc}")
    if not isinstance(data, dict):
        raise SystemExit("[agents-md-guard] 清单根节点必须是对象")
    if data.get("version") != 1:
        raise SystemExit("[agents-md-guard] 清单 version 必须为 1")
    checks = data.get("checks")
    if not isinstance(checks, list) or not checks:
        raise SystemExit("[agents-md-guard] 清单 checks 必须是非空数组")
    return data


def staged_files(root: Path) -> list[str]:
    try:
        proc = subprocess.run(
            ["git", "diff", "--cached", "--name-only", "--diff-filter=ACMR"],
            cwd=root,
            capture_output=True,
            text=True,
            encoding="utf-8",
            errors="replace",
            check=False,
        )
    except FileNotFoundError:
        raise SystemExit("[agents-md-guard] 找不到 git 命令")
    if proc.returncode != 0:
        raise SystemExit("[agents-md-guard] 无法读取暂存文件，请在 Git 仓库内运行")
    return [
        line.strip().replace("\\", "/")
        for line in proc.stdout.splitlines()
        if line.strip()
    ]


def normalize_pattern(pattern: str) -> str:
    return pattern.replace("\\", "/")


def _glob_to_regex(pattern: str) -> re.Pattern[str]:
    norm = normalize_pattern(pattern)
    parts: list[str] = ["^"]
    idx = 0
    while idx < len(norm):
        if norm.startswith("**/", idx):
            parts.append("(?:.+/)?")
            idx += 3
        elif norm.startswith("**", idx):
            parts.append(".*")
            idx += 2
        elif norm[idx] == "*":
            parts.append("[^/]*")
            idx += 1
        elif norm[idx] == "?":
            parts.append("[^/]")
            idx += 1
        else:
            parts.append(re.escape(norm[idx]))
            idx += 1
    parts.append("$")
    return re.compile("".join(parts))


def matches_any(path: str, patterns: list[str]) -> bool:
    norm = normalize_pattern(path)
    return any(_glob_to_regex(item).match(norm) for item in patterns)


def should_run(check: dict[str, Any], staged: list[str]) -> bool:
    paths = check.get("paths") or []
    includes = check.get("include") or []
    if paths:
        prefixes = [normalize_pattern(item) for item in paths]
        return any(
            filename.startswith(prefix)
            for prefix in prefixes
            for filename in staged
        )
    if includes:
        return any(matches_any(filename, includes) for filename in staged)
    return True


def validate_check(check: Any, seen: set[str]) -> dict[str, Any]:
    if not isinstance(check, dict):
        raise SystemExit("[agents-md-guard] 检查项必须是对象")
    check_id = check.get("id")
    if not isinstance(check_id, str) or not check_id.strip():
        raise SystemExit("[agents-md-guard] 检查项缺少 id")
    if check_id in seen:
        raise SystemExit(f"[agents-md-guard] 检查 id 重复: {check_id}")
    seen.add(check_id)
    level = check.get("level", "block")
    if level not in ("block", "warn"):
        raise SystemExit(f"[agents-md-guard] {check_id} 的 level 必须是 block 或 warn")
    kind = check.get("type", "command")
    if kind not in ("pattern", "command"):
        raise SystemExit(f"[agents-md-guard] {check_id} 的 type 不支持: {kind}")
    return check


def run_pattern(check: dict[str, Any], root: Path) -> tuple[bool, str]:
    pattern = check.get("pattern")
    include = check.get("include")
    exclude = check.get("exclude") or []
    if not isinstance(pattern, str) or not pattern:
        return False, "pattern 必须是非空字符串"
    if not isinstance(include, list) or not include:
        return False, "pattern 检查必须提供 include 数组"
    try:
        regex = re.compile(pattern)
    except re.error as exc:
        return False, f"正则无效: {exc}"

    seen_files: set[str] = set()
    scanned = 0
    excluded = 0
    matches: list[str] = []
    for item in include:
        try:
            candidates = root.glob(normalize_pattern(item))
        except (OSError, ValueError) as exc:
            return False, f"include 无效: {item}: {exc}"
        for path in sorted(candidates):
            if not path.is_file():
                continue
            rel = path.relative_to(root).as_posix()
            if rel in seen_files:
                continue
            seen_files.add(rel)
            if matches_any(rel, exclude):
                excluded += 1
                continue
            scanned += 1
            try:
                text = path.read_text(encoding="utf-8", errors="replace")
            except OSError as exc:
                matches.append(f"{rel}: 读取失败: {exc}")
                if len(matches) >= MAX_MATCHES:
                    break
                continue
            for number, line in enumerate(text.splitlines(), 1):
                if regex.search(line):
                    matches.append(f"{rel}:{number}: {line.strip()[:200]}")
                    if len(matches) >= MAX_MATCHES:
                        break
            if len(matches) >= MAX_MATCHES:
                break
        if len(matches) >= MAX_MATCHES:
            break
    if matches:
        return False, "\n".join(matches)
    if scanned == 0 and not check.get("allow_empty", False):
        hint = f"（匹配 {len(seen_files)} 个，全被 exclude 排除）" if excluded else ""
        return (
            False,
            f'include 未扫描到任何文件{hint}（空真风险）；确认范围无误，如属预期请设 "allow_empty": true',
        )
    detail = f"已扫描 {scanned} 个文件，0 处命中"
    if excluded:
        detail += f"（排除 {excluded} 个）"
    return True, detail


def resolve_command(command: list[str]) -> list[str]:
    executable = shutil.which(command[0])
    if not executable:
        return command
    resolved = [executable, *command[1:]]
    if os.name == "nt" and executable.lower().endswith((".cmd", ".bat")):
        return [
            "cmd.exe",
            "/d",
            "/s",
            "/c",
            subprocess.list2cmdline(resolved),
        ]
    return resolved


def run_command(check: dict[str, Any], root: Path) -> tuple[bool, str]:
    command = check.get("command")
    if (
        not isinstance(command, list)
        or not command
        or not all(isinstance(part, str) for part in command)
    ):
        return False, "command 必须是非空字符串数组"
    timeout = check.get("timeout_seconds", DEFAULT_TIMEOUT)
    if not isinstance(timeout, (int, float)) or timeout <= 0:
        return False, "timeout_seconds 必须是正数"
    try:
        proc = subprocess.run(
            resolve_command(command),
            cwd=root,
            capture_output=True,
            text=True,
            encoding="utf-8",
            errors="replace",
            timeout=timeout,
            check=False,
        )
    except FileNotFoundError:
        return False, f"命令不存在: {command[0]}"
    except subprocess.TimeoutExpired:
        return False, f"超时 {timeout}s: {' '.join(command)}"
    output = "\n".join(
        part for part in (proc.stdout, proc.stderr) if part.strip()
    ).strip()
    return proc.returncode == 0, output


def execute(check: dict[str, Any], root: Path) -> tuple[bool, str]:
    kind = check.get("type", "command")
    if kind == "pattern":
        return run_pattern(check, root)
    return run_command(check, root)


def print_result(check: dict[str, Any], ok: bool, output: str) -> None:
    level = check.get("level", "block")
    if ok:
        status = "PASS"
    elif level == "warn":
        status = "WARN"
    else:
        status = "FAIL"
    print(f"[{status}] {check['id']} - {check.get('description', '')}")
    if output:
        lines = output.splitlines()
        if len(lines) > MAX_OUTPUT_LINES:
            lines = ["... 省略前文 ...", *lines[-MAX_OUTPUT_LINES:]]
        for line in lines:
            print(f"  {line}")
    if not ok:
        remediation = check.get("remediation")
        if remediation:
            print(f"  修复: {remediation}")


def main() -> int:
    parser = argparse.ArgumentParser(description="执行 AGENTS.md 约束清单")
    parser.add_argument("--root", default=".", help="仓库根目录")
    parser.add_argument(
        "--manifest",
        default=".agents-constraints.json",
        help="清单路径，默认仓库根 .agents-constraints.json",
    )
    parser.add_argument(
        "--staged",
        action="store_true",
        help="只运行暂存文件命中的检查，供 pre-commit 使用",
    )
    parser.add_argument(
        "--only",
        action="append",
        default=[],
        help="只运行指定 id，可重复",
    )
    parser.add_argument(
        "--list",
        action="store_true",
        help="只列出检查，不执行",
    )
    args = parser.parse_args()

    root = Path(args.root).resolve()
    manifest = Path(args.manifest)
    if not manifest.is_absolute():
        manifest = root / manifest
    data = load_manifest(manifest)

    seen: set[str] = set()
    checks = [validate_check(item, seen) for item in data["checks"]]

    if args.list:
        for check in checks:
            print(
                "\t".join(
                    [
                        check["id"],
                        str(check.get("level", "block")),
                        str(check.get("type", "command")),
                        str(check.get("description", "")),
                    ]
                )
            )
        return 0

    if args.only:
        missing = [item for item in args.only if item not in seen]
        if missing:
            raise SystemExit(
                f"[agents-md-guard] 未找到检查: {', '.join(missing)}"
            )
        selected = set(args.only)
        checks = [check for check in checks if check["id"] in selected]

    staged = staged_files(root) if args.staged else []
    if args.staged and not staged:
        print("[agents-md-guard] 没有暂存文件，跳过")
        return 0

    passed = 0
    failed: list[str] = []
    warned: list[str] = []
    skipped = 0

    for check in checks:
        if args.staged and not should_run(check, staged):
            skipped += 1
            continue
        print(f"[RUN ] {check['id']}")
        ok, output = execute(check, root)
        print_result(check, ok, output)
        if ok:
            passed += 1
        elif check.get("level", "block") == "warn":
            warned.append(check["id"])
        else:
            failed.append(check["id"])

    print(
        f"[agents-md-guard] 通过 {passed}，失败 {len(failed)}，"
        f"警告 {len(warned)}，跳过 {skipped}"
    )
    if failed:
        print(f"[agents-md-guard] 已拦截: {', '.join(failed)}")
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
