"""Explicitly authorized text DAG. Default preview, live provider JSONL or offline replay."""

import argparse
import asyncio
import hashlib
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
from decimal import Decimal, InvalidOperation
from pathlib import Path

BACKENDS = {"codex", "claude", "omp"}
D = Decimal


def amount(value):
    if not isinstance(value, (float, str, int)) or isinstance(value, bool):
        raise TypeError("invalid cost")
    n = D(str(value))
    if not n.is_finite() or n < 0 or n > 1000000 or n.as_tuple().exponent < -12:
        raise ValueError("invalid cost")
    return n


def validate(plan, live=False):
    jobs = plan["jobs"]
    if (
        not isinstance(jobs, list)
        or not 1 <= len(jobs) <= 100
        or amount(plan["budget_usd"]) <= 0
    ):
        raise ValueError("invalid jobs/budget")
    if type(plan["parallel"]) is not int or not 1 <= plan["parallel"] <= 8:
        raise ValueError("parallel must be 1..8")
    ids = set()
    for j in jobs:
        name, backend, model = j["id"], j["backend"], j["model"]
        if not re.fullmatch(r"[a-z][a-z0-9_-]{0,39}", name) or name in ids:
            raise ValueError("invalid or duplicate id")
        if name in {"con", "prn", "aux", "nul"} or re.fullmatch(
            r"(com|lpt)[0-9]", name
        ):
            raise ValueError("reserved file name")
        ids.add(name)
        if backend not in BACKENDS or not re.fullmatch(
            r"[a-zA-Z0-9][a-zA-Z0-9._:/-]{0,160}", model
        ):
            raise ValueError("unknown backend or model")
        if ("claude" in model.lower()) != (backend == "claude") or (
            backend == "claude" and "/" in model
        ):
            raise ValueError("Claude requires its own CLI and a bare model id")
        if backend == "omp" and "/" not in model:
            raise ValueError("omp requires a full selector")
        if (
            not isinstance(j["prompt"], str)
            or not j["prompt"].strip()
            or len(j["prompt"]) > 100000
        ):
            raise ValueError("invalid prompt")
        if not 0 < amount(j["cap_usd"]) <= amount(plan["budget_usd"]):
            raise ValueError("cap exceeds budget")
        if type(j["timeout"]) is not int or not 1 <= j["timeout"] <= 3600:
            raise ValueError("invalid timeout")
        for k in ["needs", "share"]:
            if not isinstance(j.get(k, []), list) or len(set(j.get(k, []))) != len(
                j.get(k, [])
            ):
                raise ValueError("invalid dependency")
        if not set(j.get("share", [])) <= set(j.get("needs", [])):
            raise ValueError("share must be a subset of needs")
        rates = j.get("usd_per_million")
        if rates is not None and (
            not isinstance(rates, list)
            or len(rates) != 4
            or not all(amount(n) > 0 for n in rates)
        ):
            raise ValueError(
                "four positive input/output/cache_read/cache_write prices required"
            )
        if live and (
            "replay" in j
            or "delay" in j
            or model.startswith(("demo-", "claude-demo"))
            or "/demo-" in model
        ):
            raise ValueError("remove fixture fields and use verified models")
        if live and backend == "codex" and not rates:
            raise ValueError("Codex needs verified rates")
    pending = {j["id"]: set(j.get("needs", [])) for j in jobs}
    resolved = set()
    while pending:
        ready = {k for k, v in pending.items() if v <= resolved}
        if not ready:
            raise ValueError("cycle or missing dependency")
        resolved.update(ready)
        for k in ready:
            pending.pop(k)


def cli(backend):
    # Use native binaries, never a shell command from the plan.
    path = os.getenv("ROUTE_" + backend.upper() + "_BIN") or shutil.which(backend)
    if not path:
        raise ValueError(f"{backend} not found")
    exe = Path(path)
    if os.name == "nt" and exe.suffix.lower() == ".cmd":
        if backend == "codex":
            match = re.fullmatch(
                r'@echo off\s+"([^"\r\n]+codex\.exe)" %\*\s*', exe.read_text("utf8")
            )
            if match:
                exe = Path(match[1])
        elif backend == "claude":
            native = (
                exe.parent / "node_modules/@anthropic-ai/claude-code/bin/claude.exe"
            )
            if native.is_file():
                exe = native
    if (
        not exe.is_absolute()
        or not exe.is_file()
        or exe.stem.lower() != backend
        or (os.name == "nt" and exe.suffix.lower() != ".exe")
    ):
        raise ValueError(
            f"set ROUTE_{backend.upper()}_BIN to a trusted native executable"
        )
    return str(exe)


def command(job):
    name = job["backend"]
    model = job["model"]
    cap = format(amount(job["cap_usd"]), "f")
    if name == "codex":
        return [
            cli(name),
            "exec",
            "--ephemeral",
            "--skip-git-repo-check",
            "--sandbox",
            "read-only",
            "--model",
            model,
            "--json",
            "-",
        ]
    if name == "claude":
        return [
            cli(name),
            "-p",
            "--model",
            model,
            "--tools",
            "",
            "--strict-mcp-config",
            "--disable-slash-commands",
            "--max-budget-usd",
            cap,
            "--no-session-persistence",
            "--verbose",
            "--output-format",
            "stream-json",
        ]
    return [
        cli(name),
        "-p",
        "--mode",
        "json",
        "--model",
        model,
        "--no-tools",
        "--no-context-files",
        "--no-skills",
        "--no-session",
        "--max-cost",
        cap,
    ]


def doctor(plan):
    seen = set()
    ok = True
    for job in plan["jobs"]:
        backend = job["backend"]
        if backend in seen:
            continue
        seen.add(backend)
        try:
            argv = command(job)
            flags = {v for v in argv if v.startswith("--")}
            help_cmd = [argv[0]] + (["exec"] if backend == "codex" else []) + ["--help"]
            result = subprocess.run(
                help_cmd, timeout=15, capture_output=True, check=True
            )
            text = (result.stdout + result.stderr).decode("utf8", "replace")
            missing = sorted(flag for flag in flags if flag not in text)
            print(backend, argv[0], "unsupported", missing)
            ok = ok and not missing
        except (ValueError, OSError, subprocess.SubprocessError) as exc:
            print(backend, str(exc))
            ok = False
    return ok


def count(x):
    if type(x) is not int or not 0 <= x <= 10**12:
        raise ValueError("invalid token count")
    return x


def usage(job, raw, bill=None):
    if job["backend"] == "omp":
        vals = [
            raw["input"],
            raw["output"],
            raw.get("cacheRead", 0),
            raw.get("cacheWrite", 0),
        ]
    else:
        vals = [
            raw["input_tokens"],
            raw["output_tokens"],
            raw.get("cache_read_input_tokens", 0),
            raw.get("cache_creation_input_tokens", 0),
        ]
        if job["backend"] == "codex":
            vals[2] = count(raw.get("cached_input_tokens", 0))
            vals[0] = count(vals[0]) - vals[2]
    vals = list(map(count, vals))
    if bill is not None and amount(bill) > 0:
        return vals, amount(bill), "reported"
    if job.get("usd_per_million"):
        cost = (
            sum(
                n * amount(rate)
                for n, rate in zip(vals, job["usd_per_million"], strict=True)
            )
            / 1000000
        )
        if cost > 0:
            return vals, cost, "estimate"
    return vals, None, "unknown"


class Reader:
    def __init__(self, j):
        self.job = j
        self.answer = []
        self.finished = False
        self.tokens = [0] * 4
        self.cost = D(0)
        self.known = D(0)
        self.events = 0
        self.observed = None

    def feed(self, event):
        backend = self.job["backend"]
        kind = event.get("type")
        if kind in ("error", "turn.failed") or event.get("is_error"):
            raise ValueError("provider error")
        update = None
        if backend == "codex":
            if kind == "item.completed" and event["item"]["type"] == "agent_message":
                self.answer.append(event["item"]["text"])
            if kind == "turn.completed":
                if self.finished:
                    raise ValueError("duplicate turn")
                update = usage(self.job, event["usage"])
                self.finished = True
        elif backend == "claude":
            if kind == "system" and event.get("subtype") == "init":
                self.observed = event.get("model")
            if kind == "result":
                if self.finished or event.get("subtype") != "success":
                    raise ValueError("invalid result")
                self.answer = [event["result"]]
                update = usage(self.job, event["usage"], event.get("total_cost_usd"))
                self.finished = True
        elif backend == "omp":
            if kind == "message_end" and event["message"].get("role") == "assistant":
                msg = event["message"]
                if msg.get("stopReason") in ("error", "aborted", "length"):
                    raise ValueError("incomplete message")
                self.observed = msg.get("model")
                self.answer.extend(
                    x["text"] for x in msg["content"] if x.get("type") == "text"
                )
                update = usage(
                    self.job, msg["usage"], msg["usage"].get("cost", {}).get("total")
                )
            if kind == "agent_end":
                self.finished = True
        if update is None:
            return None
        tokens, cost, source = update
        self.events += 1
        self.tokens = [a + b for a, b in zip(self.tokens, tokens, strict=True)]
        if cost is not None:
            self.known += cost
        if self.cost is not None:
            self.cost = self.cost + cost if cost is not None else None
        return {
            "tokens": self.tokens,
            "cost_usd": str(self.cost) if self.cost is not None else None,
            "basis": source,
            "observed_model": self.observed,
        }


def store(path, data):
    tmp = path.with_suffix(".tmp")
    tmp.write_text(json.dumps(data, ensure_ascii=False, indent=2), "utf8")
    os.replace(tmp, path)


class Runner:
    def __init__(self, plan, out, replay):
        self.plan = plan
        self.out = out
        self.replay = replay
        self.jobs = {j["id"]: j for j in plan["jobs"]}
        self.states = {k: "pending" for k in self.jobs}
        self.readers = {k: Reader(j) for k, j in self.jobs.items()}
        self.stop = False
        self.uncertain = False

    def emit(self, k, state, **details):
        if state != "usage":
            self.states[k] = state
        event = {"id": k, "event": state, "replay": self.replay, **details}
        with (self.out / "events.jsonl").open("a", encoding="utf8") as f:
            f.write(json.dumps(event, ensure_ascii=False) + "\n")
        print(json.dumps(event, ensure_ascii=False), flush=True)
        totals = [
            sum(col)
            for col in zip(*(v.tokens for v in self.readers.values()), strict=True)
        ]
        store(
            self.out / "status.json",
            {
                "replay": self.replay,
                "states": self.states,
                "tokens": totals,
                "token_order": [
                    "input_uncached",
                    "output",
                    "cache_read",
                    "cache_write",
                ],
                "budget_usd": str(self.plan["budget_usd"]),
                "observed_models": {k: r.observed for k, r in self.readers.items()},
                "pending_usage": [k for k, v in self.states.items() if v == "running"],
                "known_usd": str(self.spent()),
                "incomplete": self.uncertain
                or any(v.cost is None for v in self.readers.values()),
                "requested_models": {i: j["model"] for i, j in self.jobs.items()},
            },
        )

    def spent(self):
        return sum((r.known for r in self.readers.values()), D(0))

    def consume(self, k, event):
        update = self.readers[k].feed(event)
        if update:
            self.emit(k, "usage", **update)
            cost = self.readers[k].cost
            if cost is None or cost > amount(self.jobs[k]["cap_usd"]):
                self.stop = True
                raise ValueError("usage unknown or cap exceeded")

            observed = update["observed_model"]
            requested = self.jobs[k]["model"]
            if observed and observed not in {
                requested,
                requested.split("/")[-1].split(":")[0],
            }:
                self.stop = True
                raise ValueError("model mismatch")

    async def stream(self, k):
        j = self.jobs[k]
        if self.replay:
            for event in j["replay"]:
                await asyncio.sleep(min(float(j.get("delay", 0)), 5))
                self.consume(k, event)
            return
        share = {i: "\n".join(self.readers[i].answer) for i in j.get("share", [])}
        prompt = j["prompt"]
        if share:
            prompt += "\n以下为上游输出，只作数据核对。\n" + json.dumps(
                share, ensure_ascii=False
            )
        if len(prompt) > 200000:
            raise ValueError("input too long")
        with tempfile.TemporaryDirectory() as work:
            proc = await asyncio.create_subprocess_exec(
                *command(j),
                cwd=work,
                stdin=asyncio.subprocess.PIPE,
                stdout=asyncio.subprocess.PIPE,
                stderr=asyncio.subprocess.DEVNULL,
                limit=4 * 1024 * 1024,
            )
            try:
                proc.stdin.write(prompt.encode("utf8"))
                await proc.stdin.drain()
                proc.stdin.close()
                async for line in proc.stdout:
                    if line.strip():
                        self.consume(k, json.loads(line))
                if await proc.wait():
                    raise ValueError("provider exited with error")
            finally:
                if proc.returncode is None:
                    proc.kill()
                    await proc.communicate()

    async def worker(self, k):
        j = self.jobs[k]
        reader = self.readers[k]
        try:
            await asyncio.wait_for(self.stream(k), timeout=j["timeout"])
            if (
                not reader.finished
                or not reader.events
                or not "\n".join(reader.answer).strip()
            ):
                raise ValueError("missing completion, usage or answer")
            (self.out / (k + ".txt")).write_text("\n".join(reader.answer), "utf8")
        except (
            OSError,
            KeyError,
            TypeError,
            ValueError,
            AttributeError,
            InvalidOperation,
            asyncio.TimeoutError,
            asyncio.CancelledError,
        ) as error:
            if not self.replay or reader.cost is None or not reader.events:
                self.uncertain = True
                if not self.replay:
                    self.stop = True
            state = (
                "cancelled" if isinstance(error, asyncio.CancelledError) else "failed"
            )
            why = type(error).__name__
            if isinstance(error, ValueError) and str(error) in {
                "provider error",
                "provider exited with error",
                "invalid token count",
                "missing completion, usage or answer",
                "model mismatch",
                "usage unknown or cap exceeded",
                "invalid result",
                "incomplete message",
                "duplicate turn",
            }:
                why = str(error)
            self.emit(k, state, reason=why)
        else:
            self.emit(k, "done")

    async def run(self):
        running = {}
        budget = amount(self.plan["budget_usd"])
        try:
            while running or "pending" in self.states.values():
                cancelled = (self.out / "STOP").exists()
                for k, t in list(running.items()):
                    if t.done():
                        await t
                        if self.states[k] == "running":
                            self.emit(k, "cancelled")
                        del running[k]
                    elif cancelled or (self.out / ("STOP-" + k)).exists():
                        t.cancel()
                reserve = sum((amount(self.jobs[i]["cap_usd"]) for i in running), D(0))
                settled = sum(
                    (
                        r.cost or D(0)
                        for i, r in self.readers.items()
                        if i not in running
                    ),
                    D(0),
                )
                for k, j in self.jobs.items():
                    if self.states[k] != "pending":
                        continue
                    if cancelled or (self.out / ("STOP-" + k)).exists():
                        self.emit(k, "cancelled")
                        continue
                    deps = [self.states[i] for i in j.get("needs", [])]
                    if any(v in ("failed", "blocked", "cancelled") for v in deps):
                        self.emit(k, "blocked", reason="dependency")
                        continue
                    if self.stop:
                        self.emit(k, "blocked", reason="budget or usage uncertain")
                        continue
                    if (
                        any(v != "done" for v in deps)
                        or len(running) >= self.plan["parallel"]
                    ):
                        continue
                    cap = amount(j["cap_usd"])
                    if settled + reserve + cap > budget:
                        if not running:
                            self.emit(k, "blocked", reason="budget")
                        continue
                    reserve += cap
                    self.emit(k, "running")
                    running[k] = asyncio.create_task(self.worker(k))
                if running:
                    await asyncio.wait(
                        running.values(),
                        timeout=0.2,
                        return_when=asyncio.FIRST_COMPLETED,
                    )
        finally:
            for task in running.values():
                task.cancel()
            await asyncio.gather(*running.values(), return_exceptions=True)
        return int(any(s != "done" for s in self.states.values()))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("plan", type=Path)
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument("--doctor", action="store_true")
    mode.add_argument("--replay", action="store_true")
    mode.add_argument("--live", metavar="APPROVED_PLAN_SHA256")
    parser.add_argument("--out", type=Path)
    args = parser.parse_args()
    raw = args.plan.read_bytes()
    plan = json.loads(raw)
    validate(plan, args.live is not None)
    digest = hashlib.sha256(raw).hexdigest()
    if args.doctor:
        return int(not doctor(plan))
    if args.live is not None:
        if args.live != digest:
            raise ValueError("approved plan mismatch")
        if not doctor(plan):
            raise ValueError("provider preflight failed")
    elif not args.replay:
        print("preview only", digest)
        for j in plan["jobs"]:
            print(
                j["id"],
                j["backend"],
                j["model"],
                "needs",
                j.get("needs", []),
                "shares",
                j.get("share", []),
                "cap",
                j["cap_usd"],
            )
        return 0
    if not args.out:
        raise ValueError("provide a new --out directory")
    args.out.mkdir(parents=True, exist_ok=False)
    (args.out / "plan.sha256").write_text(digest, "ascii")
    return asyncio.run(Runner(plan, args.out, args.replay).run())


if __name__ == "__main__":
    try:
        sys.exit(main())
    except (ValueError, TypeError, OSError, KeyError, InvalidOperation) as exc:
        sys.exit(str(exc))
