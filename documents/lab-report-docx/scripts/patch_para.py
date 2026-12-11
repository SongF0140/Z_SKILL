#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""docx 定点替换：只改指定段落，保留字体（宋体 12pt / Consolas 10.5）、粗体、缩进与行距。

为什么不用重生成：用户手改过的成品一旦整体重建就被覆盖。定点替换是唯一安全的改法。

用法：
    python patch_para.py <docx> --list 关键词          # 先定位段落下标
    python patch_para.py <docx> patches.json          # {"159": "新文本，支持 `行内代码` 与 **加粗**"}

改前请先备份：cp <docx> <docx>.bak
"""
import argparse
import json
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import build_report as br  # noqa: E402  复用 add_inline，保证与生成脚本同款格式

from docx import Document  # noqa: E402


def list_paras(doc, kw=None):
    for i, p in enumerate(doc.paragraphs):
        t = p.text.strip()
        if not t:
            continue
        if kw and kw not in t:
            continue
        print("{:4d}  {}".format(i, t[:70]))


def main():
    ap = argparse.ArgumentParser(description="docx 段落定点替换")
    ap.add_argument("docx")
    ap.add_argument("patches", nargs="?", help="JSON 文件：{段落下标: 新文本}")
    ap.add_argument("--list", dest="kw", nargs="?", const="", help="列出段落下标，可带关键词过滤")
    ap.add_argument("--dry-run", action="store_true")
    args = ap.parse_args()

    if not os.path.exists(args.docx):
        raise SystemExit("找不到文件: " + args.docx)
    doc = Document(args.docx)

    if args.kw is not None:
        list_paras(doc, args.kw)
        return 0
    if not args.patches:
        raise SystemExit("需要 patches.json，或用 --list 先定位段落下标")

    with open(args.patches, encoding="utf-8") as f:
        patches = json.load(f)

    for key, text in patches.items():
        idx = int(key)
        if idx >= len(doc.paragraphs):
            raise SystemExit("段落下标越界: {}（共 {} 段）".format(idx, len(doc.paragraphs)))
        p = doc.paragraphs[idx]
        old = p.text
        for r in list(p.runs):
            r._element.getparent().remove(r._element)
        br.add_inline(p, text)
        print("[{}] {} -> {}".format(idx, old[:26].replace("\n", " "), p.text[:26]))

    if args.dry_run:
        print("dry-run，未写入")
        return 0
    doc.save(args.docx)
    print("saved", args.docx)
    return 0


if __name__ == "__main__":
    sys.exit(main())
