"""One layout for discovery, review and changed-file attribution."""
import json
from pathlib import Path

DEPTH = {**dict.fromkeys(("knowledge", "engineering", "documents", "deliverables"), 2),
         **dict.fromkeys(("workflows", "domains", "applications", "connectors"), 3)}


def owner(path):
    parts = Path(path).parts
    depth = DEPTH.get(parts[0]) if parts else None
    if depth and len(parts) > depth:
        return parts[depth - 1]


def discover(root):
    seen = set()
    for category, depth in DEPTH.items():
        for item in sorted((root / category).glob("*/" * (depth - 1) + "SKILL.md")):
            if not item.is_file():
                continue
            if item.resolve() != root.resolve() / item.relative_to(root):
                raise ValueError(f"技能源不能通过链接跳转 {item}")
            name = item.parent.name.casefold()
            if name in seen:
                raise ValueError(f"重名技能 {name}")
            seen.add(name)
            yield item.parent


def catalog(root):
    return json.loads((root / "registry/catalog.json").read_text(encoding="utf-8"))


def select(data, skills, profile):
    profiles = data["profiles"]
    if profile not in profiles:
        raise ValueError("可用组合 " + ", ".join(profiles))
    selected = set()
    available = {p.name for p in skills}

    def include(name, stack):
        if name in stack:
            raise ValueError(f"循环依赖 {name}")
        if name not in available:
            raise ValueError(f"未找到依赖 {name}")
        if name not in selected:
            for dep in data["skills"][name].get("requires", []):
                include(dep, stack | {name})
            selected.add(name)

    for skill in profiles[profile]:
        include(skill, set())
    return [s for s in skills if s.name in selected]
