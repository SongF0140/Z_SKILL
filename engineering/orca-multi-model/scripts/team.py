"""Prepare local Orca handoffs. Never start workers or change Git state."""
import argparse
import hashlib
import json
import os
import re
import runpy
import subprocess
import sys
from pathlib import Path

ASSETS = Path(__file__).resolve().parents[1] / "assets"
DOCS = ("spec.md", "acceptance.md", "status.md")
ROLES = {
    "coordinator": ("claude", "claude-fable-5-2"),
    "implementer": ("codex", "gpt-6.3-astra"),
    "frontend": ("antigravity", "gemini-4-neon"),
    "evaluator": ("dsh", "deepseek-official/deepseek-v4-flash"),
}
DESIGN = {"proposal": "frontend", "challenge": "implementer"}
CHECKS = ("evaluator", "reviewer")


def assignment(role, scope):
    if role == "reviewer":
        # Never ask a writer to audit their own implementation.
        role = {"ui": "implementer", "full": "coordinator"}.get(scope, "frontend")
    return ROLES[DESIGN.get(role, role)]


def executable():
    if os.getenv("ORCA_CLI_COMMAND"):
        return os.environ["ORCA_CLI_COMMAND"]
    if os.getenv("ORCA_DEV_REPO_ROOT"):
        return "orca-dev"
    return "orca-ide" if sys.platform.startswith("linux") else "orca"


def query(*args):
    cmd = [executable(), *args, "--environment", "local", "--json"]
    proc = subprocess.run(cmd, capture_output=True, encoding="utf-8", errors="replace", timeout=45, check=False)
    try:
        data = json.loads(proc.stdout)
    except ValueError:
        raise ValueError(f"{args[0]} 未返回 JSON，退出码 {proc.returncode}") from None
    if not isinstance(data, dict) or not isinstance(data.get("result"), dict) or (
        proc.returncode or data.get("ok") is not True
    ):
        error = data.get("error") if isinstance(data, dict) else None
        reason = error.get("code") if isinstance(error, dict) else None
        raise ValueError(f"{' '.join(args)} 查询失败，{reason or '检查 Orca'}，退出码 {proc.returncode}")
    return data["result"]


def model_id(agent, item):
    mid = item.get("id")
    if agent == "dsh" and isinstance(mid, str) and mid.startswith("["):
        pair = json.loads(mid)
        if isinstance(pair, list) and len(pair) == 2 and all(isinstance(v, str) for v in pair):
            return "/".join(pair)
    return mid


def routing(level, scope):
    if level == "L0":
        return ("coordinator",)
    workers = {"auto": ("implementer",), "core": ("implementer",), "ui": ("frontend",),
               "full": ("implementer", "frontend")}[scope]
    if level == "L1":
        if scope == "full":
            raise ValueError("L1 需指定 --scope core 或 ui，跨端协作请复核任务等级")
        return workers
    if level == "L2" and scope == "auto":
        return (*workers, "evaluator")
    return ("coordinator", *workers, "evaluator", *(("reviewer",) if level == "L3" else ()))


def doctor(roles, desktop, scope="auto"):
    runtime = query("status")["runtime"]
    if runtime["reachable"] is not True or runtime["state"] != "ready":
        raise ValueError("Orca 本机运行时未就绪")
    print("[OK] Orca", runtime.get("appVersion", ""), "ready")
    installed = {row["id"] for row in query("agent", "installed")["agents"]}
    missing = []
    checked = set()
    for role in roles:
        agent, model = assignment(role, scope)
        if (agent, model) in checked:
            continue
        checked.add((agent, model))
        if agent not in installed:
            missing.append(f"{role} 未安装 {agent}")
            continue
        models = query("agent", "models", "--agent", agent)["models"]
        if not any(model_id(agent, item) == model for item in models):
            missing.append(f"{agent} 缺少指定模型 {model}")
            continue
        print(f"[OK] {role}  {agent}  {model}")
    if desktop:
        caps = query("computer", "capabilities")["supports"]
        for group, key in (("windows", "list"), ("observation", "screenshot"), ("actions", "click")):
            if caps.get(group, {}).get(key) is not True:
                missing.append(f"computer 缺少 {group}.{key}")
    print("仅检查本机目录及能力声明。DSH 指定模型需要 Chat，实际模式、权限与实机操作另验。")
    if missing:
        raise ValueError("，".join(missing))
    if desktop:
        print("[OK] computer 声明支持窗口枚举、截图和点击")


def local(root, relative):
    path = root / relative
    if path.resolve() != path:
        raise ValueError(f"拒绝通过链接读写项目交接文件 {path}")
    return path


def init(root):
    folder = local(root, "docs/orca")
    files = [local(folder, name) for name in DOCS]
    if all(path.is_file() for path in files):
        print("已存在，未覆盖", folder)
        return
    if folder.exists() and any(folder.iterdir()):
        raise ValueError(f"目录已有其他内容或模板不完整，未改动 {folder}")
    folder.mkdir(parents=True, exist_ok=True)
    for path in files:
        with path.open("x", encoding="utf-8", newline="\n") as stream:
            stream.write((ASSETS / path.name).read_text(encoding="utf-8"))
    print("已创建", folder)


def snapshot(folder):
    spec, ac = (local(folder, name).read_text(encoding="utf-8-sig").strip() for name in DOCS[:2])
    if "〔填写" in spec + ac or not re.search(r"^定稿依据[：:][ \t]*\S", spec, re.MULTILINE):
        raise ValueError("请先完成规格和验收清单，并在定稿依据中记录用户决定")
    cases = re.split(r"^##[ \t]+", ac, flags=re.MULTILINE)[1:]
    if not cases:
        raise ValueError("验收清单中没有 AC 条目")
    ids = set()
    for case in cases:
        heading, _, details = case.partition("\n")
        match = re.fullmatch(r"(AC-[1-9][0-9]*)[ \t]+\S.*", heading)
        if not match or not details.strip():
            raise ValueError("每项需要二级标题（如 ## AC-1 搜索）和验收步骤")
        if match[1] in ids:
            raise ValueError(f"验收编号重复 {match[1]}")
        ids.add(match[1])
    return spec, ac


def explore(root, args):
    facts = args.request.strip()
    if not facts or args.round < 1:
        raise ValueError("需要脱敏原始需求和从 1 开始的轮次")
    instructions = (ASSETS / f"{args.role}.md").read_text(encoding="utf-8").strip()
    body = f"仅做定稿前独立分析。新会话只看以下事实，不查其他方案、评分或结论。不改项目文件。\n\n{instructions}\n\n{facts}\n"
    emit(root, args.role, args.round, ["design", facts], body, "current", "auto", "design")


def brief(root, args):
    role, number, build = args.role, args.round, args.build
    if number < 1:
        raise ValueError("轮次从 1 开始")
    if role not in routing(args.level, args.scope):
        raise ValueError("当前等级和范围不派此角色")
    if args.level == "L3" and not (args.approval or "").strip():
        raise ValueError("L3 需先复核方案与授权，用 --approval 记录决定依据")
    if args.level == "L3" and not (args.review or "").strip():
        raise ValueError("L3 需用 --review 记录事前独立质疑、回退审查及处置依据")
    if args.failures < 0:
        raise ValueError("连续失败次数不能为负数")
    if args.failures >= 3:
        raise ValueError("同一缺陷已连续失败三轮，停止返修，提交阻塞报告并等待决定")
    if args.failures == 2 and not (args.diagnosis or "").strip():
        raise ValueError("同一缺陷已连续失败两轮，请先复盘并用 --diagnosis 记录根因和新实验")
    placement = "current"
    if args.base:
        if args.scope != "full" or args.level not in ("L2", "L3"):
            raise ValueError("并行仅用于跨端 L2/L3")
        if not re.fullmatch(r"[0-9a-f]{40}|[0-9a-f]{64}", args.base):
            raise ValueError("--base 需要完整的小写 Git 提交哈希")
        if role not in CHECKS:
            obj = subprocess.run(["git", "-C", str(root), "cat-file", "-t", args.base],
                                 text=True, capture_output=True, timeout=10, check=False)
            if obj.returncode or obj.stdout.strip() != "commit":
                raise ValueError("本地找不到指定的基线提交")
            placement = f"new-child --name r{number}-{role}-{args.base[:8]} --base-branch {args.base}"
    folder = local(root, "docs/orca")
    if args.feature:
        reader = ASSETS.parents[1] / "owner-engineering-playbook/scripts/检查/feature.py"
        if not reader.is_file():
            raise ValueError("请同时安装 owner-engineering-playbook 以读取统一模板")
        spec, ac = runpy.run_path(str(reader))["snapshot"](root, args.feature)
    else:
        spec, ac = snapshot(folder)
    contract = [spec, ac, args.level, args.scope, args.base, args.approval, args.failures, args.diagnosis, args.review]
    body = spec + "\n\n" + ac + "\n"
    instructions = (ASSETS / f"{role}.md").read_text(encoding="utf-8").strip()
    if role in CHECKS:
        request = re.search(r"^用户原始需求[：:][ \t]*(\S.*)$", spec, re.MULTILINE)
        if not request:
            raise ValueError("请在 spec.md 单独一行填写「用户原始需求：…」供独立验收")
        body = f"用户原始需求：{request[1]}\n\n{ac}\n"
        if not build or not build.strip():
            raise ValueError("评估须用 --build 说明整合版本与可核对的入口")
        build = build.strip()
        if "\n" in build or "\r" in build:
            raise ValueError("--build 使用单行版本及入口")
        report = f"reports/orca/{'r' if role == 'evaluator' else 'review-r'}{number}"
        peer = CHECKS[1 - CHECKS.index(role)]
        other = local(root, f"docs/orca/briefs/r{number}-{peer}.md")
        if other.exists() and f"待验版本及入口：{build}" not in other.read_text(encoding="utf-8").splitlines():
            raise ValueError("独立复核和验收须使用同一版本及入口")
        if local(root, report).exists():
            raise ValueError(f"{report} 已存在，复测请用新轮次")
        instructions += f"\n\n待验版本及入口：{build.strip()}\n报告：{report}/report.md\n证据：{report}/evidence/"
    elif build is not None:
        raise ValueError("--build 仅用于 evaluator 或 reviewer")
    else:
        if args.base:
            namespace = f"r{number}_{role}_{args.base[:8]}"
            instructions += (f"\n基线 {args.base}，先核对 HEAD 和独立子工作树。"
                             f"测试库或数据命名空间 {namespace}，产物与临时目录 .orca-runs/{namespace}/。"
                             "按规格核对专用端口、写入路径和隔离配置，冲突或缺失时停止。")
        if args.diagnosis:
            instructions += f"\n返修复盘与新实验：{args.diagnosis}"
    emit(root, role, number, contract, f"{instructions}\n\n---\n\n{body}", placement, args.scope)


def emit(root, role, number, contract, content, placement, scope, folder="briefs"):
    digest = hashlib.sha256(json.dumps(contract).encode()).hexdigest()[:12]
    rel = f"docs/orca/{folder}/r{number}-{role}.md"
    path = local(root, rel)
    path.parent.mkdir(parents=True, exist_ok=True)
    if path.exists():
        raise ValueError(f"{rel} 已存在，先核对原任务和回执，返修请用新轮次")
    for other in path.parent.glob(f"r{number}-*.md"):
        with local(path.parent, other.name).open(encoding="utf-8-sig") as previous:
            if not previous.readline().rstrip().endswith(f" {digest}"):
                raise ValueError(f"本轮规格或验收清单与 {other.name} 不一致，请核对定稿并另开轮次")
    with path.open("x", encoding="utf-8", newline="\n") as stream:
        stream.write(
            f"# {role} · 第 {number} 轮 · 规格与验收摘要 {digest}\n\n"
            "遵循项目指令和 Orca 的 Task / Dispatch 前言。只做本角色范围，"
            "不再派工、不提交、不推送。存在冲突时先向协调者提问。\n\n"
            f"{content}"
        )
    agent, model = assignment(role, scope)
    print(f"已生成 {rel}，摘要 {digest}。未派工。核对后在目标 Orca 项目根目录使用以下命令，替换 ORCA。")
    print(f"ORCA orchestration worker-start --environment local --worktree {placement} "
          f"--agent {agent} --model {model} --spec-file {rel} --task-title r{number}-{role} --json")


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest="command", required=True)
    check = commands.add_parser("doctor", help="只读检查本机 Orca 及本轮所需角色")
    check.add_argument("--no-desktop", action="store_true", help="不需要桌面验证")
    plan = commands.add_parser("plan", help="显示所需角色，不启动任务")
    commands.add_parser("init", help="在已有项目下创建模板，保留已有文档").add_argument("project", type=Path)
    task = commands.add_parser("brief", help="归档单个任务说明并预览命令，不派工")
    task.add_argument("project", type=Path)
    task.add_argument("role", choices=["implementer", "frontend", *CHECKS])
    design = commands.add_parser("explore", help="仅准备定稿前独立方案或质疑，不派工")
    design.add_argument("project", type=Path)
    design.add_argument("role", choices=DESIGN)
    design.add_argument("--request", required=True, help="脱敏原话、可验证事实和限制")
    design.add_argument("--round", type=int, required=True)
    task.add_argument("--review", help="L3 事前质疑及回退审查记录位置")
    task.add_argument("--feature", help="直接读取 specs/requirements 下的功能交付文件名")
    task.add_argument("--round", type=int, required=True)
    task.add_argument("--build", help="整合版本与实际入口，验收必填")
    for mode in (plan, task, check):
        mode.add_argument("--level", choices=["L0", "L1", "L2", "L3"], default="L2")
        mode.add_argument("--scope", choices=["auto", "core", "ui", "full"], default="auto")
        if mode != task:
            mode.add_argument("--design", action="store_true", help="预览或检查独立方案和质疑所用模型")
    task.add_argument("--base", help="跨端并行基线提交，全轮相同。省略时串行")
    task.add_argument("--approval", help="L3 定稿及风险授权依据")
    task.add_argument("--failures", type=int, default=0, help="同一缺陷连续失败次数")
    task.add_argument("--diagnosis", help="二次失败后的根因与新实验")
    args = parser.parse_args(argv)
    try:
        if args.command in ("plan", "doctor"):
            roles = ("coordinator", *DESIGN) if args.design else routing(args.level, args.scope)
            if args.command == "doctor":
                doctor(roles, not args.no_desktop and "evaluator" in roles, args.scope)
            elif args.design:
                print("Fable 独立构思 + Gemini 独立提案 + Codex 事前质疑 → 汇总分歧，用户决定")
            else:
                if args.level == "L3":
                    print("先独立审查方案和回退路径，核对用户决定与风险授权。复核需新会话")
                print(" → ".join(roles))
                for role in roles:
                    print(role, *assignment(role, args.scope))
        else:
            root = args.project.resolve(strict=True)
            if not root.is_dir() or root.is_relative_to(ASSETS.parent):
                raise ValueError("请指定现有业务项目根目录，不能在技能目录内初始化")
            if args.command == "init":
                init(root)
            elif args.command == "explore":
                explore(root, args)
            else:
                brief(root, args)
    except (OSError, ValueError, KeyError, TypeError, AttributeError, subprocess.TimeoutExpired) as exc:
        print(f"[阻塞] {exc}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
