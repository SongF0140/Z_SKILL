"""In-place targeted text replacement for .docx lab reports.

Preserves existing paragraph styles, runs, tables, and embedded images.

Usage:
  python patch_report_docx.py report.docx --list
  python patch_report_docx.py report.docx --json edits.json

edits.json format:
  [
    {"old": "原文本片段", "new": "替换后文本"}
  ]
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

try:
    import docx
except ImportError:
    print("ERROR: python-docx is required (pip install python-docx)", file=sys.stderr)
    sys.exit(2)


def list_paragraphs(path: Path) -> int:
    doc = docx.Document(str(path))
    for i, p in enumerate(doc.paragraphs):
        t = p.text.strip()
        if t:
            print(f"[P{i:03d}] {t}")
    return 0


def apply_edits(path: Path, edits_path: Path) -> int:
    edits = json.loads(edits_path.read_text(encoding="utf-8"))
    doc = docx.Document(str(path))
    applied = 0
    missing = 0

    for item in edits:
        old = item["old"]
        new = item["new"]
        found = False
        for p in doc.paragraphs:
            if old in p.text:
                in_run = False
                for r in p.runs:
                    if old in r.text:
                        r.text = r.text.replace(old, new)
                        in_run = True
                        break
                if not in_run and p.runs:
                    merged = p.text.replace(old, new)
                    p.runs[0].text = merged
                    for r in p.runs[1:]:
                        r.text = ""
                found = True
                applied += 1
                break
        if not found:
            print(f"[WARN] Not found: {old[:50]}", file=sys.stderr)
            missing += 1

    if applied:
        doc.save(str(path))
    print(f"Applied {applied}/{len(edits)} edit(s) to {path} (missing={missing}).")
    return 1 if missing else 0


def main() -> int:
    parser = argparse.ArgumentParser(description="List or patch paragraphs in a .docx report in place.")
    parser.add_argument("docx_path", help="Target .docx file")
    group = parser.add_mutually_exclusive_group(required=True)
    group.add_argument("--list", action="store_true", help="List non-empty paragraphs with indices")
    group.add_argument("--json", help="Path to JSON file containing [{old, new}, ...] replacements")
    args = parser.parse_args()

    target = Path(args.docx_path)
    if args.list:
        return list_paragraphs(target)
    return apply_edits(target, Path(args.json))


if __name__ == "__main__":
    sys.exit(main())
