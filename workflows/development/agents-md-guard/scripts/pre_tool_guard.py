"""PreToolUse runtime guard (Claude Code compatible): read tool JSON on stdin, exit 2 to block."""
from __future__ import annotations

import json
import os
import re
import subprocess
import sys
from pathlib import Path

PROTECTED_BRANCH_PUSH = re.compile(
    r"\bgit\b.*\bpush\b.*(?:\s--force(?:-with-lease)?\b|\s-f\b|\borigin\s+(?:main|master)\b)",
    re.IGNORECASE,
)
NO_VERIFY = re.compile(r"\bgit\b.*\b(?:commit|push)\b.*\s--no-verify\b", re.IGNORECASE)
HOOK_PATH_RE = re.compile(r"(?:^|/)\.githooks(?:/|$)")
TEST_PATH_RE = re.compile(r"(?:^|/)tests/[^/]+\.py$")


def _exists_on_base(repo: Path, rel: str) -> bool:
    for ref in ("main", "master", "HEAD"):
        proc = subprocess.run(
            ["git", "-C", str(repo), "cat-file", "-e", f"{ref}:{rel}"],
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL,
            check=False,
        )
        if proc.returncode == 0:
            return True
    return False


def check_event(event: dict, project_dir: Path, *, allow_existing_test_edit: bool = False) -> str | None:
    tool_name = str(event.get("tool_name") or event.get("tool") or "")
    tool_input = event.get("tool_input") or {}
    if not isinstance(tool_input, dict):
        return None

    if tool_name in ("Bash", "run_command", "Shell"):
        cmd = str(tool_input.get("command") or tool_input.get("CommandLine") or "")
        if NO_VERIFY.search(cmd):
            return "Blocked: --no-verify bypasses repository commit/push hooks."
        if PROTECTED_BRANCH_PUSH.search(cmd):
            return "Blocked: force push or direct push to main/master requires explicit human override."
        return None

    if tool_name in ("Edit", "Write", "edit_file", "write_file"):
        raw_path = str(tool_input.get("file_path") or tool_input.get("Path") or "")
        if not raw_path:
            return None
        target = Path(raw_path)
        if not target.is_absolute():
            target = project_dir / target
        try:
            rel = target.resolve().relative_to(project_dir.resolve()).as_posix()
        except ValueError:
            return None
        if HOOK_PATH_RE.search(rel):
            return f"Blocked: {rel} modifies git hooks; apply hook changes manually with human approval."
        if (
            not allow_existing_test_edit
            and TEST_PATH_RE.search(rel)
            and (project_dir / ".git").exists()
            and _exists_on_base(project_dir, rel)
        ):
            return (
                f"Blocked: {rel} is an existing test on base branch. "
                "Add a new test file or set ALLOW_EXISTING_TEST_EDIT=1 after human approval."
            )
    return None


def main() -> int:
    raw = sys.stdin.read().strip()
    if not raw:
        return 0
    try:
        event = json.loads(raw)
    except json.JSONDecodeError as exc:
        print(f"[pre_tool_guard] invalid JSON input: {exc}", file=sys.stderr)
        return 1

    project_dir = Path(os.environ.get("CLAUDE_PROJECT_DIR") or Path.cwd()).resolve()
    allow_tests = os.environ.get("ALLOW_EXISTING_TEST_EDIT") == "1"
    reason = check_event(event, project_dir, allow_existing_test_edit=allow_tests)
    if reason:
        print(reason, file=sys.stderr)
        return 2
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
