"""Load existing maps and maintain a separate, append-only learning history."""
import argparse
import hashlib
import json
import os
import re
import runpy
import sys
import tempfile
from datetime import datetime, timezone
from pathlib import Path

MODES = ("探索", "系统", "项目", "应试", "研究", "答疑")
LEVELS = ("待验证", "识别", "解释", "独立完成", "迁移", "比较与指导")
STATE, NOTE, GRAPH = "学习记录.json", "学习进度.md", "学习轨迹.excalidraw"


def locate(vault=None):
    selected = vault or os.getenv("Z_SKILL_VAULT")
    if selected:
        root = Path(selected).expanduser().resolve(strict=True)
        if not root.is_dir():
            raise ValueError("笔记库须为目录")
        return root
    config = Path(os.getenv("APPDATA", str(Path.home() / ".config"))) / "obsidian/obsidian.json"
    records = json.loads(config.read_text(encoding="utf-8-sig"))["vaults"]
    hits = {Path(row["path"]).resolve() for row in records.values()
            if (Path(row["path"]) / "KNOWLEDGE-MAP").is_dir()}
    if len(hits) != 1:
        raise ValueError("无法唯一确定现有地图根目录，请指定 --vault 或 Z_SKILL_VAULT")
    return hits.pop()


def directory(vault, subject):
    if (not subject.strip() or subject != subject.strip() or subject.endswith(".")
            or re.search(r'[<>:"/\\|?*#\[\]\x00-\x1f]', subject)
            or subject.startswith(".") or re.fullmatch(r"(?i)(CON|PRN|NUL|AUX|COM\d|LPT\d)(\..*)?", subject)):
        raise ValueError("主题必须是单个有效文件夹名")
    path = vault / "KNOWLEDGE-MAP" / subject
    if path.resolve() != path:
        raise ValueError("不通过链接访问个人学习目录")
    return path


def existing(folder):
    result = {}
    for file in sorted([*folder.glob("*.excalidraw"), *(folder / "图").glob("*.excalidraw")]):
        if file.name == GRAPH or file.resolve() != file:
            continue
        try:
            raw = json.loads(file.read_text(encoding="utf-8-sig"))
            labels = [x["text"] for x in raw["elements"] if x.get("type") == "text" and not x.get("isDeleted")]
            result[file.relative_to(folder).as_posix()] = labels
        except (KeyError, ValueError, TypeError, AttributeError, OSError):
            result[file.relative_to(folder).as_posix()] = ["无法解析，请查看原图"]
    return result


def fingerprint(content):
    return hashlib.sha256(content).hexdigest()


def encode(data):
    return (json.dumps(data, ensure_ascii=False, indent=2) + "\n").encode()


def load(folder):
    for name in (STATE, NOTE, GRAPH):
        if (folder / name).resolve() != folder / name:
            raise ValueError(f"检测到链接 {name}")
    file = folder / STATE
    if not file.exists():
        return {"schema": "z-learning-1", "topic": folder.name, "events": [], "files": {}}
    state = json.loads(file.read_text(encoding="utf-8"))
    if state.get("schema") != "z-learning-1" or state["topic"] != folder.name:
        raise ValueError("已有同名文件或主题不一致，保留原件")
    return state


def summarize(events):
    concepts = {}
    for event in events:
        if event["type"] == "add":
            name = event["concept"]
            prev = concepts.get(name, {})
            concepts[name] = {"parent": event["parent"], "note": event["note"],
                              "level": event.get("level", prev.get("level", 0)),
                              "evidence": event.get("evidence", prev.get("evidence", ""))}
    return concepts


def relations(events):
    current = {}
    for event in events:
        if event["type"] == "relate":
            edge = event["edge"]
            current[edge["from"], edge["to"], edge["kind"]] = edge
    return list(current.values())


def render(folder, state):
    topic = state["topic"]
    events = state["events"]
    concepts = summarize(events)
    source = runpy.run_path(str(Path(__file__).with_name("gen_knowledge_map.py")))
    builder = source["Builder"]()
    index = f"{topic} 全景"
    old = existing(folder)
    lines = [f"# {topic} · 学习进度", "", f"![[{GRAPH}]]", ""]
    if (folder / (index + ".md")).is_file():
        lines.append(f"[[{index}]]")
    lines.extend(f"[[{path}]]" for path in old)
    lines.extend(["", "## 当前掌握情况", ""])
    points = {"": builder.node(topic, 0, 0, 22, "学习进度", True)}
    depth = {"": 0}
    for i, (name, info) in enumerate(concepts.items(), 1):
        parent = info["parent"]
        depth[name] = depth[parent] + 1
        points[name] = builder.node(name, 640 * depth[name], 105 * i, 16,
                                    f"学习进度#{name}", False)
        builder.edge(points[parent], points[name])
        lines.extend([f"### {name}", "", f"归属 [[学习进度#{parent}|{parent}]]" if parent else f"领域 {topic}",
                      "", info["note"], "", f"掌握情况 · {LEVELS[info['level']]}",
                      info["evidence"] or "暂无作答证据", ""])
    edges = relations(events)
    if edges:
        involved = {edge[k] for edge in edges for k in ("from", "to")}
        nodes = [{"name": name, "definition": info["note"], "boundary": "见对应关系的适用条件"}
                 for name, info in concepts.items() if name in involved]
        diagram = source["relation_map"]({"domain": "概念关系", "nodes": nodes, "edges": edges})
        lines.extend([diagram.replace("\n## ", "\n### ").replace("# 概念关系", "## 概念关系", 1), ""])
    lines += ["## 学习记录", ""]
    for e in reversed(events):
        if e["type"] == "relate":
            edge = e["edge"]
            text = f"{edge['from']} → {edge['to']} · {edge['kind']}（{edge['status']}）· {edge['basis']}"
        elif e["type"] == "start":
            text = f"{e['mode']} · {e['goal']}"
        else:
            text = f"{e['concept']} · {e['note']}"
        lines.append(f"- {e['time'][:10]}　{text}")
    # Preserve prior visual elements exactly, including their random seeds and edge shapes.
    if (folder / GRAPH).exists():
        previous = json.loads((folder / GRAPH).read_bytes())["elements"]
        builder.els[:len(previous)] = previous
    graph = {"type": "excalidraw", "version": 2, "source": "z-skill",
             "elements": builder.els, "appState": {"viewBackgroundColor": "#ffffff"}, "files": {}}
    return {GRAPH: encode(graph), NOTE: ("\n".join(lines) + "\n").encode()}


def write_file(file, data):
    with tempfile.NamedTemporaryFile(dir=file.parent, delete=False) as out:
        temp = Path(out.name)
        out.write(data)
    try:
        temp.replace(file)
    finally:
        temp.unlink(missing_ok=True)


def append(folder, event):
    folder.mkdir(parents=True, exist_ok=True)
    lock = folder / ".z-learning.lock"
    lock.open("x").close()
    try:
        state = load(folder)
        if len(folder.name) > 24:
            raise ValueError("请将主题简称控制在 24 字以内")
        if event["type"] == "add":
            if not state["events"]:
                raise ValueError("请先完成单题校准并 start")
            known = summarize(state["events"])
            name, parent = event["concept"], event["parent"]
            if (not name.strip() or name != name.strip() or len(name) > 30
                    or re.search(r'[\n\r#|^\[\]]', name)):
                raise ValueError("知识点名称需为 1 至 30 字的单行标题")
            if parent and parent not in known:
                raise ValueError("父节点不存在")
            if name in known and known[name]["parent"] != parent:
                raise ValueError("已有节点不能自动改挂或移动")
            if bool(event.get("evidence", "").strip()) != ("level" in event):
                raise ValueError("掌握等级和真实作答证据须同时提供")
            if not event["note"].strip():
                raise ValueError("判断依据或待验证问题不能为空")
        elif event["type"] == "relate":
            known = summarize(state["events"])
            if any(event["edge"][k] not in known for k in ("from", "to")):
                raise ValueError("请先登记关系两端的知识点")
        elif event["mode"] not in MODES or not event["goal"].strip():
            raise ValueError("缺少学习模式或目标")
        before = {name: (folder / name).read_bytes() if (folder / name).exists() else None
                  for name in (GRAPH, NOTE, STATE)}
        for name in (GRAPH, NOTE):
            stored = state["files"].get(name)
            actual = None if before[name] is None else fingerprint(before[name])
            if stored != actual:
                raise ValueError(f"{name} 有人工修改、缺失或同名文件，未覆盖")
        state["events"].append(dict(event, time=datetime.now(timezone.utc).isoformat()))
        outputs = render(folder, state)
        state["files"] = {k: fingerprint(v) for k, v in outputs.items()}
        outputs[STATE] = encode(state)
        done = []
        try:
            for name, content in outputs.items():
                file = folder / name
                if (file.read_bytes() if file.exists() else None) != before[name]:
                    raise ValueError("检测到并发修改，已中止")
                write_file(file, content)
                done.append(name)
        except BaseException:
            for name in reversed(done):
                file = folder / name
                if file.read_bytes() == outputs[name]:
                    if before[name] is None:
                        file.unlink()
                    else:
                        write_file(file, before[name])
            raise
    finally:
        lock.unlink()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--vault")
    commands = parser.add_subparsers(dest="command", required=True)
    for name in ("load", "start", "add", "relate"):
        cmd = commands.add_parser(name)
        cmd.add_argument("topic")
        if name == "relate":
            for key in ("from", "to", "kind", "when", "basis", "status"):
                cmd.add_argument("--" + key, required=True)
        if name == "start":
            cmd.add_argument("--mode", choices=MODES, required=True)
            cmd.add_argument("--goal", required=True)
            cmd.add_argument("--confirmed", action="store_true", required=True)
        if name == "add":
            cmd.add_argument("--concept", required=True)
            cmd.add_argument("--note", required=True)
            cmd.add_argument("--parent", default="")
            cmd.add_argument("--level", type=int, choices=range(6))
            cmd.add_argument("--evidence")
    args = parser.parse_args()
    folder = directory(locate(args.vault), args.topic)
    if args.command == "relate":
        edge = {k: vars(args)[k] for k in ("from", "to", "kind", "when", "basis", "status")}
        append(folder, {"type": "relate", "edge": edge})
    if args.command == "start":
        append(folder, {"type": "start", "mode": args.mode, "goal": args.goal})
    if args.command == "add":
        data = {"type": "add", "concept": args.concept, "parent": args.parent, "note": args.note}
        if args.level is not None:
            data["level"] = args.level
        if args.evidence:
            data["evidence"] = args.evidence
        append(folder, data)
    events = load(folder)["events"]
    print(json.dumps({"folder": str(folder), "maps": existing(folder), "recent": events[-3:],
                      "concepts": summarize(events), "relations": relations(events)}, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    try:
        main()
    except (OSError, ValueError, TypeError, KeyError) as exc:
        sys.exit(f"学习地图未完成 · {exc}")
