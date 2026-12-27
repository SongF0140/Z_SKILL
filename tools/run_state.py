"""External task state (decisions, rejected options, failure counts) and JSONL trace helper."""
from __future__ import annotations

import argparse
import json
import sys
from datetime import datetime, timezone
from pathlib import Path


def _now() -> str:
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


def load_state(path: Path) -> dict:
    return json.loads(path.read_text(encoding="utf-8"))


def save_state(path: Path, state: dict) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(state, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


def init_state(path: Path, goal: str, *, max_rounds: int = 5) -> dict:
    if path.exists():
        raise FileExistsError(f"state file already exists: {path}")
    state = {
        "goal": goal,
        "step": "init",
        "max_rounds": max_rounds,
        "decisions": [],
        "rejected": [],
        "failure_counts": [],
        "open_risks": [],
        "updated_at": _now(),
    }
    save_state(path, state)
    return state


def append_unique(path: Path, field: str, item: str) -> dict:
    state = load_state(path)
    bucket = state.setdefault(field, [])
    if item not in bucket:
        bucket.append(item)
    state["updated_at"] = _now()
    save_state(path, state)
    return state


def append_trace(trace_path: Path, *, step: str, passed: bool, summary: str, failures: int = 0) -> dict:
    trace_path.parent.mkdir(parents=True, exist_ok=True)
    record = {
        "ts": _now(),
        "step": step,
        "passed": passed,
        "failures": failures,
        "summary": summary[:240],
    }
    with trace_path.open("a", encoding="utf-8", newline="\n") as fh:
        fh.write(json.dumps(record, ensure_ascii=False) + "\n")
    return record


def exit_status(failure_counts: list[int], *, max_rounds: int = 5, stall_window: int = 2) -> str:
    if failure_counts and failure_counts[-1] == 0:
        return "SUCCESS"
    if len(failure_counts) >= stall_window + 1:
        tail = failure_counts[-(stall_window + 1) :]
        if all(tail[i] >= tail[i - 1] for i in range(1, len(tail))):
            return "STALL"
    if len(failure_counts) >= max_rounds:
        return "BUDGET"
    return "CONTINUE"


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(dest="cmd", required=True)

    p_init = sub.add_parser("init")
    p_init.add_argument("state")
    p_init.add_argument("--goal", required=True)
    p_init.add_argument("--max-rounds", type=int, default=5)

    p_dec = sub.add_parser("decision")
    p_dec.add_argument("state")
    p_dec.add_argument("text")

    p_rej = sub.add_parser("reject")
    p_rej.add_argument("state")
    p_rej.add_argument("text")

    p_tr = sub.add_parser("trace")
    p_tr.add_argument("state")
    p_tr.add_argument("--log", required=True)
    p_tr.add_argument("--step", required=True)
    p_tr.add_argument("--passed", action="store_true")
    p_tr.add_argument("--failures", type=int, default=0)
    p_tr.add_argument("--summary", required=True)

    p_chk = sub.add_parser("status")
    p_chk.add_argument("state")

    args = parser.parse_args(argv)
    path = Path(args.state)
    try:
        if args.cmd == "init":
            print(json.dumps(init_state(path, args.goal, max_rounds=args.max_rounds), ensure_ascii=False))
        elif args.cmd == "decision":
            print(json.dumps(append_unique(path, "decisions", args.text), ensure_ascii=False))
        elif args.cmd == "reject":
            print(json.dumps(append_unique(path, "rejected", args.text), ensure_ascii=False))
        elif args.cmd == "trace":
            rec = append_trace(Path(args.log), step=args.step, passed=args.passed, summary=args.summary, failures=args.failures)
            st = load_state(path)
            st["step"] = args.step
            st.setdefault("failure_counts", []).append(0 if args.passed else max(1, args.failures))
            st["updated_at"] = rec["ts"]
            save_state(path, st)
            verdict = exit_status(st["failure_counts"], max_rounds=st.get("max_rounds", 5))
            print(json.dumps({"verdict": verdict, "trace": rec}, ensure_ascii=False))
            return 0 if verdict in ("SUCCESS", "CONTINUE") else 2
        else:
            st = load_state(path)
            verdict = exit_status(st.get("failure_counts", []), max_rounds=st.get("max_rounds", 5))
            print(json.dumps({"verdict": verdict, "state": st}, ensure_ascii=False))
            return 0 if verdict in ("SUCCESS", "CONTINUE") else 2
    except (OSError, ValueError, FileExistsError) as exc:
        print(f"[run_state] {exc}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
