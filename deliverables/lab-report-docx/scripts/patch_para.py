#!/usr/bin/env python3
"""docx 定点替换：只改指定段落文本，保留段落缩进与行距（run 使用默认正文格式，不做图号重编）。

为什么不用重生成：用户手改过的成品一旦整体重建就被覆盖。定点替换是唯一安全的局部改法。
含图片、分页符、超链接或域代码的段落会拒绝覆写；写入采用同目录临时文件原子替换。

用法：
    python patch_para.py <docx> --list 关键词          # 先定位段落下标
    python patch_para.py <docx> patches.json          # {"159": "新文本，支持 `行内代码` 与 **加粗**"}

改前请先备份：cp <docx> <docx>.bak
"""
import argparse
import json
import os
import sys
import tempfile

from docx import Document
from docx.oxml.ns import qn

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import build_report as br

_PROTECTED_TAGS = ("w:drawing", "w:hyperlink", "w:fldChar", "w:fldSimple")


def list_paras(doc, kw=None):
    for i, p in enumerate(doc.paragraphs):
        t = p.text.strip()
        if not t:
            continue
        if kw and kw not in t:
            continue
        print(f"{i:4d}  {t[:70]}")


def _protected_reason(p):
    for tag in _PROTECTED_TAGS:
        if p._p.find(f".//{qn(tag)}") is not None:
            return tag
    for br_el in p._p.findall(f".//{qn('w:br')}"):
        if br_el.get(qn("w:type")) == "page":
            return "w:br[page]"
    return None


def main():
    ap = argparse.ArgumentParser(description="docx 段落定点替换")
    ap.add_argument("docx")
    ap.add_argument("patches", nargs="?", help="JSON 文件：{段落下标: 新文本}")
    ap.add_argument("--list", dest="kw", nargs="?", const="", help="列出段落下标，可带关键词过滤")
    ap.add_argument("--dry-run", action="store_true")
    args = ap.parse_args()

    if not os.path.isfile(args.docx):
        raise SystemExit(f"找不到文件: {args.docx}")
    doc = Document(args.docx)

    if args.kw is not None:
        list_paras(doc, args.kw)
        return 0
    if not args.patches:
        raise SystemExit("需要 patches.json，或用 --list 先定位段落下标")
    if not os.path.isfile(args.patches):
        raise SystemExit(f"找不到补丁文件: {args.patches}")

    with open(args.patches, encoding="utf-8") as f:
        patches = json.load(f)
    if not isinstance(patches, dict):
        raise SystemExit("patches.json 必须是 {段落下标: 新文本} 对象")

    pending = []
    for key, text in patches.items():
        if not isinstance(text, str):
            raise SystemExit(f"补丁值必须是字符串：{key!r}")
        try:
            idx = int(key)
        except (TypeError, ValueError) as exc:
            raise SystemExit(f"无效段落下标：{key!r}") from exc
        if idx < 0 or idx >= len(doc.paragraphs):
            raise SystemExit(f"段落下标越界: {idx}（有效范围 0..{len(doc.paragraphs) - 1}）")
        p = doc.paragraphs[idx]
        guard = _protected_reason(p)
        if guard:
            raise SystemExit(f"拒绝覆写段落 {idx}：包含受保护元素 {guard}")
        pending.append((idx, p, text))

    for idx, p, text in pending:
        old = p.text
        br.clear_runs(p)
        br.add_inline(p, text)
        print(f"[{idx}] {old[:26].replace(chr(10), ' ')} -> {p.text[:26]}")

    if args.dry_run:
        print("dry-run，未写入")
        return 0

    target = os.path.abspath(args.docx)
    fd, tmp_path = tempfile.mkstemp(prefix=".patch_", suffix=".docx", dir=os.path.dirname(target))
    os.close(fd)
    try:
        doc.save(tmp_path)
        os.replace(tmp_path, target)
    except BaseException:
        if os.path.exists(tmp_path):
            os.remove(tmp_path)
        raise
    print("saved", args.docx)
    return 0


if __name__ == "__main__":
    sys.exit(main())
