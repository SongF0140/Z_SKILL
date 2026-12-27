"""Create an editable delivery brief or verify its structure without dispatching work."""
import argparse
import re
import sys
from pathlib import Path

TEMPLATE = Path(__file__).resolve().parents[2] / "assets/功能交付模板.md"
PRODUCT = ("用户原始需求", "目标用户与场景", "理想结果", "关键假设与证据", "成功标准", "本次交付", "明确排除", "用户路径",
           "约束与风险", "未决事项", "定稿依据")
TASK = ("负责与范围", "实现步骤", "自检", "对应验收")
CASE = ("前置条件与数据", "操作步骤", "通过条件", "失败判定", "验证方式及证据")


def path_for(root, name):
    if not re.fullmatch(r"R-[0-9]{3,}-[\w-]+\.md", name):
        raise ValueError("使用 R-001-功能名.md 格式，不含目录")
    path = root / "specs/requirements" / name
    if path.resolve() != path:
        raise ValueError("需求路径包含链接，未读写")
    return path


def create(root, name, request):
    path = path_for(root, name)
    if len(request.splitlines()) != 1 or not request.strip():
        raise ValueError("请输入单行脱敏需求")
    number = "-".join(path.stem.split("-")[:2])
    title = path.stem[len(number) + 1:]
    text = TEMPLATE.read_text(encoding="utf-8").replace("R-001 〔功能名称〕", f"{number} {title}")
    text = text.replace("〔脱敏原话，保留目标和限制〕", request.strip())
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("x", encoding="utf-8", newline="\n") as out:
        out.write(text)
    return path


def fields(block, keys):
    result = {}
    for key in keys:
        matches = re.findall(rf"^(?:- )?{key}[：:](.*)$", block, re.MULTILINE)
        if len(matches) != 1 or matches[0].strip() in ("", "待确认", "待定", "TODO"):
            raise ValueError(f"请唯一、完整地填写「{key}」")
        result[key] = matches[0].strip()
    return result


def items(text, prefix, labels):
    sections = re.split(r"^### ", text, flags=re.MULTILINE)
    if prefix == "AC" and sections[0].strip():
        raise ValueError("请把验收说明放到具体 AC 的字段中，避免遗漏")
    entries = {}
    for section in sections[1:]:
        heading, _, details = section.partition("\n")
        match = re.fullmatch(rf"({prefix}-[1-9][0-9]*)[ \t]+\S.*", heading)
        if not match or match[1] in entries:
            raise ValueError(f"{prefix} 编号无效或重复 {heading}")
        entries[match[1]] = fields(details, labels)
        if prefix == "AC" and len(details.strip().splitlines()) != len(labels):
            raise ValueError("每项验收使用五个单行字段，补充条件请写在对应字段内")
    if not entries:
        raise ValueError(f"缺少 {prefix} 条目")
    return entries


def snapshot(root, name):
    path = path_for(root, name)
    raw = path.read_text(encoding="utf-8-sig").strip()
    if "〔" in raw or "教学示例，仅演示" in raw:
        raise ValueError("草案或示例不可派工，请补齐字段并核对真实定稿依据")
    number = "-".join(name.split("-")[:2])
    if not re.match(rf"^# {number}[ \t]+\S", raw):
        raise ValueError("标题编号与文件名不一致")
    if re.findall(r"^## (.*)$", raw, re.MULTILINE) != ["产品需求", "实现流程", "验收标准"]:
        raise ValueError("按顺序保留产品需求、实现流程、验收标准三个二级标题")
    product, flow, ac = re.split(r"^## .*$", raw, flags=re.MULTILINE)[1:]
    info = fields(product, PRODUCT)
    if info["未决事项"] != "无":
        raise ValueError("请先解决未决事项，已解决填无")
    fields(flow, ("接口与状态", "回退方式"))
    tasks, cases = items(flow, "T", TASK), items(ac, "AC", CASE)
    covered = set()
    for number, task in tasks.items():
        refs = re.split(r"[,，、\s]+", task["对应验收"])
        unknown = set(refs) - cases.keys()
        if unknown:
            raise ValueError(f"{number} 引用未知验收项 {sorted(unknown)}")
        covered.update(refs)
    if covered != cases.keys():
        raise ValueError(f"没有实现步骤覆盖 {sorted(cases.keys() - covered)}")
    # Keep private implementation details out of the evaluator's input.
    public = []
    for block in re.split(r"^### ", ac, flags=re.MULTILINE)[1:]:
        heading = block.partition("\n")[0]
        values = cases[heading.split()[0]]
        public.append("## " + heading + "\n\n" + "\n".join(f"- {k}：{v}" for k, v in values.items()))
    return raw.split("\n## 验收标准")[0].strip(), "\n\n".join(public)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest="action", required=True)
    new = commands.add_parser("new")
    for cmd in (new, commands.add_parser("check")):
        cmd.add_argument("project", type=Path)
        cmd.add_argument("name")
    new.add_argument("--request", required=True)
    args = parser.parse_args()
    try:
        root = args.project.resolve(strict=True)
        if args.action == "new":
            print(create(root, args.name, args.request))
        else:
            snapshot(root, args.name)
            print("结构与编号覆盖检查通过，真实授权和实际验收仍须核对")
    except (OSError, ValueError) as exc:
        sys.exit(f"阻塞 · {exc}")


if __name__ == "__main__":
    main()
