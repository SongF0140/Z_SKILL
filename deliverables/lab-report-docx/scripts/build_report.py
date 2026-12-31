#!/usr/bin/env python3
"""课程实验报告：Markdown 源稿 -> 按固定模板版式的 Word。

用法：
    python build_report.py <源稿.md> <输出.docx> [--template 模板.docx] [--cover-trim 1]

模板查找顺序：--template 参数 > 环境变量 LAB_REPORT_TEMPLATE > 技能内 assets/template-A4-cover.docx

源稿约定见 references/01-源稿格式与版式.md，核心三条：
  1. 文件头 <!--COVER ... COVER--> 提供封面字段；
  2. 一级标题 `# 实验一 名称`，二级 `## 一、实验目的`；
  3. 图片行在前、图注行在后，连续图片行自动左右并排。
"""
import argparse
import os
import re

from docx import Document
from docx.enum.table import WD_TABLE_ALIGNMENT
from docx.enum.text import WD_ALIGN_PARAGRAPH, WD_BREAK
from docx.image.exceptions import (
    InvalidImageStreamError,
    UnexpectedEndOfFileError,
    UnrecognizedImageError,
)
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.shared import Cm, Pt, RGBColor

SKILL_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DEFAULT_TEMPLATE = os.path.join(SKILL_DIR, "assets", "template-A4-cover.docx")

IMAGE_ERRORS = (OSError, ValueError, InvalidImageStreamError, UnexpectedEndOfFileError, UnrecognizedImageError)
CAPTION_LINE = re.compile(r"^\*{0,2}图\s*(R\d+-\d+[a-z]?)")
FIG_ID = re.compile(r"图\s*(R\d+-\d+[a-z]?)")
IMG_LINE = re.compile(r"^!\[(.*?)\]\((.*?)\)\s*$")
H1_EXP = re.compile(r"^#\s+(实验[一二三四五六七八九十\d]+)\s+(.+)$")
CODE_SPAN = re.compile(r"`[^`]+`")
BOLD_SPAN = re.compile(r"(\*\*.+?\*\*)")

_TBLPR_ORDER = ("tblStyle", "tblpPr", "tblOverlap", "bidiVisual", "tblStyleRowBandSize",
                "tblStyleColBandSize", "tblW", "jc", "tblCellSpacing", "tblInd",
                "tblBorders", "shd", "tblLayout", "tblCellMar", "tblLook")
_PPR_ORDER = ("pStyle", "keepNext", "keepLines", "pageBreakBefore", "framePr",
              "widowControl", "numPr", "suppressLineNumbers", "pBdr", "shd",
              "tabs", "suppressAutoHyphens", "kinsoku", "wordWrap", "overflowPunct",
              "topLinePunct", "autoSpaceDE", "autoSpaceDN", "bidi", "adjustRightInd",
              "snapToGrid", "spacing", "ind", "contextualSpacing", "mirrorIndents",
              "suppressOverlap", "jc", "textDirection", "textAlignment", "textboxTightWrap",
              "outlineLvl", "divId", "cnfStyle", "rPr")
_CN = "零一二三四五六七八九"


def _insert_ordered(parent, child, order):
    tag = child.tag.rsplit("}", 1)[-1]
    for old in parent.findall(child.tag):
        parent.remove(old)
    rank = order.index(tag) if tag in order else len(order)
    for idx, existing in enumerate(list(parent)):
        etag = existing.tag.rsplit("}", 1)[-1]
        erank = order.index(etag) if etag in order else len(order)
        if erank > rank:
            parent.insert(idx, child)
            return
    parent.append(child)


def set_run(run, size=12, bold=None, underline=None, east="宋体", ascii_font=None, color=None):
    """字体三件套：size/bold + w:eastAsia（只设 run.font.name 中文不生效）"""
    run.font.size = Pt(size)
    if bold is not None:
        run.font.bold = bold
    if underline is not None:
        run.font.underline = underline
    if color is not None:
        run.font.color.rgb = color
    ascii_font = ascii_font or east
    run.font.name = ascii_font
    rpr = run._element.get_or_add_rPr()
    rfonts = rpr.find(qn("w:rFonts"))
    if rfonts is None:
        rfonts = OxmlElement("w:rFonts")
        rpr.insert(0, rfonts)
    rfonts.set(qn("w:ascii"), ascii_font)
    rfonts.set(qn("w:hAnsi"), ascii_font)
    rfonts.set(qn("w:eastAsia"), east)


def set_para(p, align=None, line=None, rule="auto", indent_chars=None):
    pf = p.paragraph_format
    if align is not None:
        p.alignment = align
    if line is not None:
        pf.line_spacing = Pt(line) if rule == "exact" else line
    if indent_chars:
        ppr = p._p.get_or_add_pPr()
        ind = OxmlElement("w:ind")
        ind.set(qn("w:firstLineChars"), str(int(indent_chars * 100)))
        ind.set(qn("w:firstLine"), str(int(indent_chars * 241)))
        _insert_ordered(ppr, ind, _PPR_ORDER)


def shade(p, fill="F2F2F2"):
    ppr = p._p.get_or_add_pPr()
    shd = OxmlElement("w:shd")
    shd.set(qn("w:val"), "clear")
    shd.set(qn("w:fill"), fill)
    _insert_ordered(ppr, shd, _PPR_ORDER)


def keep_with_next(p):
    ppr = p._p.get_or_add_pPr()
    if ppr.find(qn("w:keepNext")) is None:
        _insert_ordered(ppr, OxmlElement("w:keepNext"), _PPR_ORDER)


def clear_runs(p):
    for r in list(p._p.findall(qn("w:r"))):
        p._p.remove(r)


def cn_num(n):
    if n <= 9:
        return _CN[n]
    if n == 10:
        return "十"
    if n < 20:
        return "十" + _CN[n % 10]
    if n < 100:
        return _CN[n // 10] + "十" + (_CN[n % 10] if n % 10 else "")
    return str(n)


def build_fig_map(lines):
    """按图注出现顺序建 内部编号(R1-03a) -> 序号 映射；正文与图注共用"""
    fig, k = {}, 0
    for line in lines:
        m = CAPTION_LINE.match(line.strip())
        if m and m.group(1) not in fig:
            k += 1
            fig[m.group(1)] = k
    return fig


def renumber(text, fig_map=None):
    mapping = fig_map or {}

    def rep(m):
        n = mapping.get(m.group(1))
        return f"图{cn_num(n)}" if n else m.group(0)

    t = FIG_ID.sub(rep, text)
    return re.sub(r"(图[一二三四五六七八九十]+)[ \t]+(?=[\u4e00-\u9fa5（])", r"\1", t)


def _quotes(t):
    return re.sub(r'"([^"\n]{1,120})"', "\u201c\\1\u201d", t)


def _emit_segment(p, text, codes, token_split_re, token_idx_re, *, bold=False, size=12, east="宋体", color=None):
    for part in token_split_re.split(text):
        if not part:
            continue
        m = token_idx_re.fullmatch(part)
        if m:
            r = p.add_run(codes[int(m.group(1))])
            set_run(r, size=size - 1.5, bold=True if bold else None, east=east, ascii_font="Consolas", color=color)
        else:
            r = p.add_run(part)
            set_run(r, size=size, bold=True if bold else None, east=east, color=color)


def add_inline(p, text, size=12, east="宋体", color=None, fig_map=None):
    """处理 **加粗** 与 `行内代码`；只对散文做图号重编与弯引号转换。"""
    codes = []
    marker = "\x00LABCODE"
    while marker in text:
        marker += "_"

    def stash(match):
        idx = len(codes)
        codes.append(match.group(0)[1:-1])
        return f"{marker}{idx}\x00"

    masked = CODE_SPAN.sub(stash, text)
    masked = _quotes(renumber(masked, fig_map))
    token_split_re = re.compile(rf"({re.escape(marker)}\d+\x00)")
    token_idx_re = re.compile(rf"{re.escape(marker)}(\d+)\x00")

    for seg in BOLD_SPAN.split(masked):
        if not seg:
            continue
        if seg.startswith("**") and seg.endswith("**") and len(seg) >= 4:
            _emit_segment(p, seg[2:-2], codes, token_split_re, token_idx_re, bold=True, size=size, east=east, color=color)
        else:
            _emit_segment(p, seg, codes, token_split_re, token_idx_re, bold=False, size=size, east=east, color=color)


def parse_cover(md_text):
    m = re.search(r"<!--COVER(.*?)COVER-->", md_text, re.DOTALL)
    if not m:
        raise SystemExit("源稿缺少 <!--COVER ... COVER--> 块，见 references/01-源稿格式与版式.md")
    lines = [line.strip() for line in m.group(1).strip().splitlines() if line.strip()]

    sub_line = next((line for line in lines if "实验报告" in line), "")
    name_line = next((line for line in lines if line.startswith("《") and "实验报告" not in line), "")
    exp_name = name_line.strip("《》").strip()

    mnum = re.search(r"实验报告\s*[（(]\s*实?验?\s*([一二三四五六七八九十]+|\d+)\s*[）)]", sub_line)
    num = mnum.group(1) if mnum else "一"

    mcourse = re.match(r"《(.+?)》", sub_line)
    course = mcourse.group(1) if mcourse else ""

    kv_re = re.compile(r"([\u4e00-\u9fa5]{2,6})\s*[：:]\s*(.+?)(?=\s+[\u4e00-\u9fa5]{2,6}\s*[：:]|$)")
    info = {}
    for line in lines:
        if line.startswith("《"):
            continue
        for key, val in kv_re.findall(line):
            info[key] = val.strip()
    return exp_name, num, course, info


INFO_LABEL = re.compile(r"^(\s*[\u4e00-\u9fa5](?:\s*[\u4e00-\u9fa5]){1,5})\s*[：:]")


def find_para(paras, pred, start=0):
    for i in range(start, len(paras)):
        if pred(paras[i]):
            return i
    return -1


def setup_cover(doc, exp_name, num, course, info, cover_trim=1):
    """按文本特征定位封面段，替换内容并清掉模板旧骨架。

    不写死段落下标：模板换版本时下标会移位，而「写实验名称」「写实验序号」
    「年 月 日」这些特征文字稳定存在。
    """
    paras = doc.paragraphs
    i_name = find_para(paras, lambda p: "写实验名称" in p.text or (
        "《" in p.text and "实验报告" not in p.text and p.runs
        and p.runs[0].font.size and p.runs[0].font.size.pt >= 30))
    i_sub = find_para(paras, lambda p: "写实验序号" in p.text or (
        "实验报告" in p.text and p.runs and p.runs[0].font.size
        and 20 <= p.runs[0].font.size.pt <= 28), start=max(i_name, 0))
    if i_name < 0 or i_sub < 0:
        raise SystemExit("模板中找不到封面「实验名称」或「实验报告（序号）」段落，请确认模板文件是否正确")
    i_date = find_para(paras, lambda p: re.search(r"年.{0,8}月.{0,8}日", p.text), start=i_sub + 1)
    if i_date < 0:
        raise SystemExit("模板中找不到封面日期段落（需含「年 月 日」）")

    p = paras[i_name]
    clear_runs(p)
    set_run(p.add_run(f"《{exp_name}》"), size=36, bold=True)

    p = paras[i_sub]
    clear_runs(p)
    sub = f"《{course}》实验报告（{num}）" if course else f"实验报告（{num}）"
    set_run(p.add_run(sub), size=24, bold=True)

    for idx in range(i_sub + 1, i_date):
        p = paras[idx]
        m = INFO_LABEL.match(p.text)
        if not m:
            continue
        label = p.text[: p.text.index("：") + 1] if "：" in p.text else f"{m.group(1)}："
        key = re.sub(r"\s+", "", m.group(1))
        value = info.get(key, "")
        clear_runs(p)
        set_run(p.add_run(label), size=14)
        set_run(p.add_run(f"  {value}  " if value else " " * 8), size=14, underline=True)

    p_date = paras[i_date]
    clear_runs(p_date)
    set_para(p_date, align=WD_ALIGN_PARAGRAPH.CENTER, line=1.5)
    d = info.get("日期", "")
    m = re.match(r"(\d{4})\s*年\s*(\d{1,2})\s*月\s*(\d{1,2})\s*日", d)
    text = f"{m.group(1)} 年 {m.group(2)} 月 {m.group(3)} 日" if m else d
    set_run(p_date.add_run(text), size=14)
    p_date.add_run().add_break(WD_BREAK.PAGE)

    # w:sectPr 是 OOXML 页面设置节点，必须保留
    body = doc.element.body
    for el in list(body)[list(body).index(p_date._p) + 1:]:
        if el.tag == qn("w:sectPr"):
            continue
        body.remove(el)

    for _ in range(max(0, cover_trim)):
        prev = p_date._p.getprevious()
        while prev is not None and prev.tag != qn("w:p"):
            prev = prev.getprevious()
        if prev is None:
            break
        if "".join(prev.itertext()).strip() or prev.find(".//" + qn("w:drawing")) is not None:
            break
        prev.getparent().remove(prev)


def pic_size_cm(path, max_w=14.0, max_h=18.0):
    """只算宽度交给 Word 等比缩放；竖长截图（h/w>0.85）限高 11cm，避免独占一页"""
    floor_w = min(4.0, max_w)
    try:
        from docx.image.image import Image

        img = Image.from_file(path)
        w, h = img.px_width, img.px_height
        dpi = img.horz_dpi or 96
        wc = w / dpi * 2.54
    except IMAGE_ERRORS:
        return max_w
    if wc <= 0 or h <= 0:
        return max_w
    wc = min(wc, max_w)
    hc = wc * h / w
    cap_h = 11.0 if h / w > 0.85 else max_h
    if hc > cap_h:
        wc = cap_h * w / h
    return max(wc, floor_w)


def add_picture_para(container, path, alt, max_w, reuse_first=False):
    # 表格单元格自带一个空段，直接复用，否则每格多出空行把版面撑长
    p = container.paragraphs[0] if reuse_first else container.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p.paragraph_format.line_spacing = 1.0
    if os.path.isfile(path):
        try:
            p.add_run().add_picture(path, width=Cm(pic_size_cm(path, max_w=max_w)))
        except IMAGE_ERRORS as exc:
            raise SystemExit(f"图片无法读取或格式不支持：{path}（{exc}）") from exc
    else:
        p.paragraph_format.line_spacing = 1.5
        set_run(p.add_run(f"【待截图：{alt}】"), size=12, color=RGBColor(0x80, 0x80, 0x80))
    keep_with_next(p)
    return p


def set_table_borders(tbl, val="single", sz=6, color="808080"):
    """模板往往没有 'Table Grid' 样式，直接写 tblBorders，不依赖样式表"""
    tblPr = tbl._tbl.tblPr
    borders = OxmlElement("w:tblBorders")
    for edge in ("top", "left", "bottom", "right", "insideH", "insideV"):
        el = OxmlElement(f"w:{edge}")
        el.set(qn("w:val"), val)
        if val != "none":
            el.set(qn("w:sz"), str(sz))
            el.set(qn("w:space"), "0")
            el.set(qn("w:color"), color)
        borders.append(el)
    _insert_ordered(tblPr, borders, _TBLPR_ORDER)


def _set_fixed_table_width(tbl, total_cm=16.0):
    tbl.alignment = WD_TABLE_ALIGNMENT.CENTER
    tblPr = tbl._tbl.tblPr
    width = OxmlElement("w:tblW")
    width.set(qn("w:type"), "dxa")
    width.set(qn("w:w"), str(int(total_cm / 2.54 * 1440)))
    _insert_ordered(tblPr, width, _TBLPR_ORDER)
    layout = OxmlElement("w:tblLayout")
    layout.set(qn("w:type"), "fixed")
    _insert_ordered(tblPr, layout, _TBLPR_ORDER)


def add_table(doc, rows, fig_map=None):
    head, body = rows[0], rows[1:]
    tbl = doc.add_table(rows=1 + len(body), cols=len(head))
    try:
        tbl.style = "Table Grid"
    except KeyError:
        set_table_borders(tbl)
    _set_fixed_table_width(tbl, 16.0)
    col_w = Cm(16.0 / len(head))
    for row in tbl.rows:
        for cell in row.cells:
            cell.width = col_w
    for j, cell_text in enumerate(head):
        p = tbl.rows[0].cells[j].paragraphs[0]
        p.alignment = WD_ALIGN_PARAGRAPH.CENTER
        add_inline(p, cell_text, size=10.5, fig_map=fig_map)
        for r in p.runs:
            r.font.bold = True
    for i, row in enumerate(body, start=1):
        for j in range(len(head)):
            p = tbl.rows[i].cells[j].paragraphs[0]
            add_inline(p, row[j] if j < len(row) else "", size=10.5, fig_map=fig_map)
    doc.add_paragraph()
    return tbl


def _body_para(doc):
    p = doc.add_paragraph()
    set_para(p, line=25, rule="exact", indent_chars=2)
    return p


def _pic_path(src_dir, rel):
    return os.path.normpath(os.path.join(src_dir, rel.replace("\\", "/")))


def build(md_path, out_path, template=None, cover_trim=1, break_per_exp=False):
    if not os.path.isfile(md_path):
        raise SystemExit(f"找不到源稿：{md_path}")
    with open(md_path, encoding="utf-8") as f:
        md = f.read()

    exp_name, num, course, info = parse_cover(md)
    body_md = re.sub(r"<!--COVER.*?COVER-->\n?", "", md, flags=re.DOTALL)
    lines = body_md.splitlines()
    fig_map = build_fig_map(lines)
    if fig_map:
        print("图号映射:", ", ".join(f"{k}->{cn_num(v)}" for k, v in fig_map.items()))
    else:
        print("图号映射: 无图注行（图注行需写作 **图 RX-NN　说明**）")

    src_dir = os.path.dirname(os.path.abspath(md_path))
    doc = Document(template or DEFAULT_TEMPLATE)
    setup_cover(doc, exp_name, num, course, info, cover_trim=cover_trim)

    i, n = 0, len(lines)
    exp_seen = 0
    in_comment = False
    while i < n:
        s = lines[i].strip()
        if in_comment:
            if "-->" in s:
                in_comment = False
            i += 1
            continue
        if s.startswith("<!--"):
            in_comment = "-->" not in s
            i += 1
            continue
        if not s or s.startswith("-->"):
            i += 1
            continue

        m = H1_EXP.match(s)
        if m:
            name = re.sub(r"[（(]\s*(教材[^）)]*|\d+\s*学时)\s*[）)]", "", m.group(2)).strip()
            title = f"{m.group(1)}  {name}（{info.get('学时', '2')}学时）"
            p = doc.add_paragraph()
            set_para(p, line=1.5)
            if break_per_exp and exp_seen:
                p.paragraph_format.page_break_before = True
            exp_seen += 1
            set_run(p.add_run(title), size=15, bold=True)
            i += 1
            continue

        m = re.match(r"^#{2,4}\s+(.+)$", s)
        if m:
            p = _body_para(doc)
            set_run(p.add_run(m.group(1).strip()), size=12, bold=True)
            i += 1
            continue

        if s.startswith("```"):
            i += 1
            while i < n and not lines[i].strip().startswith("```"):
                code = lines[i].rstrip()
                p = doc.add_paragraph()
                pf = p.paragraph_format
                pf.line_spacing = 1.0
                pf.space_before = Pt(0)
                pf.space_after = Pt(0)
                shade(p)
                ind = OxmlElement("w:ind")
                ind.set(qn("w:left"), "240")
                _insert_ordered(p._p.get_or_add_pPr(), ind, _PPR_ORDER)
                set_run(p.add_run(code if code.strip() else " "), size=9, ascii_font="Consolas")
                i += 1
            i += 1
            continue

        if s.startswith("|") and i + 1 < n and re.match(r"^\|[\s:|-]+\|?$", lines[i + 1].strip()):
            rows = []

            def cells(line):
                return [c.strip() for c in line.strip().strip("|").split("|")]

            rows.append(cells(lines[i]))
            i += 2
            while i < n and lines[i].strip().startswith("|"):
                rows.append(cells(lines[i]))
                i += 1
            add_table(doc, rows, fig_map=fig_map)
            continue

        m = IMG_LINE.match(s)
        if m:
            pics = [m.groups()]
            while True:
                j = i + 1
                while j < n and not lines[j].strip():
                    j += 1
                m2 = IMG_LINE.match(lines[j].strip()) if j < n else None
                if not m2:
                    break
                pics.append(m2.groups())
                i = j
            if len(pics) == 1:
                add_picture_para(doc, _pic_path(src_dir, pics[0][1]), pics[0][0], 14.0)
            else:
                max_w = 7.2 if len(pics) == 2 else 15.0 / len(pics)
                tbl = doc.add_table(rows=1, cols=len(pics))
                tbl.autofit = False
                set_table_borders(tbl, val="none")
                _set_fixed_table_width(tbl, 16.0)
                for k, (alt, rel) in enumerate(pics):
                    cell = tbl.rows[0].cells[k]
                    cell.width = Cm(16.0 / len(pics))
                    add_picture_para(cell, _pic_path(src_dir, rel), alt, max_w, reuse_first=True)
            i += 1
            continue

        if re.match(r"^-{3,}$", s):
            i += 1
            continue

        m = re.match(r"^(\d+)\.\s+(.*)$", s)
        if m:
            add_inline(_body_para(doc), f"{m.group(1)}、{m.group(2)}", fig_map=fig_map)
            i += 1
            continue

        m = re.match(r"^[-*+]\s+(.*)$", s)
        if m:
            add_inline(_body_para(doc), f"•  {m.group(1)}", fig_map=fig_map)
            i += 1
            continue

        p = _body_para(doc)
        if CAPTION_LINE.match(s):
            p.paragraph_format.keep_together = True
        add_inline(p, s, fig_map=fig_map)
        i += 1

    os.makedirs(os.path.dirname(os.path.abspath(out_path)), exist_ok=True)
    doc.save(out_path)
    print("saved:", out_path)
    return out_path


def main():
    ap = argparse.ArgumentParser(description="Markdown 源稿 -> 实验报告 Word")
    ap.add_argument("src", help="源稿 md")
    ap.add_argument("out", help="输出 docx")
    ap.add_argument("--template", default=os.environ.get("LAB_REPORT_TEMPLATE"),
                    help="模板 docx（默认用技能内 assets/template-A4-cover.docx）")
    ap.add_argument("--cover-trim", type=int, default=1,
                    help="封面标题折行后需删掉的空段落数，默认 1；标题折三行时用 2")
    ap.add_argument("--break-before-experiment", action="store_true",
                    help="合订稿里每个「# 实验X」另起一页（默认不插分页，保持与历史成品一致）")
    args = ap.parse_args()
    template = args.template or DEFAULT_TEMPLATE
    if not os.path.isfile(template):
        raise SystemExit(f"模板不存在: {template}\n用 --template 指定，或把模板放到 assets/template-A4-cover.docx")
    build(args.src, args.out, template=template, cover_trim=args.cover_trim,
          break_per_exp=args.break_before_experiment)


if __name__ == "__main__":
    main()
