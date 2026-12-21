"""Audit Word (.docx) lab reports against humanizer-zh AI-tell rules."""
from __future__ import annotations

import argparse
import re
import sys
from pathlib import Path

try:
    import docx
except ImportError:
    print("ERROR: python-docx is required (pip install python-docx)", file=sys.stderr)
    sys.exit(2)

HARD_PATTERNS = re.compile(
    r"(不仅[^，。；\n]{0,20}更是|至关重要|深入探讨|无缝|赋能|标志着|彰显|"
    r"总而言之|综上所述|通过本次实验|收获|体会|心得|让我|使我|我们|"
    r"一目了然|巧妙|扎实|彻底|完美|全面验证|充分验证|稳健|显著|助力|夯实)"
)
WARN_PATTERNS = re.compile(r"(——|闭环|权衡|悄悄|极高)")


def audit_docx(path: Path) -> tuple[int, int]:
    doc = docx.Document(str(path))
    hard_hits = 0
    warn_hits = 0
    for idx, p in enumerate(doc.paragraphs):
        text = p.text.strip()
        if not text:
            continue
        h = HARD_PATTERNS.findall(text)
        w = WARN_PATTERNS.findall(text)
        if h:
            hard_hits += len(h)
            print(f"  [ERROR] {path.name} P{idx}: {h} -> {text[:80]}")
        if w:
            warn_hits += len(w)
            print(f"  [WARN]  {path.name} P{idx}: {w} -> {text[:80]}")

    print(
        f"[REPORT] {path.name}: paras={len(doc.paragraphs)}, "
        f"tables={len(doc.tables)}, imgs={len(doc.inline_shapes)}, "
        f"errors={hard_hits}, warnings={warn_hits}"
    )
    return hard_hits, warn_hits


def main() -> int:
    parser = argparse.ArgumentParser(description="Audit .docx lab report(s) for AI-sounding Chinese phrasing.")
    parser.add_argument("target", help="Path to a .docx file or directory")
    args = parser.parse_args()

    target = Path(args.target)
    files = [target] if target.is_file() else sorted(target.glob("*.docx"))
    if not files:
        print(f"No .docx files found under {target}")
        return 1

    total_err = 0
    total_warn = 0
    for f in files:
        e, w = audit_docx(f)
        total_err += e
        total_warn += w

    print(f"\nSUMMARY: files={len(files)}, errors={total_err}, warnings={total_warn}")
    return 1 if total_err else 0


if __name__ == "__main__":
    sys.exit(main())
