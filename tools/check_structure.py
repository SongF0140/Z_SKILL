"""Enforce structural invariants behind the AGENTS.md / SKILL.md simplification."""
from __future__ import annotations

import argparse
import os
import posixpath
import re
import subprocess
import sys
import urllib.parse
from pathlib import Path

if __package__:
    from .catalog import DEPTH, discover
else:
    from catalog import DEPTH, discover

ROOT = Path(__file__).resolve().parents[1]

ALWAYS_ON_BUDGETS = {
    "AGENTS.md": 1600,
    "protocol/开场协议.md": 2500,
    "orca_plugin/AGENTS.md": 1800,
    "orca_plugin/CLAUDE.md": 200,
}

DOC_PATHS = (
    "AGENTS.md",
    "protocol/开场协议.md",
    "README.md",
    "INSTALL.md",
    "orca_plugin/AGENTS.md",
    "orca_plugin/CLAUDE.md",
    "orca_plugin/README.md",
)

EXTERNAL_PREFIXES = ("http://", "https://", "mailto:", "file:", "obsidian:", "data:")
LINK_RE = re.compile(r"\[[^\]]*\]\((?:<([^>]+)>|([^)\s]+))(?:\s+\"[^\"]*\")?\)")
INLINE_CODE_RE = re.compile(r"`[^`\n]+`")
FENCE_OPEN_RE = re.compile(r"^[ ]{0,3}(`{3,}|~{3,})(.*)$")
HEADING_RE = re.compile(r"^#{1,6}\s+(.+?)\s*$")
BLOCK_SCALARS = {"|", ">", "|-", ">-", "|+", ">+"}
BANNER_COMMENT_RE = re.compile(r"^\s*#\s*[-=*]{4,}")
COMMENT_EXEMPT_PREFIXES = ("workflows/learning/", ".git/", ".archive/")
SCAN_SKIP_DIRS = {".git", ".archive", ".venv", "venv", "node_modules", "__pycache__", "orca_plugin"}


def parse_frontmatter(text: str) -> dict[str, str] | None:
    lines = text.splitlines()
    if not lines or lines[0].strip() != "---":
        return None
    end = None
    for idx in range(1, len(lines)):
        if lines[idx].strip() == "---":
            end = idx
            break
    if end is None:
        return None
    data: dict[str, str] = {}
    idx = 1
    while idx < end:
        line = lines[idx]
        if not line.strip() or line.startswith((" ", "\t", "#")) or ":" not in line:
            idx += 1
            continue
        key, _, raw_val = line.partition(":")
        key = key.strip()
        val = raw_val.strip()
        if val in BLOCK_SCALARS:
            block_lines: list[str] = []
            idx += 1
            while idx < end and (not lines[idx].strip() or lines[idx].startswith((" ", "\t"))):
                if lines[idx].strip():
                    block_lines.append(lines[idx].strip())
                idx += 1
            data[key] = " ".join(block_lines)
            continue
        data[key] = val.strip('"').strip("'")
        idx += 1
    return data


def strip_code(text: str) -> str:
    """Blank out CommonMark fenced blocks (including nested 4-backtick fences) and inline code."""
    out: list[str] = []
    fence_char = ""
    fence_len = 0
    for line in text.splitlines():
        if fence_char:
            close = re.match(rf"^[ ]{{0,3}}{re.escape(fence_char)}{{{fence_len},}}[ \t]*$", line)
            if close:
                fence_char = ""
                fence_len = 0
            out.append("")
            continue
        opened = FENCE_OPEN_RE.match(line)
        if opened:
            marker, info = opened.group(1), opened.group(2)
            # Backtick info strings cannot contain backticks per CommonMark.
            if marker[0] == "~" or "`" not in info:
                fence_char = marker[0]
                fence_len = len(marker)
                out.append("")
                continue
        out.append(INLINE_CODE_RE.sub(lambda m: " " * len(m.group(0)), line))
    return "\n".join(out)


def heading_slugs(text: str) -> set[str]:
    """Build GitHub-style heading anchors (lowercase, punctuation stripped, spaces -> hyphens)."""
    slugs: set[str] = set()
    counts: dict[str, int] = {}
    for line in strip_code(text).splitlines():
        match = HEADING_RE.match(line)
        if not match:
            continue
        title = re.sub(r"`([^`]*)`", r"\1", match.group(1)).strip()
        title = re.sub(r"\[([^\]]+)\]\([^)]+\)", r"\1", title)
        slug = re.sub(r"[^\w\u4e00-\u9fff\- ]", "", title.lower()).replace(" ", "-").strip("-")
        if not slug:
            continue
        seen = counts.get(slug, 0)
        counts[slug] = seen + 1
        slugs.add(slug if seen == 0 else f"{slug}-{seen}")
    return slugs


def _resolve_rel(base_doc: str, raw_path: str) -> str | None:
    parent = posixpath.dirname(base_doc)
    joined = posixpath.normpath(posixpath.join(parent, raw_path)) if parent else posixpath.normpath(raw_path)
    if joined.startswith("../") or joined == "..":
        return None
    return joined


def _git_index_view(root: Path) -> tuple[set[str], set[str], dict[str, str], dict[str, bytes]]:
    listed = subprocess.check_output(
        ["git", "-c", "core.quotepath=false", "ls-files", "--stage", "-z"],
        cwd=root,
    )
    paths: set[str] = set()
    dirs: set[str] = set()
    oids: dict[str, str] = {}
    for entry in listed.split(b"\0"):
        if not entry:
            continue
        meta, raw_rel = entry.split(b"\t", 1)
        rel = raw_rel.decode("utf-8")
        _mode, oid, stage = meta.decode("ascii").split(" ")
        paths.add(rel)
        if stage == "0" or rel not in oids:
            oids[rel] = oid
        parent = posixpath.dirname(rel)
        while parent and parent not in dirs:
            dirs.add(parent)
            parent = posixpath.dirname(parent)
    return paths, dirs, oids, {}


def _batch_read_blobs(root: Path, oids: dict[str, str], rels: list[str], cache: dict[str, bytes]) -> None:
    wanted_oids = sorted({oids[rel] for rel in rels if rel in oids and rel not in cache})
    if not wanted_oids:
        return
    raw = subprocess.run(
        ["git", "cat-file", "--batch"],
        input=("".join(f"{oid}\n" for oid in wanted_oids)).encode("ascii"),
        capture_output=True,
        cwd=root,
        check=True,
    ).stdout
    by_oid: dict[str, bytes] = {}
    pos = 0
    for oid in wanted_oids:
        nl = raw.index(b"\n", pos)
        header = raw[pos:nl].decode("ascii")
        pos = nl + 1
        if header.endswith(" missing"):
            continue
        _actual_oid, _kind, size_s = header.rsplit(" ", 2)
        size = int(size_s)
        by_oid[oid] = raw[pos : pos + size]
        pos += size + 1
    for rel in rels:
        if rel not in cache and rel in oids and oids[rel] in by_oid:
            cache[rel] = by_oid[oids[rel]]


def _walk_py_files(root: Path) -> list[str]:
    found: list[str] = []
    for cur, dirs, files in os.walk(root):
        dirs[:] = sorted(d for d in dirs if d not in SCAN_SKIP_DIRS)
        rel_dir = Path(cur).relative_to(root).as_posix()
        for name in files:
            if name.endswith(".py"):
                found.append(name if rel_dir == "." else f"{rel_dir}/{name}")
    found.sort()
    return found


def check_repo(root: Path = ROOT, *, use_index: bool = False) -> list[str]:
    errors: list[str] = []
    index_paths: set[str] | None = None
    index_dirs: set[str] = set()
    index_oids: dict[str, str] = {}
    index_cache: dict[str, bytes] = {}
    if use_index:
        index_paths, index_dirs, index_oids, index_cache = _git_index_view(root)
        preload = [
            rel
            for rel in index_paths
            if rel in ALWAYS_ON_BUDGETS or rel.lower().endswith(".md") or rel.endswith(".py")
        ]
        _batch_read_blobs(root, index_oids, preload, index_cache)

    def exists(rel: str) -> bool:
        if index_paths is not None:
            norm = rel.rstrip("/")
            return norm in index_paths or norm in index_dirs
        return (root / rel).exists()

    def is_file(rel: str) -> bool:
        if index_paths is not None:
            return rel in index_paths
        return (root / rel).is_file()

    def read_bytes(rel: str) -> bytes:
        if index_paths is not None:
            if rel not in index_cache:
                index_cache[rel] = subprocess.check_output(["git", "show", f":{rel}"], cwd=root)
            return index_cache[rel]
        return (root / rel).read_bytes()

    def read_text(rel: str) -> str:
        return read_bytes(rel).decode("utf-8-sig")

    for rel, limit in ALWAYS_ON_BUDGETS.items():
        if not is_file(rel):
            continue
        size = len(read_bytes(rel))
        if size > limit:
            errors.append(
                f"{rel}: {size} B 超过常驻预算 {limit} B；"
                "把可机检规则转成检查、专项细则下沉到 references/ 后删旧文"
            )

    skill_dirs: list[str] = []
    if index_paths is not None:
        seen_names: set[str] = set()
        for rel in sorted(index_paths):
            parts = rel.split("/")
            depth = DEPTH.get(parts[0])
            if depth and len(parts) == depth + 1 and parts[-1] == "SKILL.md":
                name = parts[-2]
                if name.casefold() in seen_names:
                    errors.append(f"重名技能 {name}")
                    continue
                seen_names.add(name.casefold())
                skill_dirs.append("/".join(parts[:-1]))
    else:
        try:
            skill_dirs = [p.relative_to(root).as_posix() for p in discover(root)]
        except ValueError as exc:
            return [*errors, str(exc)]

    link_docs: list[str] = [rel for rel in DOC_PATHS if is_file(rel)]
    seen_docs = set(link_docs)

    def add_doc(rel: str) -> None:
        if rel not in seen_docs and is_file(rel):
            seen_docs.add(rel)
            link_docs.append(rel)

    for skill_dir in skill_dirs:
        skill_md = f"{skill_dir}/SKILL.md"
        add_doc(skill_md)
        fm = parse_frontmatter(read_text(skill_md))
        dir_name = posixpath.basename(skill_dir)
        if fm is None:
            errors.append(f"{skill_md}: 缺少有效 YAML frontmatter（须含 --- 包裹的 name 和 description）")
        else:
            if fm.get("name") != dir_name:
                errors.append(f"{skill_md}: frontmatter name={fm.get('name')!r} 与目录名 {dir_name!r} 不一致")
            if not fm.get("description"):
                errors.append(f"{skill_md}: frontmatter 缺少非空 description")

        ref_prefix = f"{skill_dir}/references/"
        if index_paths is not None:
            for rel in sorted(index_paths):
                if rel.startswith(ref_prefix) and rel.lower().endswith(".md"):
                    add_doc(rel)
        else:
            ref_dir = root / skill_dir / "references"
            if ref_dir.is_dir():
                for ref in sorted(ref_dir.rglob("*.md")):
                    add_doc(ref.relative_to(root).as_posix())

    slug_cache: dict[str, set[str]] = {}

    def get_slugs(rel: str) -> set[str]:
        if rel not in slug_cache:
            slug_cache[rel] = heading_slugs(read_text(rel))
        return slug_cache[rel]

    for rel_doc in link_docs:
        cleaned = strip_code(read_text(rel_doc))
        for lineno, line in enumerate(cleaned.splitlines(), 1):
            for match in LINK_RE.finditer(line):
                target = match.group(1) or match.group(2)
                if target.lower().startswith(EXTERNAL_PREFIXES):
                    continue
                if target.startswith("#"):
                    anchor = urllib.parse.unquote(target[1:]).lower()
                    if anchor and anchor not in get_slugs(rel_doc):
                        errors.append(f"{rel_doc}:{lineno}: 页内锚点失效 -> {target}")
                    continue
                path_raw, has_hash, anchor_raw = target.partition("#")
                path_part = urllib.parse.unquote(path_raw.split("?", 1)[0])
                if not path_part:
                    continue
                resolved = _resolve_rel(rel_doc, path_part)
                if resolved is None or not exists(resolved):
                    errors.append(f"{rel_doc}:{lineno}: 本地链接失效 -> {target}")
                    continue
                if has_hash and anchor_raw and is_file(resolved) and resolved.lower().endswith(".md"):
                    anchor = urllib.parse.unquote(anchor_raw).lower()
                    if anchor and anchor not in get_slugs(resolved):
                        errors.append(f"{rel_doc}:{lineno}: 标题锚点失效 -> {target}")

    py_files = (
        sorted(rel for rel in index_paths if rel.endswith(".py"))
        if index_paths is not None
        else _walk_py_files(root)
    )
    for rel_py in py_files:
        if rel_py.startswith(COMMENT_EXEMPT_PREFIXES) or not is_file(rel_py):
            continue
        for lineno, line in enumerate(read_text(rel_py).splitlines(), 1):
            if BANNER_COMMENT_RE.match(line):
                errors.append(
                    f"{rel_py}:{lineno}: 非 learning 层禁止分隔横幅注释；"
                    "直接删除，若逻辑过长请拆函数"
                )

    return errors


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--index", action="store_true", help="检查 Git 暂存区而非工作区（供 pre-commit 使用）")
    args = parser.parse_args(argv)
    errors = check_repo(ROOT, use_index=args.index)
    if errors:
        for err in errors:
            print(f"[FAIL] {err}", file=sys.stderr)
        print(f"[check_structure] 失败 {len(errors)} 项", file=sys.stderr)
        return 1
    mode = "暂存区" if args.index else "工作区"
    print(f"[check_structure] {mode}通过（预算、SKILL frontmatter、本地链接与锚点均有效）")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
