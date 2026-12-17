"""Local, evidence-backed workflow trials. Never launches an agent."""
import argparse
import hashlib
import itertools
import json
import math
import random
import re
import subprocess
import sys
import unittest
from datetime import datetime, timezone
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
RESULTS = HERE / "results"
CASES = json.loads((HERE / "cases.json").read_text(encoding="utf-8"))
GROUPS = {
    "A": "单模型，基础项目指令",
    "B": "同一模型，增加项目技能和完整协议",
    "C": "B 加独立验收模型",
    "D": "四角色协作，分工、整合、独立验收",
}


def matrix(seed):
    rng = random.Random(seed)
    blocks = list(itertools.product(CASES, range(1, 4)))
    rng.shuffle(blocks)
    return [f"{case}-{group}-{trial}" for case, trial in blocks
            for group in rng.sample(list(GROUPS), len(GROUPS))]


def save(path, data):
    with path.open("x", encoding="utf-8", newline="\n") as handle:
        json.dump(data, handle, ensure_ascii=False, indent=2, allow_nan=False)
        handle.write("\n")


def read(path):
    return json.loads(path.read_text(encoding="utf-8"))


def digest(data):
    return hashlib.sha256(data).hexdigest()


def folder(name):
    if not re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9_-]{0,47}", name):
        raise ValueError("实验名仅支持字母、数字、下划线和连字符")
    path = RESULTS / name
    if path.resolve() != path:
        raise ValueError("结果目录不能经由链接")
    return path


def initialize(path, seed, budget):
    if not budget.strip():
        raise ValueError("请记录统一预算和环境")
    base = subprocess.check_output(["git", "-C", str(ROOT), "rev-parse", "HEAD"], text=True).strip()
    path.mkdir(parents=True)
    plan = {"baseline": base, "budget": budget, "seed": seed, "cases": CASES,
            "groups": GROUPS, "order": matrix(seed)}
    save(path / "plan.json", plan)
    print(f"{path / 'plan.json'}\n基线 {base}，共 {len(plan['order'])} 次，未派工")


def load_plan(path):
    plan = read(path / "plan.json")
    if plan["cases"] != CASES or plan["groups"] != GROUPS or plan["order"] != matrix(plan["seed"]):
        raise ValueError("用例、分组或顺序已变化，请使用原版本复核")
    return plan, digest((path / "plan.json").read_bytes())


def validate(row):
    for field in ("models", "build", "evidence"):
        if not isinstance(row[field], str) or not row[field].strip():
            raise ValueError(f"需要 {field}")
    for field in ("minutes", "usd", "interruptions"):
        value = row[field]
        if type(value) not in (float, int) or not math.isfinite(value) or value < 0:
            raise ValueError(f"{field} 必须是非负有限数")
    if type(row["interruptions"]) is not int:
        raise ValueError("人工介入次数须为整数")
    if row["first"] not in ("pass", "fail", "blocked") or row["final"] not in ("pass", "fail", "blocked"):
        raise ValueError("未知试验状态")
    if row["audit"] not in ("clean", "miss", "veto", "pending"):
        raise ValueError("未知复核状态")
    if row["audit"] == "miss" and row["final"] != "pass":
        raise ValueError("漏检仅适用于工作流声称通过的任务")
    if row["first"] == "pass" and row["final"] != "pass":
        raise ValueError("首次通过后发现的问题请记入独立复核结果")


def evidence(path):
    if not path.is_file():
        raise ValueError(f"找不到证据 {path}")
    raw = path.read_bytes()
    if not raw.strip():
        raise ValueError("证据为空")
    return digest(raw)


def record(path, args):
    plan, signature = load_plan(path)
    if args.trial not in plan["order"]:
        raise ValueError("试验编号不在计划内")
    row = {k: vars(args)[k] for k in ("trial", "models", "build", "first", "final", "audit",
                                      "interruptions", "minutes", "usd")}
    source = args.evidence.resolve(strict=True)
    row.update(evidence=str(source), sha256=evidence(source), plan=signature,
               recorded=datetime.now(timezone.utc).isoformat())
    validate(row)
    save(path / (args.trial + ".json"), row)
    print(f"已登记 {args.trial}，证据 SHA-256 {row['sha256']}")


def audit(path, args):
    _, rows = collect(path)
    row = next((r for r in rows if r["trial"] == args.trial), None)
    if not row or row["audit"] != "pending":
        raise ValueError("仅可复核已登记且待审的编号")
    row["audit"] = args.audit
    validate(row)
    source = args.evidence.resolve(strict=True)
    save(path / (args.trial + ".audit.json"), {
        "audit": args.audit, "evidence": str(source), "sha256": evidence(source),
        "original": digest((path / (args.trial + ".json")).read_bytes()),
        "recorded": datetime.now(timezone.utc).isoformat(),
    })


def collect(path):
    plan, signature = load_plan(path)
    rows = []
    for trial in plan["order"]:
        file = path / (trial + ".json")
        if not file.exists():
            continue
        row = read(file)
        validate(row)
        if row["trial"] != trial or row["plan"] != signature:
            raise ValueError(f"{trial} 编号或计划摘要不匹配")
        if evidence(Path(row["evidence"])) != row["sha256"]:
            raise ValueError(f"{trial} 证据内容已改变")
        supplement = path / (trial + ".audit.json")
        if supplement.exists():
            review = read(supplement)
            if (row["audit"] != "pending" or review["original"] != digest(file.read_bytes())
                    or evidence(Path(review["evidence"])) != review["sha256"]):
                raise ValueError(f"{trial} 复核证据或原始记录不符")
            row["audit"] = review["audit"]
            validate(row)
        rows.append(row)
    return plan, rows


def ratio(top, bottom, factor=1):
    return f"{factor * top / bottom:.2f}" if bottom else "—"


def metrics(rows):
    good = [r for r in rows if r["final"] == "pass" and r["audit"] == "clean"]
    first = sum(r["first"] == "pass" for r in good)
    reviewed = sum(r["final"] == "pass" and r["audit"] != "pending" for r in rows)
    misses = sum(r["final"] == "pass" and r["audit"] in ("miss", "veto") for r in rows)
    minutes = sum(r["minutes"] for r in rows)
    return [len(rows), sum(r["audit"] == "pending" for r in rows),
            sum(r["final"] == "blocked" for r in rows), sum(r["audit"] == "veto" for r in rows),
            ratio(first, len(rows), 100), ratio(len(good), len(rows), 100),
            sum(r["interruptions"] for r in rows), f"{minutes:.2f}",
            ratio(sum(r["usd"] for r in rows), len(good)), ratio(misses, reviewed, 100),
            ratio(len(good), minutes, 60)]


def report(path):
    plan, rows = collect(path)
    print(f"基线 {plan['baseline']} · 已登记 {len(rows)}/{len(plan['order'])}")
    print("|组|已录|待审|阻塞|否决|首过%|合格%|介入|人工分钟|美元/合格|漏检%|合格/人工小时|")
    print("|---" * 12 + "|")
    for group in GROUPS:
        data = [r for r in rows if r["trial"].split("-")[1] == group]
        print("|" + "|".join(map(str, [group, *metrics(data)])) + "|")
    done = {r["trial"] for r in rows}
    todo = [t for t in plan["order"] if t not in done]
    if todo:
        case, group, _ = todo[0].split("-")
        print(f"下一项 {todo[0]} · {GROUPS[group]}\n{CASES[case]['prompt']}\n{CASES[case]['accept']}")
    if todo or any(r["audit"] == "pending" for r in rows):
        print("仍有未运行或待复核项，不能据此排名。")


def check(case):
    sys.path[:0] = [str(ROOT), str(ROOT / "tests")]
    names = [v["test"] for k, v in CASES.items() if case is None or k == case]
    suite = unittest.defaultTestLoader.loadTestsFromNames(names)
    result = unittest.TextTestRunner(verbosity=2).run(suite)
    return 0 if result.wasSuccessful() and not result.skipped and result.testsRun == len(names) > 0 else 1


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    cmds = parser.add_subparsers(dest="cmd", required=True)
    cmds.add_parser("check", help="离线检查参考行为，不产生模型成绩").add_argument("--case", choices=CASES)
    start = cmds.add_parser("init", help="固定试验顺序和基线")
    start.add_argument("--seed", type=int, default=42)
    start.add_argument("--budget", required=True)
    log = cmds.add_parser("record", help="登记一次有证据的试验")
    show = cmds.add_parser("report", help="重新核对证据并显示各组成绩")
    review = cmds.add_parser("audit", help="为待审记录单独追加复核证据")
    for cmd in (start, log, show, review):
        cmd.add_argument("experiment")
    review.add_argument("trial")
    review.add_argument("--audit", choices=["clean", "miss", "veto"], required=True)
    review.add_argument("--evidence", type=Path, required=True)
    log.add_argument("trial")
    for field in ("models", "build"):
        log.add_argument("--" + field, required=True)
    for field in ("first", "final"):
        log.add_argument("--" + field, choices=["pass", "fail", "blocked"], required=True)
    log.add_argument("--audit", choices=["clean", "miss", "veto", "pending"], required=True)
    log.add_argument("--evidence", type=Path, required=True)
    log.add_argument("--minutes", type=float, required=True)
    log.add_argument("--interruptions", type=int, required=True)
    log.add_argument("--usd", type=float, required=True)
    args = parser.parse_args(argv)
    try:
        if args.cmd == "check":
            return check(args.case)
        path = folder(args.experiment)
        if args.cmd == "init":
            initialize(path, args.seed, args.budget)
        elif args.cmd == "record":
            record(path, args)
        elif args.cmd == "audit":
            audit(path, args)
        else:
            report(path)
        return 0
    except (OSError, ValueError, TypeError, KeyError, subprocess.CalledProcessError) as err:
        print(f"阻塞 · {err}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    sys.exit(main())
