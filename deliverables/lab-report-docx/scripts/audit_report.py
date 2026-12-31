#!/usr/bin/env python3
"""源稿静态自检：章节结构、文风、代码行宽、图与图注配对、图片文件存在性。

用法：
    python audit_report.py <源稿.md> [--chapters 章1,章2] [--strict]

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

H1_EXP = re.compile(r"^#\s+(实验[一二三四五六七八九十\d]+)\s+(.+)$")
CAPTION = re.compile(r"^\*{0,2}图\s*(R\d+-\d+[a-z]?)\s*[\u3000 ]")
IMG = re.compile(r"^!\[(.*?)\]\((.*?)\)\s*$")
INLINE_CODE = re.compile(r"`[^`]+`")
C_LANGS = {"c", "cpp", "c++", "h", "hpp"}


def disp_width(s):
    return sum(2 if ord(c) > 127 else 1 for c in s.expandtabs(4))


def _iter_blocks(lines):
    """逐行标注上下文状态，避免 COVER/多行注释/代码块误触发文风与图片检查。"""
    in_cover = False
    in_comment = False
    in_code = False
    lang = ""
    for i, line in enumerate(lines, 1):
        s = line.strip()
        if in_cover:
            if "COVER-->" in s:
                in_cover = False
            continue
        if in_comment:
            if "-->" in s:
                in_comment = False
            continue
        if in_code:
            if s.startswith("```"):
                in_code = False
                lang = ""
                continue
            yield i, line, "code", lang
            continue
        if s.startswith("<!--COVER"):
            if "COVER-->" not in s:
                in_cover = True
            continue
        if s.startswith("<!--"):
            if "-->" not in s:
                in_comment = True
            continue
        if s.startswith("```"):
            in_code = True
            lang = s.strip("`").strip().split()[0].lower() if s.strip("`").strip() else ""
            continue
        yield i, line, "prose", ""


def audit(path, chapters=None):
    expected_chapters = list(chapters) if chapters is not None else CHAPTERS
    if not os.path.isfile(path):
        raise SystemExit(f"找不到源稿：{path}")
    with open(path, encoding="utf-8") as f:
        lines = f.read().splitlines()
    base = os.path.dirname(os.path.abspath(path))
    errors, warns, notes = [], [], []

    classified = list(_iter_blocks(lines))
    h1_titles = []
    got = []
    for i, line, kind, _ in classified:
        if kind != "prose":
            continue
        s = line.strip()
        if s.startswith("# "):
            m = H1_EXP.match(s)
            if m:
                h1_titles.append(m.group(1))
            elif re.match(r"^#\s+实验", s):
                errors.append(f"标题[L{i}] 一级标题格式无效（应为「# 实验X 名称」）：{s}")
        elif s.startswith("## "):
            got.append(s[3:])

    if not h1_titles and not any(e.startswith("标题[") for e in errors):
        errors.append("缺少一级标题「# 实验X 名称」")
    elif len(h1_titles) > 1:
        notes.append(f"合订稿含 {len(h1_titles)} 个实验标题：{'、'.join(h1_titles)}")

    for idx, name in enumerate(expected_chapters, 1):
        label = CN_NUM[idx - 1] if idx <= len(CN_NUM) else str(idx)
        hit = [g for g in got if name in g]
        if not hit:
            errors.append(f"缺章节：{label}、{name}")
        elif not hit[0].startswith(label):
            warns.append(f"章节序号与顺序不符：{hit[0]}（应为「{label}、{name}」）")

    prose_rows = [(i, line) for i, line, kind, _ in classified if kind == "prose"]
    prose_index = {pos: (i, line.strip()) for pos, (i, line, k, _) in enumerate(classified) if k == "prose"}
    seen = set()
    order = []
    by_report = {}

    for pos, (i, line, kind, lang) in enumerate(classified):
        if kind == "code":
            if lang in C_LANGS:
                w = disp_width(line.rstrip())
                if w > 78:
                    warns.append(f"代码[L{i}] 行宽 {w} 列 > 78，会顶出灰底框：{line.rstrip()[:40]}")
            continue

        s = line.strip()
        if not s:
            continue
        if not s.startswith("#"):
            plain = INLINE_CODE.sub("", s)
            for w in BANNED:
                if w in plain:
                    errors.append(f"文风[L{i}] 禁用词「{w}」：{s[:50]}")
            for w in SOFT:
                if w in plain:
                    warns.append(f"文风[L{i}] 疑似口语「{w}」：{s[:50]}")
            if re.search(r'"[^"\n]{2,}"', plain):
                notes.append(f"直引号[L{i}] 半角 \" 已由脚本自动转中文弯引号（散文段），可不改")

        if re.search(r"【截图|待贴|待截图|TODO|XXX", s):
            warns.append(f"占位[L{i}] 未回填：{s[:50]}")

        m = IMG.match(s)
        if m:
            _alt, rel = m.groups()
            fp = os.path.normpath(os.path.join(base, rel.replace("\\", "/")))
            if not os.path.isfile(fp):
                errors.append(f"图片[L{i}] 文件不存在：{rel}（成品会渲染成灰色占位）")
            nxt_pos = pos + 1
            while nxt_pos < len(classified):
                nxt_entry = prose_index.get(nxt_pos)
                if nxt_entry is None:
                    break
                nxt = nxt_entry[1]
                if not nxt or IMG.match(nxt):
                    nxt_pos += 1
                    continue
                break
            nxt_text = prose_index[nxt_pos][1] if nxt_pos in prose_index else ""
            if not CAPTION.match(nxt_text):
                errors.append(f"图片[L{i}] 组末缺图注行（应为 **图 RX-NN　说明**，紧跟最后一张图）")

        m = CAPTION.match(s)
        if m:
            rid = m.group(1)
            order.append(rid)
            if rid in seen:
                errors.append(f"图号[L{i}] 重复：{rid}（编号须全局唯一）")
            seen.add(rid)
            rm = re.match(r"(R\d+)-(\d+)", rid)
            if rm:
                by_report.setdefault(rm.group(1), set()).add(int(rm.group(2)))

    for rep, nums in sorted(by_report.items()):
        gaps = [n for n in range(1, max(nums) + 1) if n not in nums]
        if gaps:
            warns.append(f"图号跳号（{rep}）：缺 {gaps}（截图清单里可能删过条目）")

    words = sum(disp_width(line) for _, line in prose_rows if line.strip()) // 2
    print(f"源稿：{path}")
    print(f"规模：约 {words} 字，图注 {len(order)} 条，实验标题 {len(h1_titles)} 个")
    for tag, items in (("ERROR", errors), ("WARN", warns), ("NOTE", notes)):
        if not items:
            continue
        print(f"\n{tag} ({len(items)}):")
        limit = 8 if tag == "NOTE" else len(items)
        for x in items[:limit]:
            print("  -", x)
        if len(items) > limit:
            print(f"  … 其余 {len(items) - limit} 条同类略")
    status = "有 ERROR，需修改" if errors else ("有 warning，建议核对" if warns else "通过")
    print(f"\n结论：{status}")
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
