"""Stop hook (Claude Code compatible): block stopping once on red checks, capped stderr."""
from __future__ import annotations

import json
import subprocess
import sys

MAX_ERROR_LINES = 15


def run_stop_check(event: dict, command: list[str], *, timeout: int = 120) -> tuple[int, str]:
    if event.get("stop_hook_active") is True:
        return 0, ""
    if not command:
        return 1, "missing check command after --"
    proc = subprocess.run(
        command,
        capture_output=True,
        text=True,
        encoding="utf-8",
        errors="replace",
        timeout=timeout,
        check=False,
    )
    if proc.returncode == 0:
        return 0, ""
    combined = "\n".join(part for part in (proc.stdout, proc.stderr) if part.strip()).splitlines()
    picked = [ln[:200] for ln in combined if any(k in ln for k in ("FAIL", "ERROR", "Error", "Traceback", "assert"))]
    snippet = picked[:MAX_ERROR_LINES] or [ln[:200] for ln in combined[-MAX_ERROR_LINES:]]
    msg = "Checks are failing. Fix the root cause (not existing tests). Summary:\n" + "\n".join(snippet)
    return 2, msg


def main(argv: list[str] | None = None) -> int:
    raw_argv = list(sys.argv[1:] if argv is None else argv)
    if "--" in raw_argv:
        idx = raw_argv.index("--")
        command = raw_argv[idx + 1 :]
    else:
        command = raw_argv

    raw = sys.stdin.read().strip()
    event = json.loads(raw) if raw else {}
    code, msg = run_stop_check(event, command)
    if msg:
        print(msg, file=sys.stderr)
    return code


if __name__ == "__main__":
    raise SystemExit(main())
