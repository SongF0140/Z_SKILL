"""ppt-craft 确定性演示文稿工具链。

子命令：
  init <dir> --title "..." [--theme blueprint-blue]
  inspect-template <file.pptx>
  check <deck.json> [--mode draft|final] [--strict]
  build <deck.json> --out <dir> [--mode draft|final] [--svg] [--template <file.pptx>] [--layout-index 6]
  audit <out_dir> [--render-pptx]
"""
from __future__ import annotations

import argparse
import contextlib
import html
import json
import re
import sys
import xml.etree.ElementTree as ET
import zipfile
from pathlib import Path
from typing import Any

from lxml import etree
from pptx import Presentation
from pptx.chart.data import CategoryChartData
from pptx.dml.color import RGBColor
from pptx.enum.chart import XL_CHART_TYPE, XL_LEGEND_POSITION
from pptx.enum.shapes import MSO_SHAPE
from pptx.enum.text import MSO_ANCHOR, PP_ALIGN
from pptx.oxml.ns import qn
from pptx.util import Inches, Pt

# 16:9 逻辑画布（px → in 按 96 dpi 映射至 13.333 × 7.5 in）
W, H = 1280, 720
MX, GAP = 48, 24
CW = W - MX * 2  # 1184
CY, CH = 120, 548  # 正文区 y=120..668
SLIDE_W_IN, SLIDE_H_IN = 13.333, 7.5
DEFAULT_FONT = "Microsoft YaHei"

THEMES: dict[str, dict[str, str]] = {
    "editorial-light": {
        "bg": "#F8FAFC",
        "surface": "#FFFFFF",
        "soft": "#EEF2FF",
        "border": "#CBD5E1",
        "primary": "#1E3A8A",
        "on_primary": "#FFFFFF",
        "accent": "#0F766E",
        "warn": "#92400E",
        "text": "#0F172A",
        "muted": "#475569",
        "cover_bg": "#0F172A",
        "cover_text": "#F8FAFC",
        "cover_muted": "#CBD5E1",
        "cover_accent": "#60A5FA",
        "chart_2": "#0F766E",
        "chart_3": "#64748B",
    },
    "blueprint-blue": {
        "bg": "#F4F7FB",
        "surface": "#FFFFFF",
        "soft": "#EFF6FF",
        "border": "#CBD5E1",
        "primary": "#1D4ED8",
        "on_primary": "#FFFFFF",
        "accent": "#0369A1",
        "warn": "#92400E",
        "text": "#0F172A",
        "muted": "#475569",
        "cover_bg": "#0F1D3D",
        "cover_text": "#F8FAFC",
        "cover_muted": "#CBD5E1",
        "cover_accent": "#60A5FA",
        "chart_2": "#0284C7",
        "chart_3": "#64748B",
    },
    "imperial-warm": {
        "bg": "#FAF7F2",
        "surface": "#FFFFFF",
        "soft": "#FDF2F2",
        "border": "#D6CFC4",
        "primary": "#991B1B",
        "on_primary": "#FFFFFF",
        "accent": "#92400E",
        "warn": "#92400E",
        "text": "#1C1917",
        "muted": "#57534E",
        "cover_bg": "#3B1313",
        "cover_text": "#FAF7F2",
        "cover_muted": "#E7DDD2",
        "cover_accent": "#F59E0B",
        "chart_2": "#B45309",
        "chart_3": "#78716C",
    },
    "midnight-stage": {
        "bg": "#0B1120",
        "surface": "#131C31",
        "soft": "#172554",
        "border": "#334155",
        "primary": "#60A5FA",
        "on_primary": "#0B1120",
        "accent": "#34D399",
        "warn": "#FBBF24",
        "text": "#F8FAFC",
        "muted": "#CBD5E1",
        "cover_bg": "#070C17",
        "cover_text": "#F8FAFC",
        "cover_muted": "#CBD5E1",
        "cover_accent": "#34D399",
        "chart_2": "#34D399",
        "chart_3": "#94A3B8",
    },
}

DRAFT_THEME: dict[str, str] = {
    "bg": "#FFFFFF",
    "surface": "#F8FAFC",
    "soft": "#F1F5F9",
    "border": "#94A3B8",
    "primary": "#334155",
    "on_primary": "#FFFFFF",
    "accent": "#475569",
    "warn": "#475569",
    "text": "#0F172A",
    "muted": "#475569",
    "cover_bg": "#F8FAFC",
    "cover_text": "#0F172A",
    "cover_muted": "#475569",
    "cover_accent": "#334155",
    "chart_2": "#64748B",
    "chart_3": "#94A3B8",
}

KNOWN_LAYOUTS = {
    "cover",
    "toc",
    "section",
    "hero_bento",
    "asymmetric_focus",
    "two_col_compare",
    "three_pillar",
    "grid_2x2",
    "arch_layers",
    "timeline",
    "native_table",
    "native_chart",
    "end_page",
}

EMOJI_RE = re.compile(
    "["
    "\U0001F300-\U0001F6FF"
    "\U0001F700-\U0001FAFF"
    "\U00002600-\U000027BF"
    "]+"
)


def luminance(hex_color: str) -> float:
    h = hex_color.lstrip("#")
    rgb_vals = [int(h[i : i + 2], 16) / 255.0 for i in (0, 2, 4)]
    lin = [c / 12.92 if c <= 0.03928 else ((c + 0.055) / 1.055) ** 2.4 for c in rgb_vals]
    return 0.2126 * lin[0] + 0.7152 * lin[1] + 0.0722 * lin[2]


def contrast_ratio(fg: str, bg: str) -> float:
    l1, l2 = sorted((luminance(fg), luminance(bg)), reverse=True)
    return (l1 + 0.05) / (l2 + 0.05)


def rgb(hex_color: str) -> RGBColor:
    h = hex_color.lstrip("#")
    return RGBColor(int(h[0:2], 16), int(h[2:4], 16), int(h[4:6], 16))


def px(v: float) -> Inches:
    return Inches(v / W * SLIDE_W_IN)


def py(v: float) -> Inches:
    return Inches(v / H * SLIDE_H_IN)


def est_units(text: str) -> float:
    total = 0.0
    for ch in text:
        if ord(ch) > 0x2E80:
            total += 1.0
        elif ch.isupper():
            total += 0.68
        elif ch.isdigit():
            total += 0.56
        elif ch.isspace():
            total += 0.3
        else:
            total += 0.52
    return total


def wrap_cjk(text: str, max_px: float, font_size_px: float) -> list[str]:
    lines: list[str] = []
    for raw in text.split("\n"):
        cur = ""
        cur_w = 0.0
        for ch in raw:
            cw = est_units(ch) * font_size_px
            if cur and cur_w + cw > max_px:
                lines.append(cur)
                cur = ch
                cur_w = cw
            else:
                cur += ch
                cur_w += cw
        lines.append(cur)
    return lines


def apply_font(run: Any, font_name: str, size_pt: float, color_hex: str, bold: bool = False) -> None:
    """同时设置 a:latin、a:ea、a:cs，避免 PowerPoint 把中文回退成宋体。"""
    run.font.name = font_name
    run.font.size = Pt(size_pt)
    run.font.bold = bold
    run.font.color.rgb = rgb(color_hex)
    rpr = run._r.get_or_add_rPr()
    for tag in ("a:ea", "a:cs"):
        el = rpr.find(qn(tag))
        if el is None:
            el = etree.SubElement(rpr, qn(tag))
        el.set("typeface", font_name)


def set_dash_border(shape: Any) -> None:
    ln = shape._element.spPr.find(qn("a:ln"))
    if ln is None:
        return
    prst = ln.find(qn("a:prstDash"))
    if prst is None:
        prst = etree.SubElement(ln, qn("a:prstDash"))
    prst.set("val", "dash")


def strip_shadow(shape: Any) -> None:
    """清除 PowerPoint 默认主题附带的立体投影（effectRef idx=2），保持现代扁平质感。"""
    shape.shadow.inherit = False
    style = shape._element.find(qn("p:style"))
    if style is not None:
        eff = style.find(qn("a:effectRef"))
        if eff is not None:
            eff.set("idx", "0")
    sp_pr = shape._element.spPr
    eff_lst = sp_pr.find(qn("a:effectLst"))
    if eff_lst is None:
        etree.SubElement(sp_pr, qn("a:effectLst"))


def add_rect(
    slide: Any,
    x: float,
    y: float,
    w: float,
    h: float,
    fill: str,
    border: str | None = None,
    border_pt: float = 1.0,
    radius: float = 0.04,
    dashed: bool = False,
) -> Any:
    shape_type = MSO_SHAPE.ROUNDED_RECTANGLE if radius > 0 else MSO_SHAPE.RECTANGLE
    shp = slide.shapes.add_shape(shape_type, px(x), py(y), px(w), py(h))
    shp.fill.solid()
    shp.fill.fore_color.rgb = rgb(fill)
    if border:
        shp.line.color.rgb = rgb(border)
        shp.line.width = Pt(border_pt)
        if dashed:
            set_dash_border(shp)
    else:
        shp.line.fill.background()
    if radius > 0 and len(shp.adjustments) > 0:
        shp.adjustments[0] = radius
    strip_shadow(shp)
    return shp


def add_tb(
    slide: Any,
    x: float,
    y: float,
    w: float,
    h: float,
    text: str,
    font_name: str,
    size_pt: float,
    color_hex: str,
    bold: bool = False,
    align: Any = PP_ALIGN.LEFT,
    valign: Any = MSO_ANCHOR.TOP,
    line_spacing: float = 1.25,
) -> Any:
    tb = slide.shapes.add_textbox(px(x), py(y), px(w), py(h))
    tf = tb.text_frame
    tf.word_wrap = True
    tf.vertical_anchor = valign
    tf.margin_left = tf.margin_right = tf.margin_top = tf.margin_bottom = Pt(2)
    for i, line in enumerate(text.split("\n")):
        p = tf.paragraphs[0] if i == 0 else tf.add_paragraph()
        p.alignment = align
        p.line_spacing = line_spacing
        run = p.add_run()
        run.text = line
        apply_font(run, font_name, size_pt, color_hex, bold=bold)
    return tb


def add_bullets(
    slide: Any,
    x: float,
    y: float,
    w: float,
    h: float,
    points: list[str],
    font_name: str,
    size_pt: float,
    color_hex: str,
    space_after_pt: float = 7.0,
) -> Any:
    tb = slide.shapes.add_textbox(px(x), py(y), px(w), py(h))
    tf = tb.text_frame
    tf.word_wrap = True
    tf.margin_left = tf.margin_right = tf.margin_top = tf.margin_bottom = Pt(2)
    for i, pt_text in enumerate(points):
        p = tf.paragraphs[0] if i == 0 else tf.add_paragraph()
        p.line_spacing = 1.25
        p.space_after = Pt(space_after_pt)
        r = p.add_run()
        r.text = f"•  {pt_text}"
        apply_font(r, font_name, size_pt, color_hex)
    return tb


def add_pill(
    slide: Any,
    x: float,
    y: float,
    w: float,
    h: float,
    label: str,
    font_name: str,
    fill: str,
    fg: str,
    border: str | None = None,
    size_pt: float = 10.5,
) -> Any:
    shp = add_rect(slide, x, y, w, h, fill, border=border, border_pt=1.0, radius=0.48)
    tf = shp.text_frame
    tf.word_wrap = False
    tf.vertical_anchor = MSO_ANCHOR.MIDDLE
    tf.margin_left = tf.margin_right = Pt(4)
    tf.margin_top = tf.margin_bottom = Pt(0)
    p = tf.paragraphs[0]
    p.alignment = PP_ALIGN.CENTER
    r = p.add_run()
    r.text = label
    apply_font(r, font_name, size_pt, fg, bold=True)
    return shp


def add_picture_fit(slide: Any, img_path: Path, x: float, y: float, w: float, h: float) -> bool:
    """按原始宽高比居中放入矩形槽位，绝不拉伸变形。"""
    if not img_path.exists():
        return False
    try:
        from PIL import Image, UnidentifiedImageError

        with Image.open(img_path) as im:
            iw, ih = im.size
        scale = min(w / iw, h / ih)
        dw, dh = iw * scale, ih * scale
        ox = x + (w - dw) / 2
        oy = y + (h - dh) / 2
        slide.shapes.add_picture(str(img_path), px(ox), py(oy), width=px(dw), height=py(dh))
        return True
    except (OSError, UnidentifiedImageError, ImportError, ValueError):
        return False


def add_placeholder(
    slide: Any,
    x: float,
    y: float,
    w: float,
    h: float,
    label: str,
    theme: dict[str, str],
    font_name: str,
) -> None:
    add_rect(slide, x, y, w, h, theme["bg"], border=theme["border"], border_pt=1.2, radius=0.04, dashed=True)
    add_tb(
        slide,
        x + 12,
        y + 12,
        w - 24,
        h - 24,
        f"[占位 · 待补真实数据或原图]\n{label}",
        font_name,
        12,
        theme["muted"],
        bold=False,
        align=PP_ALIGN.CENTER,
        valign=MSO_ANCHOR.MIDDLE,
    )


def set_notes(slide: Any, text: str) -> None:
    if text:
        ns = slide.notes_slide
        ns.notes_text_frame.text = text


def draw_chrome(
    slide: Any,
    sl: dict[str, Any],
    idx: int,
    total: int,
    deck_title: str,
    theme: dict[str, str],
    font_name: str,
    draft: bool,
) -> None:
    bg = slide.background.fill
    bg.solid()
    bg.fore_color.rgb = rgb(theme["bg"])

    eyebrow = sl.get("eyebrow", "")
    if eyebrow:
        add_tb(slide, MX, 24, CW - 200, 22, eyebrow, font_name, 10.5, theme["primary"], bold=True)

    badge = sl.get("badge", "")
    title_w = CW - 204 if badge else CW
    add_tb(slide, MX, 46, title_w, 50, sl.get("title", ""), font_name, 21, theme["text"], bold=True, valign=MSO_ANCHOR.MIDDLE, line_spacing=1.12)

    if badge:
        add_pill(
            slide,
            W - MX - 180,
            38,
            180,
            30,
            badge if not draft else "策划稿 · Wireframe",
            font_name,
            theme["soft"],
            theme["primary"],
            border=theme["primary"],
            size_pt=10,
        )

    add_rect(slide, MX, 102, CW, 1.5, theme["border"], radius=0)

    src = sl.get("source", "")
    footer_left = f"来源：{src}" if src else deck_title
    add_tb(slide, MX, 678, CW - 120, 24, footer_left, font_name, 9.5, theme["muted"], valign=MSO_ANCHOR.MIDDLE)
    add_tb(slide, W - MX - 100, 678, 100, 24, f"{idx:02d} / {total:02d}", font_name, 9.5, theme["muted"], bold=True, align=PP_ALIGN.RIGHT, valign=MSO_ANCHOR.MIDDLE)


def tone_color(tone: str, theme: dict[str, str]) -> str:
    return {"accent": theme["accent"], "warn": theme["warn"], "primary": theme["primary"]}.get(tone, theme["primary"])


def resolve_asset(deck_dir: Path, raw_path: str | None) -> Path | None:
    if not raw_path:
        return None
    p = Path(raw_path)
    return p if p.is_absolute() else (deck_dir / p)


def build_slide_pptx(
    slide: Any,
    sl: dict[str, Any],
    idx: int,
    total: int,
    deck: dict[str, Any],
    deck_dir: Path,
    theme: dict[str, str],
    draft: bool,
) -> None:
    font_name = deck.get("font", DEFAULT_FONT)
    layout = sl["layout"]
    set_notes(slide, sl.get("notes", ""))

    if layout == "cover":
        bg = slide.background.fill
        bg.solid()
        bg.fore_color.rgb = rgb(theme["cover_bg"])
        if not draft:
            add_rect(slide, 0, 0, 14, H, theme["cover_accent"], radius=0)
            add_rect(slide, 960, 0, 320, H, theme["primary"] if theme["cover_bg"] != theme["primary"] else theme["soft"], radius=0)
            # 装饰几何块（避免喧宾夺主）
            add_rect(slide, 1020, 150, 200, 200, theme["cover_bg"], border=theme["cover_accent"], border_pt=1.5, radius=0.08)
            add_rect(slide, 1070, 200, 150, 220, theme["cover_bg"], border=theme["cover_muted"], border_pt=1.0, radius=0.08)
        else:
            add_rect(slide, MX, MX, CW, H - MX * 2, theme["bg"], border=theme["border"], border_pt=1.2, radius=0.02, dashed=True)

        eyebrow = sl.get("eyebrow", "")
        if eyebrow:
            add_pill(
                slide,
                84,
                138,
                min(340, max(160, est_units(eyebrow) * 14 + 44)),
                32,
                eyebrow,
                font_name,
                theme["soft"] if draft else theme["cover_accent"],
                theme["primary"] if draft else theme["cover_bg"],
                border=theme["border"] if draft else None,
                size_pt=11,
            )
        add_tb(slide, 84, 198, 840, 170, sl.get("title", deck.get("title", "")), font_name, 38, theme["cover_text"], bold=True, line_spacing=1.18)
        add_rect(slide, 84, 386, 86, 5, theme["cover_accent"], radius=0.4)
        if sl.get("subtitle"):
            add_tb(slide, 84, 412, 810, 88, sl["subtitle"], font_name, 16, theme["cover_muted"], line_spacing=1.35)
        meta = deck.get("meta", {})
        cols = [
            ("汇报人", meta.get("speaker", "待填写")),
            ("日期", meta.get("date", "待填写")),
            ("单位", meta.get("org", "待填写")),
        ]
        for ci, (k, v) in enumerate(cols):
            cx = 84 + ci * 270
            add_tb(slide, cx, 578, 250, 22, k, font_name, 10, theme["cover_muted"], bold=True)
            add_tb(slide, cx, 602, 250, 30, str(v), font_name, 12.5, theme["cover_text"])
        return

    if layout == "section":
        bg = slide.background.fill
        bg.solid()
        bg.fore_color.rgb = rgb(theme["cover_bg"])
        add_rect(slide, 0, H - 10, W, 10, theme["cover_accent"], radius=0)
        add_tb(slide, 96, 156, 300, 120, sl.get("num", f"{idx:02d}"), font_name, 72, theme["cover_accent"], bold=True)
        add_tb(slide, 96, 290, 1020, 120, sl.get("title", ""), font_name, 34, theme["cover_text"], bold=True, line_spacing=1.2)
        if sl.get("subtitle"):
            add_tb(slide, 96, 424, 900, 76, sl["subtitle"], font_name, 16, theme["cover_muted"])
        add_tb(slide, W - MX - 100, 668, 100, 24, f"{idx:02d} / {total:02d}", font_name, 10, theme["cover_muted"], align=PP_ALIGN.RIGHT)
        return

    if layout == "end_page":
        draw_chrome(slide, sl, idx, total, deck["title"], theme, font_name, draft)
        actions = sl.get("actions", [])
        if actions:
            n = len(actions)
            cw = (CW - GAP * (n - 1)) / n
            for i, act in enumerate(actions):
                ax = MX + i * (cw + GAP)
                add_rect(slide, ax, 180, cw, 310, theme["surface"], border=theme["border"], border_pt=1.2)
                add_pill(slide, ax + 28, 212, 60, 28, act.get("num", f"0{i+1}"), font_name, theme["primary"], theme["on_primary"], size_pt=10.5)
                add_tb(slide, ax + 28, 258, cw - 56, 54, act.get("title", ""), font_name, 17, theme["text"], bold=True)
                add_tb(slide, ax + 28, 322, cw - 56, 130, act.get("desc", ""), font_name, 13, theme["muted"], line_spacing=1.35)
        if sl.get("contact"):
            add_rect(slide, MX, 534, CW, 86, theme["soft"], border=theme["primary"], border_pt=1.0)
            add_tb(slide, MX + 32, 534, CW - 64, 86, sl["contact"], font_name, 14, theme["text"], bold=True, valign=MSO_ANCHOR.MIDDLE)
        return

    # 其他标准内容页统一页眉页脚
    draw_chrome(slide, sl, idx, total, deck["title"], theme, font_name, draft)

    if layout == "toc":
        items = sl.get("items", [])
        cols = 2 if len(items) >= 4 else 1
        rows = (len(items) + cols - 1) // cols
        cw = (CW - GAP * (cols - 1)) / cols
        rh = min(160, (CH - GAP * max(0, rows - 1)) / max(1, rows))
        start_y = CY + max(0, (CH - (rh * rows + GAP * max(0, rows - 1))) / 2)
        for i, item in enumerate(items):
            r, c = divmod(i, cols)
            ix = MX + c * (cw + GAP)
            iy = start_y + r * (rh + GAP)
            add_rect(slide, ix, iy, cw, rh, theme["surface"], border=theme["border"], border_pt=1.2)
            add_tb(slide, ix + 28, iy + 22, 80, 56, item.get("num", f"{i+1:02d}"), font_name, 30, theme["primary"], bold=True)
            add_tb(slide, ix + 114, iy + 24, cw - 140, 38, item.get("title", ""), font_name, 17, theme["text"], bold=True)
            add_tb(slide, ix + 114, iy + 68, cw - 140, rh - 84, item.get("desc", ""), font_name, 12.5, theme["muted"])
        return

    if layout == "hero_bento":
        hero = sl.get("hero", {})
        focus = sl.get("focus", {})
        bottom = sl.get("bottom", [])
        # Top row (760 + 400)
        add_rect(slide, MX, CY, 760, 280, theme["surface"], border=theme["border"], border_pt=1.2)
        if hero.get("placeholder"):
            add_placeholder(slide, MX + 24, CY + 24, 712, 232, hero.get("value", "核心指标待补"), theme, font_name)
        else:
            add_tb(slide, MX + 32, CY + 24, 696, 26, hero.get("label", ""), font_name, 12.5, theme["muted"], bold=True)
            add_tb(slide, MX + 32, CY + 54, 696, 78, str(hero.get("value", "")), font_name, 44, theme["primary"], bold=True)
            if hero.get("delta"):
                add_pill(slide, MX + 32, CY + 138, 136, 30, str(hero["delta"]), font_name, theme["primary"], theme["on_primary"], size_pt=10.5)
            add_tb(slide, MX + 32, CY + 182, 696, 82, hero.get("body", ""), font_name, 13, theme["text"], line_spacing=1.35)

        fx = MX + 760 + GAP
        add_rect(slide, fx, CY, 400, 280, theme["soft"], border=theme["primary"], border_pt=1.2)
        add_tb(slide, fx + 26, CY + 22, 348, 24, focus.get("label", ""), font_name, 11.5, theme["primary"], bold=True)
        add_tb(slide, fx + 26, CY + 48, 348, 42, focus.get("headline", ""), font_name, 20, theme["text"], bold=True)
        add_bullets(slide, fx + 26, CY + 98, 348, 130, focus.get("points", []), font_name, 12.5, theme["text"], space_after_pt=6)
        if focus.get("badge"):
            add_pill(slide, fx + 26, CY + 234, 184, 28, focus["badge"], font_name, theme["primary"], theme["on_primary"], size_pt=10)

        # Bottom row
        if bottom:
            nb = len(bottom)
            bw = (CW - GAP * (nb - 1)) / nb
            by = CY + 280 + GAP
            for i, card in enumerate(bottom):
                bx = MX + i * (bw + GAP)
                add_rect(slide, bx, by, bw, 244, theme["surface"], border=theme["border"], border_pt=1.2)
                if not draft:
                    add_rect(slide, bx + 26, by + 18, 44, 5, tone_color(card.get("tone", "primary"), theme), radius=0.45)
                if card.get("placeholder"):
                    add_placeholder(slide, bx + 20, by + 34, bw - 40, 190, card.get("note", "指标待补"), theme, font_name)
                else:
                    add_tb(slide, bx + 26, by + 32, bw - 52, 26, card.get("label", ""), font_name, 12.5, theme["muted"], bold=True)
                    add_tb(slide, bx + 26, by + 64, bw - 52, 68, str(card.get("value", "")), font_name, 34, theme["text"], bold=True)
                    add_tb(slide, bx + 26, by + 144, bw - 52, 82, card.get("note", ""), font_name, 12.5, theme["muted"], line_spacing=1.32)
        return

    if layout == "asymmetric_focus":
        rev = bool(sl.get("reverse"))
        main_w, side_w = 760, 400
        main_x = MX + side_w + GAP if rev else MX
        side_x = MX if rev else MX + main_w + GAP
        main = sl.get("main", {})
        side = sl.get("side", {})

        add_rect(slide, main_x, CY, main_w, CH, theme["surface"], border=theme["border"], border_pt=1.2)
        if main.get("label"):
            add_tb(slide, main_x + 28, CY + 24, main_w - 56, 26, main["label"], font_name, 12, theme["primary"], bold=True)
        if main.get("title"):
            add_tb(slide, main_x + 28, CY + 52, main_w - 56, 42, main["title"], font_name, 19, theme["text"], bold=True)
        body_top = CY + (104 if main.get("title") else 58)
        body_h = CH - (body_top - CY) - 24
        if main.get("placeholder"):
            add_placeholder(slide, main_x + 28, body_top, main_w - 56, body_h, main.get("caption", "主内容待补"), theme, font_name)
        elif main.get("image"):
            if draft:
                add_placeholder(slide, main_x + 28, body_top, main_w - 56, body_h, f"原图槽位：{main['image']}", theme, font_name)
            else:
                img_p = resolve_asset(deck_dir, main["image"])
                ok = img_p is not None and add_picture_fit(slide, img_p, main_x + 28, body_top, main_w - 56, body_h - 28)
                if not ok:
                    add_placeholder(slide, main_x + 28, body_top, main_w - 56, body_h, f"图片缺失：{main['image']}", theme, font_name)
                elif main.get("caption"):
                    add_tb(slide, main_x + 28, body_top + body_h - 22, main_w - 56, 22, main["caption"], font_name, 10.5, theme["muted"], align=PP_ALIGN.CENTER)
        else:
            add_bullets(slide, main_x + 28, body_top, main_w - 56, body_h, main.get("points", []), font_name, 13.5, theme["text"], space_after_pt=10)

        add_rect(slide, side_x, CY, side_w, CH, theme["soft"], border=theme["primary"], border_pt=1.2)
        if side.get("label"):
            add_tb(slide, side_x + 26, CY + 26, side_w - 52, 24, side["label"], font_name, 11.5, theme["primary"], bold=True)
        if side.get("value"):
            add_tb(slide, side_x + 26, CY + 58, side_w - 52, 72, str(side["value"]), font_name, 38, theme["primary"], bold=True)
        pt_top = CY + (146 if side.get("value") else 62)
        if side.get("title"):
            add_tb(slide, side_x + 26, pt_top, side_w - 52, 38, side["title"], font_name, 17, theme["text"], bold=True)
            pt_top += 46
        add_bullets(slide, side_x + 26, pt_top, side_w - 52, CH - (pt_top - CY) - 26, side.get("points", []), font_name, 12.5, theme["text"], space_after_pt=8)
        return

    if layout == "two_col_compare":
        has_take = bool(sl.get("takeaway"))
        card_h = 462 if has_take else CH
        col_w = 580
        for ci, (key, is_soft) in enumerate((("left", False), ("right", True))):
            col = sl.get(key, {})
            cx = MX + ci * (col_w + GAP)
            add_rect(
                slide,
                cx,
                CY,
                col_w,
                card_h,
                theme["soft"] if is_soft else theme["surface"],
                border=theme["primary"] if is_soft else theme["border"],
                border_pt=1.3 if is_soft else 1.1,
            )
            add_tb(slide, cx + 30, CY + 26, col_w - 60, 24, col.get("label", ""), font_name, 11.5, theme["primary"] if is_soft else theme["muted"], bold=True)
            add_tb(slide, cx + 30, CY + 56, col_w - 60, 44, col.get("title", ""), font_name, 19, theme["text"], bold=True)
            add_rect(slide, cx + 30, CY + 108, col_w - 60, 1.5, theme["border"], radius=0)
            add_bullets(slide, cx + 30, CY + 130, col_w - 60, card_h - 154, col.get("points", []), font_name, 13.5, theme["text"], space_after_pt=12)
        if sl.get("vs"):
            add_pill(slide, W / 2 - 22, CY + card_h / 2 - 22, 44, 44, "VS", font_name, theme["primary"], theme["on_primary"], size_pt=11)
        if has_take:
            add_rect(slide, MX, CY + card_h + 20, CW, 66, theme["soft"], border=theme["primary"], border_pt=1.2)
            add_tb(slide, MX + 28, CY + card_h + 20, CW - 56, 66, sl["takeaway"], font_name, 13.5, theme["text"], bold=True, valign=MSO_ANCHOR.MIDDLE)
        return

    if layout == "three_pillar":
        pillars = sl.get("pillars", [])
        has_take = bool(sl.get("takeaway"))
        card_h = 472 if has_take else CH
        n = max(1, len(pillars))
        cw = (CW - GAP * (n - 1)) / n
        for i, pl in enumerate(pillars):
            px_i = MX + i * (cw + GAP)
            add_rect(slide, px_i, CY, cw, card_h, theme["surface"], border=theme["border"], border_pt=1.2)
            add_pill(slide, px_i + 26, CY + 26, 56, 28, pl.get("num", f"0{i+1}"), font_name, theme["primary"], theme["on_primary"], size_pt=10.5)
            add_tb(slide, px_i + 26, CY + 68, cw - 52, 48, pl.get("title", ""), font_name, 17, theme["text"], bold=True)
            add_bullets(slide, px_i + 26, CY + 126, cw - 52, card_h - 190, pl.get("points", []), font_name, 12.5, theme["text"], space_after_pt=9)
            if pl.get("tag"):
                add_pill(slide, px_i + 26, CY + card_h - 48, min(cw - 52, 176), 28, pl["tag"], font_name, theme["soft"], theme["primary"], border=theme["primary"], size_pt=10)
        if has_take:
            add_rect(slide, MX, CY + card_h + 20, CW, 56, theme["soft"], border=theme["primary"], border_pt=1.0)
            add_tb(slide, MX + 26, CY + card_h + 20, CW - 52, 56, sl["takeaway"], font_name, 13, theme["text"], bold=True, valign=MSO_ANCHOR.MIDDLE)
        return

    if layout == "grid_2x2":
        quads = sl.get("quads", [])
        qw, qh = (CW - GAP) / 2, (CH - GAP) / 2  # 580 × 262
        for i, q in enumerate(quads[:4]):
            r, c = divmod(i, 2)
            qx, qy = MX + c * (qw + GAP), CY + r * (qh + GAP)
            kind = q.get("kind", "bullets")
            add_rect(slide, qx, qy, qw, qh, theme["surface"], border=theme["border"], border_pt=1.2)
            add_tb(slide, qx + 24, qy + 18, qw - 48, 32, q.get("title", ""), font_name, 16, theme["text"], bold=True)
            if q.get("placeholder") or kind == "placeholder":
                add_placeholder(slide, qx + 24, qy + 56, qw - 48, qh - 76, q.get("note", "内容待补"), theme, font_name)
            elif kind == "kpis":
                kpis = q.get("items", [])
                kw = (qw - 48 - 16 * max(0, len(kpis) - 1)) / max(1, len(kpis))
                for ki, kp in enumerate(kpis):
                    kx = qx + 24 + ki * (kw + 16)
                    add_tb(slide, kx, qy + 68, kw, 26, kp.get("label", ""), font_name, 11, theme["muted"], bold=True)
                    add_tb(slide, kx, qy + 98, kw, 62, str(kp.get("value", "")), font_name, 30, theme["primary"], bold=True)
                    if kp.get("note"):
                        add_tb(slide, kx, qy + 166, kw, 64, kp["note"], font_name, 11.5, theme["muted"])
            elif kind == "tags":
                add_tb(slide, qx + 24, qy + 58, qw - 48, 72, q.get("note", ""), font_name, 12.5, theme["muted"])
                tx, ty = qx + 24, qy + 146
                for tg in q.get("items", []):
                    tw = max(78, min(190, est_units(str(tg)) * 13 + 32))
                    if tx + tw > qx + qw - 20:
                        tx = qx + 24
                        ty += 38
                    add_pill(slide, tx, ty, tw, 30, str(tg), font_name, theme["soft"], theme["primary"], border=theme["primary"], size_pt=10.5)
                    tx += tw + 10
            elif kind == "timeline_mini":
                steps = q.get("items", [])
                sw = (qw - 48) / max(1, len(steps))
                add_rect(slide, qx + 50, qy + 112, qw - 100, 3, theme["primary"], radius=0)
                for si, st in enumerate(steps):
                    sx = qx + 24 + si * sw
                    dot = slide.shapes.add_shape(MSO_SHAPE.OVAL, px(sx + sw / 2 - 9), py(qy + 104), px(18), py(18))
                    dot.fill.solid()
                    dot.fill.fore_color.rgb = rgb(theme["primary"])
                    dot.line.fill.background()
                    strip_shadow(dot)
                    add_tb(slide, sx + 4, qy + 132, sw - 8, 30, st.get("title", ""), font_name, 12.5, theme["text"], bold=True, align=PP_ALIGN.CENTER)
                    add_tb(slide, sx + 4, qy + 164, sw - 8, 72, st.get("desc", ""), font_name, 11, theme["muted"], align=PP_ALIGN.CENTER)
            elif kind == "image" and q.get("image"):
                if draft or not add_picture_fit(slide, resolve_asset(deck_dir, q["image"]) or Path(""), qx + 24, qy + 56, qw - 48, qh - 76):
                    add_placeholder(slide, qx + 24, qy + 56, qw - 48, qh - 76, f"原图槽位：{q['image']}", theme, font_name)
            else:
                add_bullets(slide, qx + 24, qy + 58, qw - 48, qh - 76, q.get("points", []), font_name, 12.5, theme["text"], space_after_pt=7)
        return

    if layout == "arch_layers":
        layers = sl.get("layers", [])
        cc = sl.get("crosscut", {})
        left_w, right_w = 820, 340
        right_x = MX + left_w + GAP
        nl = max(1, len(layers))
        lgap = 20
        lh = (CH - lgap * (nl - 1)) / nl
        for i, ly in enumerate(layers):
            ly_y = CY + i * (lh + lgap)
            add_rect(slide, MX, ly_y, left_w, lh, theme["surface"], border=theme["border"], border_pt=1.2)
            if not draft:
                add_rect(slide, MX, ly_y, 7, lh, theme["primary"] if i % 2 == 0 else theme["accent"], radius=0)
            chips = ly.get("chips", [])
            chip_reserve = 0
            if chips:
                chip_w = 86
                chip_gap = 10
                total_cw = len(chips) * chip_w + (len(chips) - 1) * chip_gap
                chip_reserve = total_cw + 44
                csx = MX + left_w - total_cw - 22
                csy = ly_y + (lh - 34) / 2
                for ci, ch in enumerate(chips):
                    add_pill(slide, csx + ci * (chip_w + chip_gap), csy, chip_w, 34, ch, font_name, theme["soft"], theme["primary"], border=theme["primary"], size_pt=10)
            text_w = left_w - chip_reserve - 28
            add_tb(slide, MX + 28, ly_y + 22, text_w, 34, ly.get("title", ""), font_name, 16, theme["text"], bold=True)
            add_tb(slide, MX + 28, ly_y + 62, text_w, lh - 78, ly.get("desc", ""), font_name, 12.5, theme["muted"], line_spacing=1.35)
            # 虚线连接横切柱
            conn = add_rect(slide, MX + left_w, ly_y + lh / 2 - 1, GAP, 2, theme["primary"], radius=0)
            conn.line.fill.background()

        add_rect(slide, right_x, CY, right_w, CH, theme["soft"], border=theme["primary"], border_pt=1.4, dashed=True)
        add_tb(slide, right_x + 24, CY + 28, right_w - 48, 36, cc.get("title", "横切能力"), font_name, 18, theme["primary"], bold=True, align=PP_ALIGN.CENTER)
        if cc.get("subtitle"):
            add_tb(slide, right_x + 24, CY + 66, right_w - 48, 24, cc["subtitle"], font_name, 11.5, theme["muted"], align=PP_ALIGN.CENTER)
        citems = cc.get("items", [])
        if citems:
            iy = CY + 114
            step_h = min(132, (CH - 134) / len(citems))
            for it in citems:
                add_rect(slide, right_x + 22, iy, right_w - 44, step_h - 14, theme["surface"], border=theme["border"], border_pt=1.0)
                add_tb(slide, right_x + 36, iy + 14, right_w - 72, 28, it.get("title", ""), font_name, 13.5, theme["text"], bold=True)
                add_tb(slide, right_x + 36, iy + 46, right_w - 72, step_h - 70, it.get("desc", ""), font_name, 11.5, theme["muted"])
                iy += step_h
        return

    if layout == "timeline":
        steps = sl.get("steps", [])
        n = max(1, len(steps))
        sgap = 20
        sw = (CW - sgap * (n - 1)) / n
        track_y = CY + 96
        add_rect(slide, MX + sw / 2, track_y - 2, CW - sw, 4, theme["primary"], radius=0)
        card_h = 310 if sl.get("takeaway") else 360
        for i, st in enumerate(steps):
            sx = MX + i * (sw + sgap)
            cx = sx + sw / 2
            circ = slide.shapes.add_shape(MSO_SHAPE.OVAL, px(cx - 30), py(track_y - 30), px(60), py(60))
            circ.fill.solid()
            circ.fill.fore_color.rgb = rgb(theme["primary"])
            circ.line.color.rgb = rgb(theme["bg"])
            circ.line.width = Pt(3)
            strip_shadow(circ)
            tf = circ.text_frame
            tf.word_wrap = False
            tf.margin_left = tf.margin_right = tf.margin_top = tf.margin_bottom = Pt(0)
            tf.vertical_anchor = MSO_ANCHOR.MIDDLE
            p = tf.paragraphs[0]
            p.alignment = PP_ALIGN.CENTER
            r = p.add_run()
            r.text = str(st.get("num", f"0{i+1}"))
            apply_font(r, font_name, 13, theme["on_primary"], bold=True)

            add_rect(slide, sx, track_y + 52, sw, card_h, theme["surface"], border=theme["border"], border_pt=1.2)
            add_tb(slide, sx + 22, track_y + 80, sw - 44, 48, st.get("title", ""), font_name, 16, theme["text"], bold=True)
            add_tb(slide, sx + 22, track_y + 138, sw - 44, card_h - 160, st.get("desc", ""), font_name, 12.5, theme["muted"], line_spacing=1.35)
        if sl.get("takeaway"):
            add_rect(slide, MX, CY + CH - 64, CW, 64, theme["soft"], border=theme["primary"], border_pt=1.2)
            add_tb(slide, MX + 28, CY + CH - 64, CW - 56, 64, sl["takeaway"], font_name, 13.5, theme["text"], bold=True, valign=MSO_ANCHOR.MIDDLE)
        return

    if layout == "native_table":
        tbl = sl.get("table", {})
        top_y = CY
        if sl.get("takeaway"):
            add_rect(slide, MX, CY, CW, 56, theme["soft"], border=theme["primary"], border_pt=1.0)
            add_tb(slide, MX + 24, CY, CW - 48, 56, sl["takeaway"], font_name, 13, theme["text"], bold=True, valign=MSO_ANCHOR.MIDDLE)
            top_y = CY + 74
        headers = tbl.get("headers", [])
        rows = tbl.get("rows", [])
        if tbl.get("placeholder") or not headers:
            add_placeholder(slide, MX, top_y, CW, CH - (top_y - CY), "数据表格待补", theme, font_name)
            return
        nrows = 1 + len(rows)
        ncols = len(headers)
        th = min(460, CH - (top_y - CY) - 16)
        shape = slide.shapes.add_table(nrows, ncols, px(MX), py(top_y), px(CW), py(th))
        table = shape.table
        for ci, htext in enumerate(headers):
            cell = table.cell(0, ci)
            cell.fill.solid()
            cell.fill.fore_color.rgb = rgb(theme["primary"])
            cell.vertical_anchor = MSO_ANCHOR.MIDDLE
            p = cell.text_frame.paragraphs[0]
            p.alignment = PP_ALIGN.CENTER
            r = p.add_run()
            r.text = str(htext)
            apply_font(r, font_name, 12.5, theme["on_primary"], bold=True)
        for ri, row in enumerate(rows, start=1):
            fill_hex = theme["surface"] if ri % 2 == 1 else theme["soft"]
            for ci in range(ncols):
                val = str(row[ci]) if ci < len(row) else ""
                cell = table.cell(ri, ci)
                cell.fill.solid()
                cell.fill.fore_color.rgb = rgb(fill_hex)
                cell.vertical_anchor = MSO_ANCHOR.MIDDLE
                p = cell.text_frame.paragraphs[0]
                p.alignment = PP_ALIGN.LEFT if ci == 0 else PP_ALIGN.CENTER
                r = p.add_run()
                r.text = val
                apply_font(r, font_name, 12, theme["text"], bold=(ci == 0))
        return

    if layout == "native_chart":
        chart_cfg = sl.get("chart", {})
        insight = sl.get("insight", {})
        add_rect(slide, MX, CY, 760, CH, theme["surface"], border=theme["border"], border_pt=1.2)
        if chart_cfg.get("title"):
            add_tb(slide, MX + 28, CY + 20, 704, 30, chart_cfg["title"], font_name, 14.5, theme["text"], bold=True)
        if chart_cfg.get("placeholder") or draft:
            add_placeholder(slide, MX + 28, CY + 62, 704, CH - 90, f"原生图表槽位：{chart_cfg.get('title', '未命名图表')}", theme, font_name)
        else:
            cdata = CategoryChartData()
            cdata.categories = [str(c) for c in chart_cfg.get("categories", [])]
            for s in chart_cfg.get("series", []):
                cdata.add_series(s["name"], s["values"])
            ctype = XL_CHART_TYPE.LINE_MARKERS if chart_cfg.get("type") == "line" else XL_CHART_TYPE.COLUMN_CLUSTERED
            ch_shape = slide.shapes.add_chart(ctype, px(MX + 24), py(CY + 58), px(712), py(CH - 82), cdata)
            chart = ch_shape.chart
            chart.has_title = False
            chart.has_legend = len(chart_cfg.get("series", [])) > 1
            if chart.has_legend:
                chart.legend.position = XL_LEGEND_POSITION.BOTTOM
                chart.legend.include_in_layout = False
                chart.legend.font.name = font_name
                chart.legend.font.size = Pt(11)
                chart.legend.font.color.rgb = rgb(theme["muted"])
            palette = [theme["primary"], theme["chart_2"], theme["chart_3"]]
            for si, ser in enumerate(chart.series):
                c_hex = palette[si % len(palette)]
                if ctype == XL_CHART_TYPE.LINE_MARKERS:
                    ser.format.line.color.rgb = rgb(c_hex)
                    ser.format.line.width = Pt(2.5)
                else:
                    ser.format.fill.solid()
                    ser.format.fill.fore_color.rgb = rgb(c_hex)
                    ser.format.line.fill.background()
                ser.has_data_labels = True
                ser.data_labels.show_value = True
                ser.data_labels.font.name = font_name
                ser.data_labels.font.size = Pt(10)
                ser.data_labels.font.bold = True
                ser.data_labels.font.color.rgb = rgb(theme["text"])
            if chart.value_axis.has_major_gridlines:
                chart.value_axis.major_gridlines.format.line.color.rgb = rgb(theme["border"])
                chart.value_axis.major_gridlines.format.line.width = Pt(0.75)
            chart.category_axis.format.line.color.rgb = rgb(theme["border"])
            chart.value_axis.format.line.color.rgb = rgb(theme["border"])
            for axis in (chart.category_axis, chart.value_axis):
                axis.tick_labels.font.name = font_name
                axis.tick_labels.font.size = Pt(10.5)
                axis.tick_labels.font.color.rgb = rgb(theme["muted"])

        ix = MX + 760 + GAP
        add_rect(slide, ix, CY, 400, CH, theme["soft"], border=theme["primary"], border_pt=1.2)
        if insight.get("label"):
            add_tb(slide, ix + 26, CY + 26, 348, 24, insight["label"], font_name, 11.5, theme["primary"], bold=True)
        if insight.get("headline"):
            add_tb(slide, ix + 26, CY + 54, 348, 52, insight["headline"], font_name, 19, theme["text"], bold=True)
        add_bullets(slide, ix + 26, CY + 118, 348, 320, insight.get("points", []), font_name, 12.5, theme["text"], space_after_pt=10)
        if insight.get("takeaway"):
            add_rect(slide, ix + 22, CY + CH - 92, 356, 70, theme["surface"], border=theme["primary"], border_pt=1.0)
            add_tb(slide, ix + 34, CY + CH - 92, 332, 70, insight["takeaway"], font_name, 12, theme["text"], bold=True, valign=MSO_ANCHOR.MIDDLE)
        return


def render_html_deck(deck: dict[str, Any], deck_dir: Path, theme: dict[str, str], draft: bool) -> str:
    """生成零外部 CDN、支持键盘切页 / N 键演讲备注 / 打印 / 减少动效的离线 HTML 预览。"""
    slides_html = []
    total = len(deck["slides"])
    for idx, sl in enumerate(deck["slides"], start=1):
        layout = sl["layout"]
        hidden = "" if idx == 1 else " hidden"
        notes = html.escape(sl.get("notes", ""))
        src = html.escape(sl.get("source", ""))
        badge_txt = "策划稿 · Wireframe" if draft else sl.get("badge", "")
        badge_html = f'<span class="pill">{html.escape(badge_txt)}</span>' if badge_txt else ""
        header = (
            f'<header class="s-head"><div>'
            f'<div class="eyebrow">{html.escape(sl.get("eyebrow", ""))}</div>'
            f'<h2>{html.escape(sl.get("title", ""))}</h2></div>{badge_html}</header>'
        )
        footer = (
            f'<footer class="s-foot"><span>{("来源：" + src) if src else html.escape(deck["title"])}</span>'
            f'<span>{idx:02d} / {total:02d}</span></footer>'
        )
        body = ""
        cls = "slide"
        if layout == "cover":
            cls += " slide-cover"
            meta = deck.get("meta", {})
            body = (
                f'<div class="cover-inner">'
                f'<span class="pill pill-cover">{html.escape(sl.get("eyebrow", ""))}</span>'
                f'<h1>{html.escape(sl.get("title", deck["title"])).replace(chr(10), "<br>")}</h1>'
                f'<div class="cover-bar"></div>'
                f'<p class="cover-sub">{html.escape(sl.get("subtitle", ""))}</p>'
                f'<div class="cover-meta">'
                f'<div><small>汇报人</small><strong>{html.escape(str(meta.get("speaker", "待填写")))}</strong></div>'
                f'<div><small>日期</small><strong>{html.escape(str(meta.get("date", "待填写")))}</strong></div>'
                f'<div><small>单位</small><strong>{html.escape(str(meta.get("org", "待填写")))}</strong></div>'
                f'</div></div>'
            )
            slides_html.append(f'<section class="{cls}" data-i="{idx}" data-notes="{notes}"{hidden}>{body}</section>')
            continue
        if layout == "section":
            cls += " slide-cover"
            body = (
                f'<div class="cover-inner">'
                f'<div class="sec-num">{html.escape(sl.get("num", f"{idx:02d}"))}</div>'
                f'<h1>{html.escape(sl.get("title", ""))}</h1>'
                f'<p class="cover-sub">{html.escape(sl.get("subtitle", ""))}</p>'
                f'</div>'
            )
            slides_html.append(f'<section class="{cls}" data-i="{idx}" data-notes="{notes}"{hidden}>{body}</section>')
            continue
        if layout == "toc":
            items = "".join(
                f'<div class="card toc-item"><span class="num">{html.escape(it.get("num", ""))}</span>'
                f'<div><h3>{html.escape(it.get("title", ""))}</h3><p>{html.escape(it.get("desc", ""))}</p></div></div>'
                for it in sl.get("items", [])
            )
            body = f'<div class="grid-2">{items}</div>'
        elif layout == "hero_bento":
            hero = sl.get("hero", {})
            focus = sl.get("focus", {})
            h_inner = (
                f'<div class="ph">[占位] {html.escape(str(hero.get("value", "待补")))}</div>'
                if hero.get("placeholder")
                else f'<div class="lbl">{html.escape(hero.get("label", ""))}</div>'
                f'<div class="hero-val">{html.escape(str(hero.get("value", "")))}</div>'
                + (f'<span class="delta">{html.escape(str(hero["delta"]))}</span>' if hero.get("delta") else "")
                + f'<p class="body-p">{html.escape(hero.get("body", ""))}</p>'
            )
            f_pts = "".join(f"<li>{html.escape(x)}</li>" for x in focus.get("points", []))
            b_cards = "".join(
                '<div class="card">'
                + ("" if draft else f'<div class="top-bar tone-{html.escape(c.get("tone", "primary"))}"></div>')
                + f'<div class="lbl">{html.escape(c.get("label", ""))}</div>'
                f'<div class="kpi-val">{html.escape(str(c.get("value", "")))}</div>'
                f'<p class="muted-p">{html.escape(c.get("note", ""))}</p></div>'
                for c in sl.get("bottom", [])
            )
            body = (
                f'<div class="hero-top"><div class="card">{h_inner}</div>'
                f'<div class="card card-soft"><div class="lbl pri">{html.escape(focus.get("label", ""))}</div>'
                f'<h3>{html.escape(focus.get("headline", ""))}</h3><ul>{f_pts}</ul></div></div>'
                f'<div class="grid-3">{b_cards}</div>'
            )
        elif layout == "asymmetric_focus":
            m, s = sl.get("main", {}), sl.get("side", {})
            if m.get("placeholder"):
                m_body = f'<div class="ph">[占位] {html.escape(m.get("caption", "待补"))}</div>'
            elif m.get("image") and not draft:
                rp = resolve_asset(deck_dir, m["image"])
                src_uri = rp.as_uri() if rp and rp.exists() else ""
                m_body = (
                    f'<img class="fit-img" src="{html.escape(src_uri)}" alt="{html.escape(m.get("caption", ""))}">'
                    + (f'<p class="muted-p center">{html.escape(m["caption"])}</p>' if m.get("caption") else "")
                )
            elif m.get("image"):
                m_body = f'<div class="ph">[原图槽位] {html.escape(m["image"])}</div>'
            else:
                m_body = "<ul>" + "".join(f"<li>{html.escape(x)}</li>" for x in m.get("points", [])) + "</ul>"
            s_body = "<ul>" + "".join(f"<li>{html.escape(x)}</li>" for x in s.get("points", [])) + "</ul>"
            first = f'<div class="card"><div class="lbl pri">{html.escape(m.get("label", ""))}</div><h3>{html.escape(m.get("title", ""))}</h3>{m_body}</div>'
            second = (
                f'<div class="card card-soft"><div class="lbl pri">{html.escape(s.get("label", ""))}</div>'
                + (f'<div class="kpi-val pri">{html.escape(str(s["value"]))}</div>' if s.get("value") else "")
                + f'<h3>{html.escape(s.get("title", ""))}</h3>{s_body}</div>'
            )
            body = f'<div class="asym{" rev" if sl.get("reverse") else ""}">{second + first if sl.get("reverse") else first + second}</div>'
        elif layout == "two_col_compare":
            l_pts = "".join(f"<li>{html.escape(x)}</li>" for x in sl.get("left", {}).get("points", []))
            r_pts = "".join(f"<li>{html.escape(x)}</li>" for x in sl.get("right", {}).get("points", []))
            take = f'<div class="take">{html.escape(sl["takeaway"])}</div>' if sl.get("takeaway") else ""
            body = (
                f'<div class="grid-2">'
                f'<div class="card"><div class="lbl">{html.escape(sl.get("left", {}).get("label", ""))}</div>'
                f'<h3>{html.escape(sl.get("left", {}).get("title", ""))}</h3><ul>{l_pts}</ul></div>'
                f'<div class="card card-soft"><div class="lbl pri">{html.escape(sl.get("right", {}).get("label", ""))}</div>'
                f'<h3>{html.escape(sl.get("right", {}).get("title", ""))}</h3><ul>{r_pts}</ul></div></div>{take}'
            )
        elif layout == "three_pillar":
            cards = "".join(
                f'<div class="card"><span class="delta">{html.escape(p.get("num", f"0{i+1}"))}</span>'
                f'<h3 style="margin-top:12px">{html.escape(p.get("title", ""))}</h3>'
                f'<ul>{"".join(f"<li>{html.escape(x)}</li>" for x in p.get("points", []))}</ul></div>'
                for i, p in enumerate(sl.get("pillars", []))
            )
            take = f'<div class="take">{html.escape(sl["takeaway"])}</div>' if sl.get("takeaway") else ""
            body = f'<div class="grid-3">{cards}</div>{take}'
        elif layout == "grid_2x2":
            qhtml = []
            for q in sl.get("quads", [])[:4]:
                kind = q.get("kind", "bullets")
                if q.get("placeholder") or kind == "placeholder":
                    inner = f'<div class="ph">[占位] {html.escape(q.get("note", "待补"))}</div>'
                elif kind == "kpis":
                    inner = '<div class="mini-kpis">' + "".join(
                        f'<div><div class="lbl">{html.escape(k.get("label", ""))}</div><div class="kpi-val pri">{html.escape(str(k.get("value", "")))}</div></div>'
                        for k in q.get("items", [])
                    ) + "</div>"
                elif kind == "tags":
                    inner = f'<p class="muted-p">{html.escape(q.get("note", ""))}</p><div class="tags">' + "".join(
                        f'<span class="pill">{html.escape(str(t))}</span>' for t in q.get("items", [])
                    ) + "</div>"
                else:
                    inner = "<ul>" + "".join(f"<li>{html.escape(x)}</li>" for x in q.get("points", [])) + "</ul>"
                qhtml.append(f'<div class="card"><h3>{html.escape(q.get("title", ""))}</h3>{inner}</div>')
            body = f'<div class="grid-2">{"".join(qhtml)}</div>'
        elif layout == "arch_layers":
            layers = "".join(
                f'<div class="card arch-layer"><div><h3>{html.escape(ly.get("title", ""))}</h3>'
                f'<p class="muted-p">{html.escape(ly.get("desc", ""))}</p></div>'
                f'<div class="tags">{"".join(f"<span class=pill>{html.escape(c)}</span>" for c in ly.get("chips", []))}</div></div>'
                for ly in sl.get("layers", [])
            )
            cc = sl.get("crosscut", {})
            citems = "".join(
                f'<div class="cc-item"><strong>{html.escape(i.get("title", ""))}</strong><p class="muted-p">{html.escape(i.get("desc", ""))}</p></div>'
                for i in cc.get("items", [])
            )
            body = (
                f'<div class="arch-wrap"><div class="arch-left">{layers}</div>'
                f'<aside class="card card-soft dashed"><h3 class="pri">{html.escape(cc.get("title", ""))}</h3>{citems}</aside></div>'
            )
        elif layout == "timeline":
            steps = "".join(
                f'<div class="card"><span class="delta">{html.escape(str(st.get("num", "")))}</span>'
                f'<h3 style="margin-top:12px">{html.escape(st.get("title", ""))}</h3>'
                f'<p class="muted-p">{html.escape(st.get("desc", ""))}</p></div>'
                for st in sl.get("steps", [])
            )
            take = f'<div class="take">{html.escape(sl["takeaway"])}</div>' if sl.get("takeaway") else ""
            body = f'<div class="tl-grid">{steps}</div>{take}'
        elif layout == "native_table":
            t = sl.get("table", {})
            take = f'<div class="take">{html.escape(sl["takeaway"])}</div>' if sl.get("takeaway") else ""
            if t.get("placeholder") or not t.get("headers"):
                body = f'{take}<div class="ph">[占位] 数据表格待补</div>'
            else:
                ths = "".join(f"<th>{html.escape(str(h))}</th>" for h in t["headers"])
                trs = "".join(
                    "<tr>" + "".join(f"<td>{html.escape(str(c))}</td>" for c in row) + "</tr>"
                    for row in t.get("rows", [])
                )
                body = f'{take}<div class="tbl-wrap"><table><thead><tr>{ths}</tr></thead><tbody>{trs}</tbody></table></div>'
        elif layout == "native_chart":
            ch = sl.get("chart", {})
            ins = sl.get("insight", {})
            if ch.get("placeholder") or draft:
                ch_inner = f'<div class="ph">[原生图表占位] {html.escape(ch.get("title", ""))}</div>'
            else:
                cats = ch.get("categories", [])
                sers = ch.get("series", [])
                max_v = max([v for s in sers for v in s.get("values", [])] or [1])
                cols_html = []
                for ci, cat in enumerate(cats):
                    bars_html = "".join(
                        f'<div class="c-bar" style="height:{round(s["values"][ci]/max_v*180)}px;background:{theme["primary"] if si == 0 else theme["chart_2"]}" title="{html.escape(s["name"])}: {s["values"][ci]}"><span>{s["values"][ci]}</span></div>'
                        for si, s in enumerate(sers)
                        if ci < len(s.get("values", []))
                    )
                    cols_html.append(f'<div class="c-col"><div class="c-pair">{bars_html}</div><small>{html.escape(str(cat))}</small></div>')
                legend = "".join(
                    f'<span class="lg"><i style="background:{theme["primary"] if si == 0 else theme["chart_2"]}"></i>{html.escape(s["name"])}</span>'
                    for si, s in enumerate(sers)
                )
                ch_inner = f'<h3>{html.escape(ch.get("title", ""))}</h3><div class="c-wrap">{"".join(cols_html)}</div><div class="c-leg">{legend}</div>'
            i_pts = "".join(f"<li>{html.escape(x)}</li>" for x in ins.get("points", []))
            body = (
                f'<div class="hero-top"><div class="card">{ch_inner}</div>'
                f'<div class="card card-soft"><div class="lbl pri">{html.escape(ins.get("label", ""))}</div>'
                f'<h3>{html.escape(ins.get("headline", ""))}</h3><ul>{i_pts}</ul>'
                + (f'<div class="take" style="margin-top:12px">{html.escape(ins["takeaway"])}</div>' if ins.get("takeaway") else "")
                + "</div></div>"
            )
        elif layout == "end_page":
            acts = "".join(
                f'<div class="card"><span class="delta">{html.escape(a.get("num", f"0{i+1}"))}</span>'
                f'<h3 style="margin-top:12px">{html.escape(a.get("title", ""))}</h3>'
                f'<p class="muted-p">{html.escape(a.get("desc", ""))}</p></div>'
                for i, a in enumerate(sl.get("actions", []))
            )
            contact = f'<div class="take">{html.escape(sl["contact"])}</div>' if sl.get("contact") else ""
            body = f'<div class="grid-3">{acts}</div>{contact}'

        slides_html.append(
            f'<section class="{cls}" data-i="{idx}" data-notes="{notes}"{hidden}>{header}<div class="s-body">{body}</div>{footer}</section>'
        )

    t = theme
    font_stack = f"'{deck.get('font', DEFAULT_FONT)}', 'PingFang SC', 'Noto Sans CJK SC', sans-serif"
    return f"""<!doctype html>
<html lang="zh-CN">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>{html.escape(deck["title"])}</title>
<style>
  :root {{
    --bg: {t["bg"]}; --surface: {t["surface"]}; --soft: {t["soft"]}; --border: {t["border"]};
    --primary: {t["primary"]}; --on-primary: {t["on_primary"]}; --accent: {t["accent"]}; --warn: {t["warn"]};
    --text: {t["text"]}; --muted: {t["muted"]};
    --cover-bg: {t["cover_bg"]}; --cover-text: {t["cover_text"]}; --cover-muted: {t["cover_muted"]}; --cover-accent: {t["cover_accent"]};
  }}
  * {{ box-sizing: border-box; }}
  body {{ margin: 0; background: var(--bg); color: var(--text); font-family: {font_stack}; line-height: 1.5; }}
  .bar {{ display: flex; flex-wrap: wrap; align-items: center; justify-content: space-between; gap: 8px 16px; padding: 10px 20px; border-bottom: 1px solid var(--border); background: var(--surface); }}
  .bar-left {{ display: flex; align-items: center; gap: 8px; flex-wrap: wrap; }}
  .bar button {{ min-height: 34px; padding: 5px 12px; border: 1px solid var(--border); border-radius: 8px; background: var(--surface); color: var(--text); font-size: 13px; font-weight: 600; white-space: nowrap; cursor: pointer; }}
  .bar button:focus-visible {{ outline: 3px solid var(--primary); outline-offset: 2px; }}
  .bar button:disabled {{ opacity: 0.45; cursor: not-allowed; }}
  .status {{ font-size: 13px; color: var(--muted); white-space: nowrap; font-variant-numeric: tabular-nums; }}
  .deck {{ max-width: 1280px; margin: 0 auto; padding: 18px; }}
  .slide {{ width: 100%; min-height: 640px; background: var(--bg); border: 1px solid var(--border); border-radius: 18px; padding: 28px 40px 20px; display: flex; flex-direction: column; gap: 18px; opacity: 1; transition: opacity 0.2s ease; }}
  .slide[hidden] {{ display: none; }}
  .slide-cover {{ background: var(--cover-bg); color: var(--cover-text); border-color: transparent; justify-content: center; padding: 56px 72px; }}
  .cover-inner {{ max-width: 900px; }}
  .cover-inner h1 {{ font-size: clamp(28px, 3.6vw, 44px); line-height: 1.2; margin: 18px 0 16px; }}
  .cover-bar {{ width: 84px; height: 5px; background: var(--cover-accent); border-radius: 99px; margin: 12px 0 18px; }}
  .cover-sub {{ font-size: clamp(16px, 1.6vw, 20px); color: var(--cover-muted); margin: 0; }}
  .cover-meta {{ display: flex; flex-wrap: wrap; gap: 36px; margin-top: 56px; }}
  .cover-meta small {{ display: block; color: var(--cover-muted); font-size: 12px; }}
  .cover-meta strong {{ font-size: 15px; }}
  .sec-num {{ font-size: 72px; font-weight: 800; color: var(--cover-accent); line-height: 1; }}
  .s-head {{ display: flex; flex-wrap: wrap; align-items: flex-start; justify-content: space-between; gap: 12px; padding-bottom: 12px; border-bottom: 1.5px solid var(--border); }}
  .s-head h2 {{ margin: 4px 0 0; font-size: clamp(20px, 2.2vw, 26px); line-height: 1.25; }}
  .eyebrow {{ font-size: 13px; font-weight: 700; color: var(--primary); }}
  .pill {{ display: inline-block; padding: 4px 12px; border-radius: 999px; font-size: 12px; font-weight: 600; background: var(--soft); color: var(--primary); border: 1px solid var(--primary); white-space: nowrap; }}
  .pill-cover {{ background: var(--cover-accent); color: var(--cover-bg); border: none; }}
  .s-body {{ flex: 1; display: flex; flex-direction: column; gap: 18px; justify-content: center; }}
  .s-foot {{ display: flex; justify-content: space-between; gap: 12px; font-size: 12px; color: var(--muted); padding-top: 6px; }}
  .card {{ background: var(--surface); border: 1px solid var(--border); border-radius: 14px; padding: 22px; min-width: 0; }}
  .card-soft {{ background: var(--soft); border-color: var(--primary); }}
  .dashed {{ border-style: dashed; }}
  .card h3 {{ margin: 4px 0 10px; font-size: 18px; line-height: 1.3; }}
  .lbl {{ font-size: 13px; font-weight: 700; color: var(--muted); }}
  .pri {{ color: var(--primary); }}
  .hero-val {{ font-size: clamp(36px, 4.4vw, 54px); font-weight: 800; color: var(--primary); line-height: 1.1; margin: 8px 0 10px; font-variant-numeric: tabular-nums; }}
  .kpi-val {{ font-size: clamp(28px, 3.2vw, 40px); font-weight: 800; line-height: 1.15; margin: 6px 0 8px; font-variant-numeric: tabular-nums; }}
  .delta {{ display: inline-block; padding: 3px 11px; border-radius: 999px; background: var(--primary); color: var(--on-primary); font-size: 12px; font-weight: 700; }}
  .top-bar {{ width: 42px; height: 5px; border-radius: 99px; margin-bottom: 10px; }}
  .tone-primary {{ background: var(--primary); }} .tone-accent {{ background: var(--accent); }} .tone-warn {{ background: var(--warn); }}
  .body-p {{ margin: 10px 0 0; font-size: 15px; }}
  .muted-p {{ margin: 0; font-size: 14px; color: var(--muted); }}
  .center {{ text-align: center; margin-top: 8px; }}
  ul {{ margin: 8px 0 0; padding-left: 18px; display: flex; flex-direction: column; gap: 8px; font-size: 14.5px; }}
  .hero-top {{ display: grid; grid-template-columns: 1.9fr 1fr; gap: 20px; }}
  .asym {{ display: grid; grid-template-columns: 1.9fr 1fr; gap: 20px; }}
  .asym.rev {{ grid-template-columns: 1fr 1.9fr; }}
  .grid-2 {{ display: grid; grid-template-columns: repeat(2, 1fr); gap: 20px; }}
  .grid-3 {{ display: grid; grid-template-columns: repeat(3, 1fr); gap: 20px; }}
  .tl-grid {{ display: grid; grid-template-columns: repeat(auto-fit, minmax(220px, 1fr)); gap: 18px; }}
  .toc-item {{ display: flex; gap: 18px; align-items: flex-start; }}
  .toc-item .num {{ font-size: 32px; font-weight: 800; color: var(--primary); line-height: 1; }}
  .mini-kpis {{ display: flex; gap: 24px; flex-wrap: wrap; margin-top: 8px; }}
  .tags {{ display: flex; gap: 8px; flex-wrap: wrap; margin-top: 10px; }}
  .arch-wrap {{ display: grid; grid-template-columns: 2.3fr 1fr; gap: 20px; }}
  .arch-left {{ display: flex; flex-direction: column; gap: 16px; }}
  .arch-layer {{ display: flex; justify-content: space-between; align-items: center; gap: 16px; border-left: 6px solid var(--primary); }}
  .cc-item {{ background: var(--surface); border: 1px solid var(--border); border-radius: 10px; padding: 12px; margin-top: 12px; }}
  .take {{ padding: 14px 20px; border-radius: 12px; background: var(--soft); border: 1px solid var(--primary); font-size: 14.5px; font-weight: 600; }}
  .ph {{ border: 1.5px dashed var(--border); border-radius: 12px; padding: 28px 18px; text-align: center; color: var(--muted); font-size: 14px; background: var(--bg); }}
  .fit-img {{ max-width: 100%; max-height: 360px; display: block; margin: 0 auto; border-radius: 10px; object-fit: contain; }}
  .tbl-wrap {{ overflow-x: auto; }}
  table {{ width: 100%; border-collapse: collapse; font-size: 14px; }}
  th {{ background: var(--primary); color: var(--on-primary); padding: 11px 12px; text-align: center; }}
  td {{ padding: 11px 12px; border: 1px solid var(--border); text-align: center; background: var(--surface); }}
  tr:nth-child(even) td {{ background: var(--soft); }}
  td:first-child {{ text-align: left; font-weight: 600; }}
  .c-wrap {{ display: flex; justify-content: space-around; align-items: flex-end; height: 240px; border-bottom: 1.5px solid var(--border); padding: 16px 8px 6px; gap: 12px; }}
  .c-col {{ display: flex; flex-direction: column; align-items: center; gap: 6px; flex: 1; }}
  .c-pair {{ display: flex; align-items: flex-end; gap: 6px; }}
  .c-bar {{ width: 28px; border-radius: 5px 5px 0 0; position: relative; min-height: 4px; }}
  .c-bar span {{ position: absolute; top: -20px; left: 50%; transform: translateX(-50%); font-size: 11px; font-weight: 700; color: var(--text); white-space: nowrap; }}
  .c-leg {{ display: flex; gap: 18px; justify-content: center; margin-top: 10px; font-size: 13px; color: var(--muted); }}
  .lg i {{ display: inline-block; width: 12px; height: 12px; border-radius: 3px; margin-right: 6px; vertical-align: -1px; }}
  .notes-box {{ max-width: 1280px; margin: 0 auto 24px; padding: 0 18px; }}
  .notes-inner {{ background: var(--surface); border: 1px solid var(--border); border-radius: 12px; padding: 14px 20px; font-size: 14px; color: var(--muted); }}
  @media (max-width: 860px) {{
    .hint {{ display: none; }}
    .slide {{ padding: 20px; min-height: auto; }}
    .slide-cover {{ padding: 32px 24px; }}
    .hero-top, .asym, .asym.rev, .grid-2, .grid-3, .arch-wrap {{ grid-template-columns: 1fr; }}
    .arch-layer {{ flex-direction: column; align-items: flex-start; }}
  }}
  @media (prefers-reduced-motion: reduce) {{ .slide {{ transition: none; }} }}
  @media print {{
    .bar, .notes-box {{ display: none !important; }}
    .deck {{ padding: 0; max-width: none; }}
    .slide {{ display: flex !important; opacity: 1 !important; border: none; border-radius: 0; min-height: 190mm; page-break-after: always; }}
  }}
</style>
</head>
<body>
<nav class="bar" aria-label="演示控制">
  <div class="bar-left">
    <button id="prev" type="button">上一页</button>
    <button id="next" type="button">下一页</button>
    <button id="toggleNotes" type="button">备注 (N)</button>
    <span id="status" class="status" aria-live="polite">第 1 / {total} 页</span>
  </div>
  <span class="status hint">零外链 CDN · 方向键切页 · N 切换演讲备注</span>
</nav>
<main class="deck">{"".join(slides_html)}</main>
<aside id="notesBox" class="notes-box" hidden><div class="notes-inner"><strong>演讲备注：</strong><span id="notesText"></span></div></aside>
<script>
  const slides = Array.from(document.querySelectorAll('.slide'));
  const statusEl = document.getElementById('status');
  const prevBtn = document.getElementById('prev');
  const nextBtn = document.getElementById('next');
  const notesBox = document.getElementById('notesBox');
  const notesText = document.getElementById('notesText');
  let idx = 0;
  function show(n) {{
    idx = Math.max(0, Math.min(slides.length - 1, n));
    slides.forEach((s, i) => {{ s.hidden = i !== idx; }});
    statusEl.textContent = `第 ${{idx + 1}} / ${{slides.length}} 页`;
    notesText.textContent = slides[idx].dataset.notes || '（本页无备注）';
    prevBtn.disabled = idx === 0;
    nextBtn.disabled = idx === slides.length - 1;
  }}
  prevBtn.addEventListener('click', () => show(idx - 1));
  nextBtn.addEventListener('click', () => show(idx + 1));
  document.getElementById('toggleNotes').addEventListener('click', () => {{ notesBox.hidden = !notesBox.hidden; }});
  document.addEventListener('keydown', (e) => {{
    if (e.key === 'ArrowRight') show(idx + 1);
    if (e.key === 'ArrowLeft') show(idx - 1);
    if (e.key === 'Home') show(0);
    if (e.key === 'End') show(slides.length - 1);
    if (e.key.toLowerCase() === 'n') notesBox.hidden = !notesBox.hidden;
  }});
  show(0);
</script>
</body>
</html>
"""


def render_svg_slide(sl: dict[str, Any], idx: int, total: int, deck: dict[str, Any], theme: dict[str, str]) -> str:
    """确定性导出简洁 1280×720 SVG（自动拆 <tspan>、无 Emoji、无滤镜）。"""
    font = html.escape(deck.get("font", DEFAULT_FONT))
    layout = sl["layout"]
    parts = [
        f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {W} {H}" width="{W}" height="{H}" font-family="\'{font}\', sans-serif">',
        f'<rect x="0" y="0" width="{W}" height="{H}" fill="{theme["cover_bg"] if layout in ("cover", "section") else theme["bg"]}"/>',
    ]
    if layout in ("cover", "section"):
        lines = wrap_cjk(sl.get("title", deck["title"]), 860, 48)
        parts.append(f'<rect x="0" y="0" width="14" height="{H}" fill="{theme["cover_accent"]}"/>')
        tsp = "".join(f'<tspan x="84" dy="{0 if i == 0 else 62}">{html.escape(ln)}</tspan>' for i, ln in enumerate(lines))
        parts.append(f'<text x="84" y="260" font-size="48" font-weight="700" fill="{theme["cover_text"]}">{tsp}</text>')
        if sl.get("subtitle"):
            slines = wrap_cjk(sl["subtitle"], 820, 21)
            stsp = "".join(f'<tspan x="84" dy="{0 if i == 0 else 32}">{html.escape(ln)}</tspan>' for i, ln in enumerate(slines))
            parts.append(f'<text x="84" y="420" font-size="21" fill="{theme["cover_muted"]}">{stsp}</text>')
    else:
        parts.append(f'<text x="{MX}" y="42" font-size="14" font-weight="700" fill="{theme["primary"]}">{html.escape(sl.get("eyebrow", ""))}</text>')
        tlines = wrap_cjk(sl.get("title", ""), CW - 200, 26)[:2]
        ttsp = "".join(f'<tspan x="{MX}" dy="{0 if i == 0 else 34}">{html.escape(ln)}</tspan>' for i, ln in enumerate(tlines))
        parts.append(f'<text x="{MX}" y="78" font-size="26" font-weight="700" fill="{theme["text"]}">{ttsp}</text>')
        parts.append(f'<line x1="{MX}" y1="104" x2="{W - MX}" y2="104" stroke="{theme["border"]}" stroke-width="1.5"/>')
        summary_lines = []
        if sl.get("hero"):
            summary_lines.append(f"{sl['hero'].get('label', '')}: {sl['hero'].get('value', '')} — {sl['hero'].get('body', '')}")
        if sl.get("takeaway"):
            summary_lines.append(sl["takeaway"])
        if sl.get("source"):
            summary_lines.append(f"来源: {sl['source']}")
        if not summary_lines:
            summary_lines.append(f"版式：{layout}（完整可编辑对象与原生图表/表格见 deck.pptx）")
        parts.append(f'<rect x="{MX}" y="140" width="{CW}" height="480" rx="16" fill="{theme["surface"]}" stroke="{theme["border"]}" stroke-width="1.5"/>')
        cy = 210
        for line in summary_lines:
            for wl in wrap_cjk(line, CW - 96, 20):
                parts.append(f'<text x="{MX + 48}" y="{cy}" font-size="20" fill="{theme["text"]}">{html.escape(wl)}</text>')
                cy += 34
        parts.append(f'<text x="{W - MX}" y="694" text-anchor="end" font-size="13" fill="{theme["muted"]}">{idx:02d} / {total:02d}</text>')
    parts.append("</svg>")
    out = "\n".join(parts)
    ET.fromstring(out)  # 强制 XML 校验
    return out


def validate_deck(deck: dict[str, Any], deck_dir: Path, mode: str = "final", strict: bool = False) -> dict[str, Any]:
    errors: list[str] = []
    warnings: list[str] = []

    for req in ("title", "theme", "audience", "goal", "slides"):
        if not deck.get(req):
            errors.append(f"缺少必填顶层字段：{req}")

    theme_name = deck.get("theme", "")
    if theme_name not in THEMES:
        errors.append(f"未知主题：{theme_name}（可选：{', '.join(THEMES)}）")
        theme = THEMES["blueprint-blue"]
    else:
        theme = THEMES[theme_name]

    ratios = {
        "text/bg": round(contrast_ratio(theme["text"], theme["bg"]), 2),
        "text/surface": round(contrast_ratio(theme["text"], theme["surface"]), 2),
        "muted/surface": round(contrast_ratio(theme["muted"], theme["surface"]), 2),
        "on_primary/primary": round(contrast_ratio(theme["on_primary"], theme["primary"]), 2),
        "primary/soft": round(contrast_ratio(theme["primary"], theme["soft"]), 2),
        "cover_text/cover_bg": round(contrast_ratio(theme["cover_text"], theme["cover_bg"]), 2),
    }
    for pair, val in ratios.items():
        if val < 4.5:
            errors.append(f"主题 {theme_name} 对比度不足：{pair} = {val}:1 (< 4.5:1)")

    is_demo = bool(deck.get("demo"))
    slides = deck.get("slides", [])
    if not isinstance(slides, list) or not slides:
        errors.append("slides 必须为非空数组")
        return {"ok": False, "errors": errors, "warnings": warnings, "contrast": ratios}

    content_layouts: list[str] = []
    placeholders = 0

    for idx, sl in enumerate(slides, start=1):
        tag = f"P{idx}"
        layout = sl.get("layout", "")
        if layout not in KNOWN_LAYOUTS:
            errors.append(f"{tag} 未知版式：{layout}")
            continue
        title = str(sl.get("title", ""))
        if not title:
            errors.append(f"{tag} 缺少 title")
        if EMOJI_RE.search(title) or EMOJI_RE.search(str(sl.get("eyebrow", ""))) or EMOJI_RE.search(str(sl.get("badge", ""))):
            errors.append(f"{tag} 标题/眉标/徽章禁止使用功能性 Emoji")

        if layout not in ("cover", "toc", "section", "end_page"):
            content_layouts.append(layout)
            if len(title.strip()) <= 4:
                warnings.append(f"{tag} 标题过短（'{title}'），建议改为结论型标题")
            if not sl.get("notes"):
                warnings.append(f"{tag} 缺少演讲备注 notes")
            # 检查长标题估算是否超过两行安全区
            title_w = CW - 204 if sl.get("badge") else CW
            if len(wrap_cjk(title, title_w, 28)) > 2:
                warnings.append(f"{tag} 标题超过 2 行，可能压线或拥挤")

        # 扫描占位与来源防幻觉
        has_numeric_claim = False
        has_ph = False
        if layout == "hero_bento":
            hero = sl.get("hero", {})
            if hero.get("placeholder"):
                has_ph = True
            elif hero.get("value"):
                has_numeric_claim = True
            for b in sl.get("bottom", []):
                if b.get("placeholder"):
                    has_ph = True
                elif re.search(r"\d", str(b.get("value", ""))):
                    has_numeric_claim = True
        elif layout == "native_chart":
            ch = sl.get("chart", {})
            if ch.get("placeholder"):
                has_ph = True
            elif ch.get("series"):
                has_numeric_claim = True
        elif layout == "native_table":
            tb = sl.get("table", {})
            if tb.get("placeholder"):
                has_ph = True
            elif tb.get("rows") and any(re.search(r"\d", str(c)) for row in tb["rows"] for c in row):
                has_numeric_claim = True

        if has_ph:
            placeholders += 1
        if has_numeric_claim and not (sl.get("source") or is_demo or sl.get("demo")):
            errors.append(f"{tag} 包含数值指标/图表/数字表但缺少 source 出处（示例数据须显式标 demo: true）")

        # 图片原位存在性核验
        img_refs: list[str] = []
        if layout == "asymmetric_focus" and sl.get("main", {}).get("image"):
            img_refs.append(sl["main"]["image"])
        if layout == "grid_2x2":
            for q in sl.get("quads", []):
                if q.get("image"):
                    img_refs.append(q["image"])
        for ref in img_refs:
            rp = resolve_asset(deck_dir, ref)
            if rp is None or not rp.exists():
                errors.append(f"{tag} 引用的本地图片不存在：{ref}")

        # 要点密度与 Emoji 检查
        def scan_points(obj: Any, where: str, slide_tag: str = tag) -> None:
            if isinstance(obj, dict):
                for k, v in obj.items():
                    if k in ("title", "headline", "label") and isinstance(v, str) and EMOJI_RE.search(v):
                        errors.append(f"{slide_tag} {where}.{k} 禁止使用功能性 Emoji")
                    if k == "points" and isinstance(v, list):
                        if len(v) > 7:
                            errors.append(f"{slide_tag} {where}.points 达 {len(v)} 条（上限 7 条，请拆页）")
                        elif len(v) > 5:
                            warnings.append(f"{slide_tag} {where}.points 有 {len(v)} 条，建议精简至 3–5 条")
                        for item in v:
                            if len(str(item)) > 72:
                                warnings.append(f"{slide_tag} {where} 存在超过 72 字的长要点，建议移入 notes")
                    else:
                        scan_points(v, f"{where}.{k}", slide_tag)
            elif isinstance(obj, list):
                for idx_i, item in enumerate(obj):
                    scan_points(item, f"{where}[{idx_i}]", slide_tag)

        scan_points(sl, "slide", tag)

    # 防单调检查：连续 3 页正文同版式告警
    for i in range(2, len(content_layouts)):
        if content_layouts[i] == content_layouts[i - 1] == content_layouts[i - 2]:
            warnings.append(f"连续 3 页正文均使用 '{content_layouts[i]}' 版式，建议穿插对比/图表/架构/时间轴")

    if mode == "final" and placeholders > 0:
        msg = f"终稿仍有 {placeholders} 页含未填占位框"
        if strict:
            errors.append(msg)
        else:
            warnings.append(msg)

    return {
        "ok": len(errors) == 0,
        "slide_count": len(slides),
        "placeholders": placeholders,
        "contrast": ratios,
        "errors": errors,
        "warnings": warnings,
    }


def cmd_init(args: argparse.Namespace) -> int:
    target = Path(args.dir)
    target.mkdir(parents=True, exist_ok=True)
    (target / "assets").mkdir(exist_ok=True)
    (target / "out").mkdir(exist_ok=True)
    deck_path = target / "deck.json"
    if deck_path.exists():
        print(f"已存在 {deck_path}，拒绝覆盖", file=sys.stderr)
        return 1
    starter = {
        "title": args.title,
        "theme": args.theme,
        "audience": "待填写（给谁看）",
        "goal": "待填写（希望对方做出的判断）",
        "font": DEFAULT_FONT,
        "demo": False,
        "meta": {"speaker": "待填写", "date": "2026-12-27", "org": "待填写"},
        "slides": [
            {"layout": "cover", "eyebrow": "专题汇报", "title": args.title, "subtitle": "待补充副标题", "notes": "开场口播"},
            {
                "layout": "hero_bento",
                "eyebrow": "01 · 核心结论",
                "title": "待改为结论型标题（直接说出本页核心判断）",
                "hero": {"label": "核心指标", "value": "待补实测指标", "placeholder": True, "body": ""},
                "focus": {"label": "核心判断", "headline": "待填判断", "points": ["支撑要点一", "支撑要点二"]},
                "bottom": [
                    {"label": "辅助指标一", "value": "待补", "note": "补充口径", "placeholder": True},
                    {"label": "辅助指标二", "value": "待补", "note": "补充口径", "placeholder": True},
                    {"label": "辅助指标三", "value": "待补", "note": "补充口径", "placeholder": True},
                ],
                "notes": "在此写口播细节，不把长段落塞进卡片。",
            },
        ],
    }
    deck_path.write_text(json.dumps(starter, ensure_ascii=False, indent=2), encoding="utf-8")
    (target / "sources.md").write_text("# 数据与图片出处台账\n\n| 页码 | 指标/资产 | 来源文件或链接 | 状态 |\n|---|---|---|---|\n", encoding="utf-8")
    (target / "outline.json").write_text(
        json.dumps({"ppt_outline": {"cover": {"title": args.title, "sub_title": "", "content": []}, "table_of_contents": {"title": "目录", "content": []}, "parts": [], "end_page": {"title": "总结与下一步", "content": []}}}, ensure_ascii=False, indent=2),
        encoding="utf-8",
    )
    print(f"已初始化工作区：{target}")
    return 0


def cmd_inspect_template(args: argparse.Namespace) -> int:
    path = Path(args.file)
    if not path.exists():
        print(f"模板不存在：{path}", file=sys.stderr)
        return 1
    prs = Presentation(str(path))
    layouts = []
    for i, lay in enumerate(prs.slide_layouts):
        phs = [
            {
                "idx": ph.placeholder_format.idx,
                "name": ph.name,
                "box_in": [round(ph.left / 914400, 2), round(ph.top / 914400, 2), round(ph.width / 914400, 2), round(ph.height / 914400, 2)],
            }
            for ph in lay.placeholders
        ]
        layouts.append({"index": i, "name": lay.name, "placeholders": phs})
    colors = {}
    with zipfile.ZipFile(path) as zf:
        if "ppt/theme/theme1.xml" in zf.namelist():
            root = ET.fromstring(zf.read("ppt/theme/theme1.xml"))
            ns = {"a": "http://schemas.openxmlformats.org/drawingml/2006/main"}
            scheme = root.find(".//a:clrScheme", ns)
            if scheme is not None:
                for child in scheme:
                    tag = child.tag.split("}")[-1]
                    srgb = child.find("a:srgbClr", ns)
                    if srgb is not None and "val" in srgb.attrib:
                        colors[tag] = "#" + srgb.attrib["val"]
    out = {
        "file": str(path),
        "slide_size_in": [round(prs.slide_width / 914400, 3), round(prs.slide_height / 914400, 3)],
        "slide_count": len(prs.slides),
        "theme_colors": colors,
        "layouts": layouts,
    }
    print(json.dumps(out, ensure_ascii=False, indent=2))
    return 0


def cmd_check(args: argparse.Namespace) -> int:
    path = Path(args.deck)
    deck = json.loads(path.read_text(encoding="utf-8-sig"))
    rep = validate_deck(deck, path.parent, mode=args.mode, strict=args.strict)
    print(json.dumps(rep, ensure_ascii=False, indent=2))
    return 0 if rep["ok"] else 1


def cmd_build(args: argparse.Namespace) -> int:
    deck_path = Path(args.deck)
    deck_dir = deck_path.parent
    deck = json.loads(deck_path.read_text(encoding="utf-8-sig"))
    rep = validate_deck(deck, deck_dir, mode=args.mode, strict=False)
    if not rep["ok"]:
        print("check 未通过，中止编译：", file=sys.stderr)
        print(json.dumps(rep, ensure_ascii=False, indent=2), file=sys.stderr)
        return 1

    out_dir = Path(args.out)
    out_dir.mkdir(parents=True, exist_ok=True)
    draft = args.mode == "draft"
    theme = DRAFT_THEME if draft else THEMES[deck["theme"]]

    if args.template:
        prs = Presentation(args.template)
        slide_layout = prs.slide_layouts[args.layout_index]
    else:
        prs = Presentation()
        prs.slide_width = Inches(SLIDE_W_IN)
        prs.slide_height = Inches(SLIDE_H_IN)
        slide_layout = prs.slide_layouts[6]

    total = len(deck["slides"])
    for idx, sl in enumerate(deck["slides"], start=1):
        slide = prs.slides.add_slide(slide_layout)
        build_slide_pptx(slide, sl, idx, total, deck, deck_dir, theme, draft)

    pptx_name = "deck-draft.pptx" if draft else "deck.pptx"
    pptx_path = out_dir / pptx_name
    prs.save(str(pptx_path))

    html_name = "preview-draft.html" if draft else "preview.html"
    html_path = out_dir / html_name
    html_path.write_text(render_html_deck(deck, deck_dir, theme, draft), encoding="utf-8")

    svg_count = 0
    if args.svg:
        svg_dir = out_dir / ("svg-draft" if draft else "svg")
        svg_dir.mkdir(exist_ok=True)
        for idx, sl in enumerate(deck["slides"], start=1):
            sp = svg_dir / f"slide-{idx:02d}.svg"
            sp.write_text(render_svg_slide(sl, idx, total, deck, theme), encoding="utf-8")
            svg_count += 1

    summary = {
        "mode": args.mode,
        "theme": "draft-wireframe" if draft else deck["theme"],
        "pptx": str(pptx_path),
        "html": str(html_path),
        "svg_files": svg_count,
        "slides": total,
        "warnings": rep["warnings"],
    }
    (out_dir / "build-manifest.json").write_text(json.dumps(summary, ensure_ascii=False, indent=2), encoding="utf-8")
    print(json.dumps(summary, ensure_ascii=False, indent=2))
    return 0


def make_contact_sheet(pngs: list[Path], out_path: Path, cols: int = 2) -> None:
    from PIL import Image

    if not pngs:
        return
    thumbs = []
    tw, th = 640, 360
    for p in pngs:
        with Image.open(p) as im:
            rgb_im = im.convert("RGB")
            rgb_im.thumbnail((tw, th))
            tile = Image.new("RGB", (tw, th), (240, 244, 248))
            tile.paste(rgb_im, ((tw - rgb_im.width) // 2, (th - rgb_im.height) // 2))
            thumbs.append(tile)
    rows = (len(thumbs) + cols - 1) // cols
    pad = 16
    sheet = Image.new("RGB", (cols * tw + (cols + 1) * pad, rows * th + (rows + 1) * pad), (226, 232, 240))
    for i, tile in enumerate(thumbs):
        r, c = divmod(i, cols)
        sheet.paste(tile, (pad + c * (tw + pad), pad + r * (th + pad)))
    sheet.save(out_path)


def audit_pptx(pptx_path: Path) -> dict[str, Any]:
    prs = Presentation(str(pptx_path))
    w_in = prs.slide_width / 914400
    h_in = prs.slide_height / 914400
    oob: list[str] = []
    charts = tables = pictures = notes_ok = runs_total = runs_ea = 0
    for si, sl in enumerate(prs.slides, start=1):
        if sl.has_notes_slide and sl.notes_slide.notes_text_frame.text.strip():
            notes_ok += 1
        for shp in sl.shapes:
            if shp.left is not None and shp.top is not None:
                l_in = shp.left / 914400
                t_in = shp.top / 914400
                r_in = (shp.left + shp.width) / 914400
                b_in = (shp.top + shp.height) / 914400
                if l_in < -0.05 or t_in < -0.05 or r_in > w_in + 0.08 or b_in > h_in + 0.08:
                    oob.append(f"P{si}:{shp.name} [{l_in:.2f},{t_in:.2f},{r_in:.2f},{b_in:.2f}]")
            if getattr(shp, "has_chart", False):
                charts += 1
            if getattr(shp, "has_table", False):
                tables += 1
            if shp.shape_type == 13:  # PICTURE
                pictures += 1
            if shp.has_text_frame:
                for p in shp.text_frame.paragraphs:
                    for run in p.runs:
                        if run.text.strip():
                            runs_total += 1
                            rpr = run._r.find(qn("a:rPr"))
                            if rpr is not None and rpr.find(qn("a:ea")) is not None:
                                runs_ea += 1
    return {
        "slides": len(prs.slides),
        "out_of_bounds": oob,
        "native_charts": charts,
        "native_tables": tables,
        "pictures": pictures,
        "slides_with_notes": notes_ok,
        "ea_font_coverage": round(runs_ea / max(1, runs_total), 3),
    }


def render_pptx_via_com(pptx_path: Path, preview_dir: Path) -> dict[str, Any]:
    """调用 Windows Microsoft PowerPoint COM 导出 PDF 再用 pymupdf 转 PNG，异常亦成对释放。"""
    try:
        import pymupdf
        import pythoncom
        import win32com.client
    except (ImportError, OSError) as exc:
        return {"rendered": False, "reason": f"缺少依赖：{exc}"}

    pdf_path = preview_dir / "deck-powerpoint.pdf"
    app = None
    pres = None
    com_error = getattr(pythoncom, "com_error", RuntimeError)
    pythoncom.CoInitialize()
    try:
        app = win32com.client.DispatchEx("PowerPoint.Application")
        pres = app.Presentations.Open(str(pptx_path.resolve()), ReadOnly=True, Untitled=False, WithWindow=False)
        pres.SaveAs(str(pdf_path.resolve()), 32)  # ppSaveAsPDF
    except (com_error, AttributeError, OSError, RuntimeError) as exc:
        return {"rendered": False, "reason": f"PowerPoint COM 失败：{exc}"}
    finally:
        if pres is not None:
            with contextlib.suppress(com_error, AttributeError, OSError):
                pres.Close()
        if app is not None:
            with contextlib.suppress(com_error, AttributeError, OSError):
                app.Quit()
        pythoncom.CoUninitialize()

    pngs: list[Path] = []
    doc = pymupdf.open(str(pdf_path))
    try:
        for i, page in enumerate(doc, start=1):
            pix = page.get_pixmap(dpi=130)
            out_png = preview_dir / f"pptx-slide-{i:02d}.png"
            pix.save(str(out_png))
            pngs.append(out_png)
    finally:
        doc.close()

    sheet = preview_dir / "pptx_contact_sheet.png"
    make_contact_sheet(pngs, sheet)
    return {"rendered": True, "pdf": str(pdf_path), "pages": len(pngs), "contact_sheet": str(sheet)}


def cmd_audit(args: argparse.Namespace) -> int:
    out_dir = Path(args.out_dir)
    pptx_path = out_dir / "deck.pptx"
    if not pptx_path.exists():
        pptx_path = out_dir / "deck-draft.pptx"
    html_path = out_dir / "preview.html"
    if not html_path.exists():
        html_path = out_dir / "preview-draft.html"
    preview_dir = out_dir / "preview"
    preview_dir.mkdir(parents=True, exist_ok=True)

    report: dict[str, Any] = {}
    if pptx_path.exists():
        report["pptx"] = audit_pptx(pptx_path)
    if html_path.exists():
        html_text = html_path.read_text(encoding="utf-8")
        ext_urls = re.findall(r'(?:src|href)=["\'](https?://[^"\']+)["\']', html_text, re.IGNORECASE)
        report["html_external_urls"] = ext_urls
        try:
            from playwright.sync_api import Error as PlaywrightError
            from playwright.sync_api import sync_playwright

            pngs: list[Path] = []
            with sync_playwright() as pw:
                browser = pw.chromium.launch()
                page = browser.new_page(viewport={"width": 1280, "height": 720})
                page.goto(html_path.as_uri())
                total = page.locator(".slide").count()
                overflow_1280 = False
                for i in range(1, total + 1):
                    if i > 1:
                        page.keyboard.press("ArrowRight")
                    if page.evaluate("document.documentElement.scrollWidth > window.innerWidth"):
                        overflow_1280 = True
                    p = preview_dir / f"html-slide-{i:02d}.png"
                    page.screenshot(path=str(p), full_page=True)
                    pngs.append(p)
                page.emulate_media(reduced_motion="reduce")
                rm = page.locator(".slide").first.evaluate("el => getComputedStyle(el).transitionDuration")
                page.emulate_media(media="print")
                pr_vis = page.locator(".slide").evaluate_all(
                    "els => els.filter(e => getComputedStyle(e).display !== 'none' && Number(getComputedStyle(e).opacity) === 1).length"
                )
                page.emulate_media(media="screen")
                page.set_viewport_size({"width": 390, "height": 844})
                page.keyboard.press("Home")
                ov390 = page.evaluate("document.documentElement.scrollWidth > window.innerWidth")
                browser.close()
            make_contact_sheet(pngs, preview_dir / "html_contact_sheet.png")
            report["html_browser"] = {
                "slides": len(pngs),
                "overflow_1280": overflow_1280,
                "overflow_390": ov390,
                "reduced_motion_transition": rm,
                "print_visible_slides": pr_vis,
                "contact_sheet": str(preview_dir / "html_contact_sheet.png"),
            }
        except (ImportError, OSError, PlaywrightError, RuntimeError) as exc:
            report["html_browser"] = {"rendered": False, "reason": str(exc)}

    if args.render_pptx and pptx_path.exists():
        report["pptx_render"] = render_pptx_via_com(pptx_path, preview_dir)
    else:
        report["pptx_render"] = {"rendered": False, "reason": "未传 --render-pptx"}

    (out_dir / "audit-report.json").write_text(json.dumps(report, ensure_ascii=False, indent=2), encoding="utf-8")
    print(json.dumps(report, ensure_ascii=False, indent=2))
    bad_oob = bool(report.get("pptx", {}).get("out_of_bounds"))
    return 1 if bad_oob else 0


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description="ppt-craft 演示文稿确定性工具链")
    sub = parser.add_subparsers(dest="cmd", required=True)

    p_init = sub.add_parser("init")
    p_init.add_argument("dir")
    p_init.add_argument("--title", required=True)
    p_init.add_argument("--theme", default="blueprint-blue", choices=sorted(THEMES))
    p_init.set_defaults(func=cmd_init)

    p_ins = sub.add_parser("inspect-template")
    p_ins.add_argument("file")
    p_ins.set_defaults(func=cmd_inspect_template)

    p_chk = sub.add_parser("check")
    p_chk.add_argument("deck")
    p_chk.add_argument("--mode", default="final", choices=("draft", "final"))
    p_chk.add_argument("--strict", action="store_true")
    p_chk.set_defaults(func=cmd_check)

    p_bld = sub.add_parser("build")
    p_bld.add_argument("deck")
    p_bld.add_argument("--out", required=True)
    p_bld.add_argument("--mode", default="final", choices=("draft", "final"))
    p_bld.add_argument("--svg", action="store_true")
    p_bld.add_argument("--template")
    p_bld.add_argument("--layout-index", type=int, default=6)
    p_bld.set_defaults(func=cmd_build)

    p_aud = sub.add_parser("audit")
    p_aud.add_argument("out_dir")
    p_aud.add_argument("--render-pptx", action="store_true")
    p_aud.set_defaults(func=cmd_audit)
    return parser


def main() -> None:
    parser = build_parser()
    args = parser.parse_args()
    sys.exit(args.func(args))


if __name__ == "__main__":
    main()
