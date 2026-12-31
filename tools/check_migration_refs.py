"""Read-only scanner for legacy paths (slash, URL-encoded, split Python literals) and broken file:/// URLs."""
from __future__ import annotations

import argparse
import os
import re
import sys
import urllib.parse
from pathlib import Path

TEXT_SUFFIXES = {
    ".md", ".py", ".json", ".yml", ".yaml", ".toml", ".txt", ".sh", ".ps1", ".cmd", ".js", ".ts",
}
SKIP_DIRS = {".git", "__pycache__", "node_modules", ".venv", "venv", ".ruff_cache"}
FILE_URL_RE = re.compile(r"file://(/+[^)\s>\"'`\]]+)")
WINDOWS_DRIVE_PREFIX_RE = re.compile(r"^/+[A-Za-z]:/")
WINDOWS_DRIVE_TARGET_RE = re.compile(r"^[A-Za-z]:/")
TRAILING_URL_PUNCT = ".,;:!?。，；："


def _file_url_target(raw_path: str) -> str:
    cleaned = raw_path.rstrip(TRAILING_URL_PUNCT)
    stripped = cleaned.lstrip("/")
    if not stripped:
        return ""
    if WINDOWS_DRIVE_PREFIX_RE.match(cleaned):
        base = stripped
    else:
        base = "/" + stripped
    return urllib.parse.unquote(base.split("#", 1)[0].split("?", 1)[0])


def _is_other_platform_path(target: str) -> bool:
    if os.name == "nt":
        return target.startswith("/")
    return bool(WINDOWS_DRIVE_TARGET_RE.match(target))


def _build_patterns(legacy_paths: list[str]) -> list[tuple[str, re.Pattern[str]]]:
    patterns: list[tuple[str, re.Pattern[str]]] = []
    for raw in legacy_paths:
        parts = [p for p in raw.replace("\\", "/").strip("/").split("/") if p]
        if len(parts) < 2:
            raise ValueError(f"legacy path needs at least two segments: {raw!r}")
        joined = r"[/\\]".join(re.escape(p) for p in parts)
        patterns.append((raw, re.compile(joined, re.IGNORECASE)))
        split_lit = r"""['"]\s*(?:/|,)\s*['"]""".join(re.escape(p) for p in parts)
        patterns.append((f"{raw} (split)", re.compile(rf"""['"]{split_lit}['"]""")))
        if len(parts) == 2:
            patterns.append(
                (
                    f"{raw} (path-split)",
                    re.compile(rf"""['"]{re.escape(parts[0])}['"]\s*\)\s*/\s*['"]{re.escape(parts[1])}['"]"""),
                )
            )
    return patterns


def scan_roots(
    roots: list[Path],
    legacy_paths: list[str],
    *,
    exclude_prefixes: tuple[str, ...] = (),
    url_root_prefix: str = "",
) -> list[str]:
    patterns = _build_patterns(legacy_paths)
    any_legacy_re = (
        re.compile("|".join(f"(?:{pat.pattern})" for _, pat in patterns), re.IGNORECASE)
        if patterns
        else None
    )
    norm_excludes = tuple(e.replace("\\", "/").rstrip("/") for e in exclude_prefixes)
    raw_prefix = url_root_prefix.replace("\\", "/").casefold()
    prefix_cf = "/" if raw_prefix == "/" else raw_prefix.rstrip("/")
    hits: list[str] = []

    for root in roots:
        for cur, dirs, files in os.walk(root):
            dirs[:] = sorted(d for d in dirs if d not in SKIP_DIRS)
            for name in sorted(files):
                path = Path(cur) / name
                if path.suffix.lower() not in TEXT_SUFFIXES:
                    continue
                rel = path.relative_to(root).as_posix()
                if any(rel == ex or rel.startswith(ex + "/") or name == ex for ex in norm_excludes):
                    continue
                text = path.read_text(encoding="utf-8-sig", errors="ignore")
                has_url = "file://" in text
                has_pct = "%" in text
                if not has_url and not has_pct and (any_legacy_re is None or not any_legacy_re.search(text)):
                    continue
                for lineno, raw_line in enumerate(text.splitlines(), 1):
                    if any_legacy_re is not None:
                        decoded_line = urllib.parse.unquote(raw_line) if ("%" in raw_line) else raw_line
                        if any_legacy_re.search(decoded_line):
                            for label, pat in patterns:
                                if pat.search(decoded_line):
                                    hits.append(f"{path}:{lineno}: legacy ref {label}")
                    if has_url and "file://" in raw_line:
                        for match in FILE_URL_RE.finditer(raw_line):
                            target = _file_url_target(match.group(1))
                            if not target:
                                continue
                            target_norm = target.replace("\\", "/").casefold()
                            if prefix_cf:
                                if prefix_cf == "/":
                                    if not target_norm.startswith("/"):
                                        continue
                                elif target_norm != prefix_cf and not target_norm.startswith(prefix_cf + "/"):
                                    continue
                            elif _is_other_platform_path(target):
                                continue
                            if not Path(target).exists():
                                hits.append(f"{path}:{lineno}: broken file URL -> {target}")
    return hits


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", action="append", required=True, help="Root directory to scan (repeatable)")
    parser.add_argument("--legacy", action="append", default=[], help="Old relative path like engineering/foo")
    parser.add_argument("--exclude", action="append", default=[], help="Relative prefix or filename to skip")
    parser.add_argument("--url-prefix", default="", help="Only verify file:/// URLs under this drive/path prefix")
    args = parser.parse_args(argv)

    try:
        hits = scan_roots(
            [Path(r) for r in args.root],
            args.legacy,
            exclude_prefixes=tuple(args.exclude),
            url_root_prefix=args.url_prefix,
        )
    except ValueError as exc:
        print(f"[check_migration_refs] {exc}", file=sys.stderr)
        return 1

    if hits:
        for hit in hits:
            print(f"[FAIL] {hit}", file=sys.stderr)
        print(f"[check_migration_refs] 发现 {len(hits)} 处风险引用", file=sys.stderr)
        return 1
    print("[check_migration_refs] 通过（无旧路径残留或失效 file:/// 链接）")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
