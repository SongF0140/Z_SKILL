"""Stage non-concurrent files and split interleaved evolution-log.md rows safely."""
from __future__ import annotations

import argparse
import subprocess
import sys
from pathlib import Path

LOG_NAME = "evolution-log.md"


def _git(repo: Path, *args: str, stdin: bytes | None = None) -> bytes:
    return subprocess.check_output(["git", "-C", str(repo), *args], input=stdin)


def _split_log_rows(
    head_lines: list[str],
    wt_lines: list[str],
    markers: tuple[str, ...],
) -> tuple[list[str], list[str]]:
    if wt_lines[: len(head_lines)] != head_lines:
        raise ValueError("working-tree evolution-log.md prefix differs from HEAD")
    added = wt_lines[len(head_lines) :]
    deferred = [ln for ln in added if any(m in ln for m in markers)]
    ours = [ln for ln in added if not any(m in ln for m in markers)]
    return ours, deferred


def stage_partial(
    repo: Path,
    files: list[str],
    markers: tuple[str, ...],
    *,
    apply: bool = False,
) -> dict[str, object]:
    for rel in files:
        if rel == LOG_NAME:
            raise ValueError(f"omit {LOG_NAME} from --files; it is handled via index blob")
        if not (repo / rel).is_file():
            raise FileNotFoundError(rel)

    head_lines = _git(repo, "show", f"HEAD:{LOG_NAME}").decode("utf-8").rstrip("\r\n").splitlines()
    wt_lines = (repo / LOG_NAME).read_text(encoding="utf-8").rstrip("\r\n").splitlines()
    ours, deferred = _split_log_rows(head_lines, wt_lines, markers)

    if apply:
        if files:
            _git(repo, "add", "--", *files)
        staged_log = "\n".join([*head_lines, *ours]) + "\n"
        oid = _git(repo, "hash-object", "-w", "--stdin", stdin=staged_log.encode("utf-8")).decode("ascii").strip()
        _git(repo, "update-index", "--cacheinfo", f"100644,{oid},{LOG_NAME}")

    return {"files": files, "staged_rows": len(ours), "deferred_rows": len(deferred), "applied": apply}


def reorder_log(
    repo: Path,
    markers: tuple[str, ...],
    *,
    apply: bool = False,
) -> dict[str, object]:
    head_lines = _git(repo, "show", f"HEAD:{LOG_NAME}").decode("utf-8").rstrip("\r\n").splitlines()
    wt_lines = (repo / LOG_NAME).read_text(encoding="utf-8").rstrip("\r\n").splitlines()
    head_set = set(head_lines)
    deferred = [ln for ln in wt_lines if ln not in head_set and any(m in ln for m in markers)]
    other = [ln for ln in wt_lines if ln not in head_set and not any(m in ln for m in markers)]
    if other:
        raise ValueError(f"unmatched non-HEAD lines would be moved: {other}")
    if apply:
        new_text = "\n".join([*head_lines, *deferred]) + "\n"
        (repo / LOG_NAME).write_bytes(new_text.encode("utf-8"))
    return {"head_rows": len(head_lines), "moved_to_tail": len(deferred), "applied": apply}


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(dest="cmd", required=True)

    p_stage = sub.add_parser("stage", help="Stage selected files and keep deferred log rows only in worktree")
    p_stage.add_argument("--repo", default=".")
    p_stage.add_argument("--files", nargs="+", required=True)
    p_stage.add_argument("--defer-marker", action="append", default=[])
    p_stage.add_argument("--apply", action="store_true")

    p_reorder = sub.add_parser("reorder-log", help="Move deferred worktree log rows after HEAD prefix")
    p_reorder.add_argument("--repo", default=".")
    p_reorder.add_argument("--defer-marker", action="append", required=True)
    p_reorder.add_argument("--apply", action="store_true")

    args = parser.parse_args(argv)
    repo = Path(args.repo).resolve()
    try:
        if args.cmd == "stage":
            result = stage_partial(repo, args.files, tuple(args.defer_marker), apply=args.apply)
        else:
            result = reorder_log(repo, tuple(args.defer_marker), apply=args.apply)
    except (OSError, subprocess.CalledProcessError, ValueError) as exc:
        print(f"[stage_safe] {exc}", file=sys.stderr)
        return 1

    print(result)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
