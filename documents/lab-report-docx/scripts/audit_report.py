#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""源稿静态自检：章节结构、文风、代码行宽、图与图注配对、图片文件存在性。

用法：
    python audit_report.py <源稿.md> [--strict]

退出码：0 通过（可能含 warning）；1 有 ERROR；--strict 时 warning 也算失败。
"""
import argparse
import os
import re
import sys

CHAPTERS = ["实验目的", "实验准备", "实验器材", "实验内容",
            "软件流程与代码分析", "实验步骤与结果", "实验总结"]
CN_NUM = "一二三四五六七八九十"

BANNED = ["体会", "感受", "收获", "心得", "让我", "使我", "我们", "我觉得", "我认为",
          "真正", "巧妙", "扎实", "记下了", "学到了", "踩过的坑", "一目了然",
          "写起来", "说实话", "不得不说", "简单来说"]
SOFT = ["技巧", "意外", "难点", "其实", "显然", "非常", "十分"]

CAPTION = re.compile(r"^\*{0,2}图\s*(R\d+-\d+[a-z]?)\s*[\u3000 ]")
IMG = re.compile(r"^!\[(.*?)\]\((.*?)\)\s*$")


def disp_width(s):
    return sum(2 if ord(c) > 127 else 1 for c in s)


def audit(path, chapters=None):
    expected_chapters = list(chapters) if chapters is not None else CHAPTERS
    with open(path, encoding="utf-8") as f:
        lines = f.read().splitlines()
    base = os.path.dirname(os.path.abspath(path))
    errors, warns, notes = [], [], []

    h1 = [(i, l) for i, l in enumerate(lines) if re.match(r"^#\s+实验", l.strip())]
    if not h1:
        errors.append("缺少一级标题「# 实验X 名称」")
    elif len(h1) > 1:
        notes.append("合订稿含 {} 个实验标题：{}".format(
            len(h1), "、".join(re.match(r"^#\s+(实验[^\s]+)", l.strip()).group(1) for _, l in h1)))
    chapters_found = [(i, l) for i, l in enumerate(lines) if l.strip().startswith("## ")]
    got = [l.strip()[3:] for _, l in chapters_found]
    for idx, name in enumerate(expected_chapters, 1):
        label = CN_NUM[idx - 1] if idx <= len(CN_NUM) else str(idx)
        hit = [g for g in got if name in g]
        if not hit:
            errors.append("缺章节：{}、{}".format(label, name))
        elif not hit[0].startswith(label):
            warns.append("章节序号与顺序不符：{}（应为「{}、{}」）".format(hit[0], label, name))

    in_code = False
    for i, line in enumerate(lines, 1):
        s = line.strip()
        if s.startswith("```"):
            in_code = not in_code
            continue
        if in_code or s.startswith("<!--") or s.startswith("#"):
            continue
        for w in BANNED:
            if w in s:
                errors.append("文风[L{}] 禁用词「{}」：{}".format(i, w, s[:50]))
        for w in SOFT:
            if w in s:
                warns.append("文风[L{}] 疑似口语「{}」：{}".format(i, w, s[:50]))
        if re.search(r'"[^"\n]{2,}"', s):
            notes.append("直引号[L{}] 半角 \" 已由脚本自动转中文弯引号（散文段），可不改".format(i))

    in_code, lang = False, ""
    for i, line in enumerate(lines, 1):
        s = line.rstrip()
        if s.strip().startswith("```"):
            if not in_code:
                in_code, lang = True, s.strip().strip("`")
            else:
                in_code = False
            continue
        if in_code and lang.startswith("c") and disp_width(s) > 78:
            warns.append("代码[L{}] 行宽 {} 列 > 78，会顶出灰底框：{}".format(i, disp_width(s), s[:40]))

    seen, order = set(), []
    for i, line in enumerate(lines, 1):
        s = line.strip()
        m = IMG.match(s)
        if m:
            alt, rel = m.groups()
            fp = os.path.normpath(os.path.join(base, rel))
            if not os.path.exists(fp):
                errors.append("图片[L{}] 文件不存在：{}（成品会渲染成灰色占位）".format(i, rel))
            j = i
            while j < len(lines):
                nxt = lines[j].strip()
                if not nxt or IMG.match(nxt):
                    j += 1
                    continue
                break
            if j >= len(lines) or not CAPTION.match(lines[j].strip()):
                errors.append("图片[L{}] 组末缺图注行（应为 **图 RX-NN　说明**，紧跟最后一张图）".format(i))
        m = CAPTION.match(s)
        if m:
            rid = m.group(1)
            order.append(rid)
            if rid in seen:
                errors.append("图号[L{}] 重复：{}（编号须全局唯一）".format(i, rid))
            seen.add(rid)

    if order:
        nums = sorted({int(re.match(r"R(\d+)-(\d+)", r).group(2)) for r in order})
        gaps = [n for n in range(1, max(nums) + 1) if n not in nums]
        if gaps:
            warns.append("图号跳号：缺 {}（截图清单里可能删过条目）".format(gaps))

    for i, line in enumerate(lines, 1):
        if re.search(r"【截图|待贴|待截图|TODO|XXX", line) and not line.strip().startswith("<!--"):
            warns.append("占位[L{}] 未回填：{}".format(i, line.strip()[:50]))

    words = sum(disp_width(l) for l in lines if l.strip()) // 2
    print("源稿：{}".format(path))
    print("规模：约 {} 字，图注 {} 条，实验标题 {} 个".format(words, len(order), len(h1)))
    for tag, items in (("ERROR", errors), ("WARN", warns), ("NOTE", notes)):
        if not items:
            continue
        print("\n{} ({}):".format(tag, len(items)))
        limit = 8 if tag == "NOTE" else len(items)
        for x in items[:limit]:
            print("  -", x)
        if len(items) > limit:
            print("  … 其余 {} 条同类略".format(len(items) - limit))
    print("\n结论：{}".format("有 ERROR，需修改" if errors else ("有 warning，建议核对" if warns else "通过")))
    return errors, warns, notes


def main():
    ap = argparse.ArgumentParser(description="实验报告源稿静态自检")
    ap.add_argument("src")
    ap.add_argument("--chapters", default="", help="逗号分隔的自定义二级章节名，默认使用工科七章")
    ap.add_argument("--strict", action="store_true", help="warning 也视为失败")
    args = ap.parse_args()
    custom = [c.strip() for c in re.split(r"[,，]", args.chapters) if c.strip()] or None
    errors, warns, _ = audit(args.src, chapters=custom)
    if errors or (args.strict and warns):
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
