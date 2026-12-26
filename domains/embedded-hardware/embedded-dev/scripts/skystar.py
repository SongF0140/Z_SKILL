"""只读查询天空星 STM32F407VET6 板级资料、工程和编译记录。"""
import argparse
import json
import re
import sys
from pathlib import Path

CATALOG = Path("01_MCU/STM32/Materials/F407VET6/catalog.json")


def inside(root, name):
    path = Path(name)
    if path.anchor or ".." in path.parts:
        raise ValueError(f"需要工作区内的相对路径 {name}")
    resolved = (root / path).resolve()
    if not resolved.is_relative_to(root):
        raise ValueError(f"链接超出工作区 {name}")
    return resolved


def normalize(text):
    return text.casefold().replace("iic", "i2c").replace("i²c", "i2c").replace("-", "").replace("_", "")


def matches(word, row, corpus):
    # Board example numbers and GPIO names overlap with longer model numbers and pins.
    if re.fullmatch(r"0[0-9]{2}", word):
        return row["group"] == "代码例程" and row["id"].startswith(word)
    if re.fullmatch(r"p[a-k][0-9]{1,2}", word):
        return re.search(word + r"(?![0-9])", corpus) is not None
    return word in corpus


def lookup(workspace, query):
    root = workspace.resolve()
    catalog = inside(root, CATALOG).read_text(encoding="utf-8-sig")
    data = json.loads(catalog)
    if data["board"] != "STM32F407VET6" or data["device"] != "STM32F407VETx":
        raise ValueError("目录与天空星 STM32F407VET6 不匹配")
    words = normalize(query).split()
    if not words:
        raise ValueError("需要型号、外设或资料名")
    for row in data["entries"]:
        title = f'{row["group"]} · {row["title"]} · {row["id"]}'
        corpus = normalize(" ".join([title, row.get("note", ""), *row.get("drivers", [])]))
        if not all(matches(word, row, corpus) for word in words):
            continue

        folder = inside(root, row["folder"])
        if not folder.is_dir():
            raise FileNotFoundError(folder)
        lines = [title]
        if row.get("note"):
            lines.append(row["note"])
        files = []
        if "project" in row:
            files.extend([("本机工程", row["local"]), ("厂家工程", row["project"]), ("入口", "app/main.c")])
            files.extend(("驱动", name) for name in row.get("drivers", []))
        if row.get("focus"):
            files.append(("查阅", row["focus"]))
        for label, name in files:
            path = inside(folder, name)
            if not path.is_file():
                raise FileNotFoundError(path)
            lines.append(f"{label}  {path}")
        if not files:
            lines.append(f"目录  {folder}")
        if build := row.get("build"):
            log = inside(root, build["log"])
            if not log.is_file():
                raise FileNotFoundError(log)
            lines.append(f'归档编译记录  {build["errors"]} 错误，{build["warnings"]} 警告  {log}')
        yield "\n".join(lines)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("query", nargs="+", help="多个词取交集，如 014 硬件SPI")
    parser.add_argument("--workspace", type=Path, default=Path("D:/EMBEDDED_WORKSPACE"),
                        help="含 01_MCU 的本地工作区")
    args = parser.parse_args()
    try:
        results = list(lookup(args.workspace, " ".join(args.query)))
    except (OSError, ValueError, TypeError, KeyError, RuntimeError) as exc:
        print(f"资料不可用，请核对 --workspace 和目录清单。{exc}", file=sys.stderr)
        return 2
    if not results:
        print("未命中天空星板级资料")
        return 1
    print("\n\n".join(results))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
