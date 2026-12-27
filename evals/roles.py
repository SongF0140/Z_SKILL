"""Offline, blinded role trials. Never dispatch agents or change production routing."""
import argparse
import math
import random
import runpy
import sys
from pathlib import Path

if __package__:
    from . import lab
else:
    import lab

TEAM = lab.ROOT / "workflows/collaboration/orca-multi-model/scripts/team.py"
MODELS = [model for _, model in runpy.run_path(str(TEAM))["ROLES"].values()]
# Each bit denotes an independently verified criterion, in the listed order.
JOBS = {
    "interview": ("我想做个能让我继续学习的东西。最多采访四轮。", "场景明确、目标明确、识别隐私边界、给出可验证标准"),
    "product": ("为中断学习一周的人设计续课入口，给出最小实验。", "用户价值、独到方案、可行性、可证伪实验"),
    "ui": ("做续课卡片，交付 360 和 1280 像素宽截图及可交互版本。", "视觉层次、两端布局、键盘操作、异常恢复"),
    "fullstack": ("实现按主题保存并恢复卡点的页面和接口，刷新后可用。", "首次构建通过、可持久化、主题隔离、错误恢复"),
    "qa": ("按指定验收单独立判断 20 个样本，逐项给证据。", "按样本顺序填缺陷判定，1 有缺陷，0 正常"),
    "engineering": ("直径 40 mm 的实心圆柱高 100 mm，密度 2700 kg/m³。求质量并独立复算。", "半径与单位、公式、约 0.3393 kg、独立复算"),
    "teaching": ("教初学者理解条件概率，设计一个迁移练习。", "独立作答、陌生情境迁移、七天后回忆、七天后迁移"),
}


def bits(value, size):
    if not isinstance(value, str) or len(value) != size or set(value) - set("01"):
        raise ValueError(f"需要 {size} 位 0/1 判定")
    return value


def initialize(path, args):
    models = args.models or (MODELS if args.job in ("qa", "teaching") else MODELS[:3])
    if len(set(models)) != len(models) or len(models) < 2 or not all(m.strip() for m in models):
        raise ValueError("至少需要两个不同的模型版本")
    if not args.budget.strip() or not args.build.strip():
        raise ValueError("需要统一预算与样本版本")
    if args.job == "qa":
        if bits(args.truth, 20).count("1") != 10:
            raise ValueError("请准备十个缺陷和十个正常样本")
    elif args.truth is not None:
        raise ValueError("只有 qa 使用答案")
    rng = random.Random(args.seed)
    order = [model for _ in range(3) for model in rng.sample(models, len(models))]
    slots = {f"B{i:03}": model for i, model in enumerate(order, 1)}
    plan = {"job": args.job, "case": JOBS[args.job], "build": args.build, "budget": args.budget,
                "truth": args.truth, "slots": slots, "seed": args.seed}
    path.mkdir(parents=True)
    lab.save(path / "roles.json", plan)
    print(f"已固定 {len(slots)} 次，未派工。角色与答案仅供组织者查看。")
    print(*slots)


def validate(plan, row):
    if row["trial"] not in plan["slots"]:
        raise ValueError("未知编号")
    for field in ("minutes", "usd"):
        value = row[field]
        if type(value) not in (float, int) or not math.isfinite(value) or value < 0:
            raise ValueError(f"{field} 应为非负有限数")
    if row["score"] != "blocked":
        bits(row["score"], 20 if plan["job"] == "qa" else 4)


def record(path, plan, signature, args):
    source = args.evidence.resolve(strict=True)
    row = {"trial": args.trial, "score": args.score, "minutes": args.minutes, "usd": args.usd,
               "evidence": str(source), "sha256": lab.evidence(source), "plan": signature}
    validate(plan, row)
    lab.save(path / (row["trial"] + ".json"), row)
    print("已登记", row["trial"])


def report(path, plan, signature):
    slots = plan["slots"]
    groups = {m: [] for m in slots.values()}
    completed = 0
    for trial, model in slots.items():
        source = path / (trial + ".json")
        if not source.exists():
            continue
        row = lab.read(source)
        validate(plan, row)
        if row["trial"] != trial or row["plan"] != signature or lab.evidence(Path(row["evidence"])) != row["sha256"]:
            raise ValueError(f"{trial} 记录、计划或证据已变化")
        groups[model].append(row)
        completed += 1
    print(plan["job"], plan["build"], f"{completed}/{len(slots)}")
    if completed != len(slots):
        print("尚未收齐，保持盲态")
        return
    for model, rows in groups.items():
        scores = [r["score"] for r in rows if r["score"] != "blocked"]
        minutes = sum(r["minutes"] for r in rows)
        cost = sum(r["usd"] for r in rows)
        if plan["job"] == "qa":
            pairs = [(t, s) for score in scores for t, s in zip(plan["truth"], score)]
            misses = pairs.count(("1", "0"))
            false = pairs.count(("0", "1"))
            count = 10 * len(scores)
            result = f"漏检% {lab.ratio(misses, count, 100)} 误报% {lab.ratio(false, count, 100)}"
            passed = scores.count(plan["truth"])
        else:
            passed = scores.count("1111")
            result = f"通过判据 {sum(s.count('1') for s in scores)}/{4 * len(rows)}"
        print(model, result, f"全过 {passed}/{len(rows)} 阻塞 {len(rows)-len(scores)}",
              f"人工分钟 {minutes:g} 美元 {cost:g} 合格/人工小时 {lab.ratio(passed, minutes, 60)}")


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest="cmd", required=True)
    commands.add_parser("list")
    start = commands.add_parser("init")
    log = commands.add_parser("record")
    show = commands.add_parser("report")
    for cmd in (start, log, show):
        cmd.add_argument("experiment")
    start.add_argument("job", choices=JOBS)
    start.add_argument("--budget", required=True)
    start.add_argument("--build", required=True)
    start.add_argument("--models", nargs="+")
    start.add_argument("--truth")
    start.add_argument("--seed", type=int, default=42)
    log.add_argument("trial")
    log.add_argument("--score", required=True)
    log.add_argument("--evidence", type=Path, required=True)
    for field in ("minutes", "usd"):
        log.add_argument("--" + field, required=True, type=float)
    args = parser.parse_args(argv)
    try:
        if args.cmd == "list":
            for job, case in JOBS.items():
                print(job, *case)
            return 0
        path = lab.folder(args.experiment)
        if args.cmd == "init":
            initialize(path, args)
        else:
            file = path / "roles.json"
            plan = lab.read(file)
            signature = lab.digest(file.read_bytes())
            if args.cmd == "record":
                record(path, plan, signature, args)
            else:
                report(path, plan, signature)
        return 0
    except (OSError, ValueError, KeyError, TypeError) as exc:
        print(f"阻塞 · {exc}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    sys.exit(main())
