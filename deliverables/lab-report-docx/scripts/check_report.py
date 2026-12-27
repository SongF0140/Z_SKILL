#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""生成后自检：Word 导 PDF -> 页数 -> 逐页渲染 PNG，并打印每页首行便于定位。

用法：
    python check_report.py <成品.docx> [--pages 0,1,-1] [--out _check] [--dpi 110] [--keep-pdf]

依赖：本机 Word（COM）+ PyMuPDF。仅 Windows 可用；PDF 导出失败时跳过渲染并返回退出码 2。
"""
import argparse
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile

PS_SCRIPT = r"""
$ErrorActionPreference = "Stop"
$cfg = Get-Content -Raw -Encoding UTF8 $env:LABCHECK_ARGS | ConvertFrom-Json
$word = New-Object -ComObject Word.Application
$word.Visible = $false
$word.DisplayAlerts = 0
try {
  $doc = $word.Documents.Open($cfg.docx, $false, $true)
  $pages = $doc.ComputeStatistics(2)
  $words = $doc.ComputeStatistics(0)
  $doc.SaveAs2($cfg.pdf, 17)
  $doc.Close($false)
  Write-Output ("PAGES=" + $pages)
  Write-Output ("WORDS=" + $words)
} finally {
  $word.Quit()
}
"""


def word_to_pdf(docx_path, pdf_path):
    """通过 PowerShell 调 Word COM 导 PDF（无 pywin32 也能用）。返回 (页数, 字数) 或 None"""
    if os.name != "nt":
        return None
    tmp = tempfile.mkdtemp(prefix="labcheck_")
    try:
        ps1 = os.path.join(tmp, "export.ps1")
        with open(ps1, "w", encoding="utf-8-sig") as f:
            f.write(PS_SCRIPT)
        cfg = os.path.join(tmp, "args.json")
        with open(cfg, "w", encoding="utf-8") as f:
            json.dump({"docx": os.path.abspath(docx_path), "pdf": os.path.abspath(pdf_path)}, f, ensure_ascii=False)
        env = dict(os.environ, LABCHECK_ARGS=cfg)
        exe = shutil.which("pwsh") or shutil.which("powershell")
        if not exe:
            return None
        out = subprocess.run([exe, "-NoProfile", "-ExecutionPolicy", "Bypass", "-File", ps1],
                             capture_output=True, text=True, env=env, timeout=300)
        if out.returncode != 0:
            print("[warn] Word 导 PDF 失败：", (out.stderr or out.stdout).strip()[:400])
            return None
        pages = words = None
        for line in out.stdout.splitlines():
            m = re.match(r"PAGES=(\d+)", line.strip())
            if m:
                pages = int(m.group(1))
            m = re.match(r"WORDS=(\d+)", line.strip())
            if m:
                words = int(m.group(1))
        return pages, words
    finally:
        shutil.rmtree(tmp, ignore_errors=True)


def parse_pages(spec, total):
    if not spec or spec == "all":
        return list(range(total))
    idx = []
    for part in spec.split(","):
        part = part.strip()
        if not part:
            continue
        k = int(part)
        idx.append(total + k if k < 0 else k)
    return [k for k in idx if 0 <= k < total]


def main():
    ap = argparse.ArgumentParser(description="实验报告成品自检")
    ap.add_argument("docx")
    ap.add_argument("--pages", default="0,1,-1", help="要渲染的页，0 起算，-1 为末页，默认 0,1,-1；all 为全部")
    ap.add_argument("--out", default="_check", help="PNG 输出目录")
    ap.add_argument("--dpi", type=int, default=110)
    ap.add_argument("--keep-pdf", action="store_true")
    args = ap.parse_args()

    if not os.path.exists(args.docx):
        raise SystemExit("找不到文件: " + args.docx)
    os.makedirs(args.out, exist_ok=True)
    pdf = os.path.join(args.out, os.path.splitext(os.path.basename(args.docx))[0] + ".pdf")

    stat = word_to_pdf(args.docx, pdf)
    if stat and stat[0]:
        print("页数: {}    字数: {}".format(stat[0], stat[1]))
    elif not os.path.exists(pdf):
        print("[warn] 未能经 Word 导出 PDF，跳过渲染。请在 Windows + Word 环境重试。")
        return 2

    try:
        import pymupdf as fitz
    except ImportError:
        import fitz
    doc = fitz.open(pdf)
    total = doc.page_count
    print("PDF 页数: ", total)
    for k in parse_pages(args.pages, total):
        page = doc[k]
        head = " / ".join([l.strip() for l in page.get_text().splitlines() if l.strip()][:2])
        png = os.path.join(args.out, "p{:02d}.png".format(k + 1))
        page.get_pixmap(dpi=args.dpi).save(png)
        print("p{:02d}  {}  -> {}".format(k + 1, head[:70], png))
    doc.close()
    if not args.keep_pdf and os.path.exists(pdf):
        os.remove(pdf)
    return 0


if __name__ == "__main__":
    sys.exit(main())
