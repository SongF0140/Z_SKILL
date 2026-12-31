#!/usr/bin/env python3
"""初始化一套实验报告工作目录，并放一份可直接填写的源稿骨架。

用法：
    python init_report.py 报告一-看门狗 --dir D:/lab/reports

产出：
    <dir>/源稿/报告一-看门狗.md      ← 从 assets/report-source-template.md 复制
    <dir>/截图/<报告前缀>/           ← 按 R{n}-NN 命名放图（无连字符时取完整报告名）
    <dir>/截图清单/                  ← 拍摄引导清单
    <dir>/docx/                      ← 成品输出
    <dir>/构建日志/                  ← 编译输出留档
"""
import argparse
import os
import shutil

SKILL_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SKELETON = os.path.join(SKILL_DIR, "assets", "report-source-template.md")


def _normalize_name(raw):
    name = raw.strip()
    if name.lower().endswith(".md"):
        name = name[:-3]
    if not name or name in (".", "..") or "/" in name or "\\" in name or ".." in name:
        raise SystemExit(f"无效报告名：{raw!r}（不能包含路径分隔符或 '..'）")
    prefix = name.split("-", 1)[0].strip() or name
    return name, prefix


def main():
    ap = argparse.ArgumentParser(description="初始化实验报告目录与源稿骨架")
    ap.add_argument("name", help="报告名，如 报告一-看门狗")
    ap.add_argument("--dir", default=".", help="报告根目录，默认当前目录")
    args = ap.parse_args()

    name, prefix = _normalize_name(args.name)
    root = os.path.abspath(args.dir)
    for sub in ("源稿", "docx", "构建日志", "截图清单", os.path.join("截图", prefix)):
        os.makedirs(os.path.join(root, sub), exist_ok=True)

    dst = os.path.join(root, "源稿", f"{name}.md")
    if os.path.exists(dst):
        print("已存在，未覆盖：", dst)
    else:
        shutil.copyfile(SKELETON, dst)
        print("已生成源稿骨架：", dst)

    print("\n目录结构：")
    for sub in sorted(os.listdir(root)):
        if os.path.isdir(os.path.join(root, sub)):
            print("  ", sub + os.sep)
    print("\n下一步：填 COVER 与七章 -> audit_report.py 自检 -> build_report.py 生成 -> check_report.py 核对")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
