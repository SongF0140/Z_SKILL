"""Read-only checks for explicit seven-layer MCU trees. No preprocessing."""
import argparse
import re
import sys
from pathlib import Path

ALLOWED = {
    "app": {"service", "driver", "bsp", "common", "config"},
    "service": {"driver", "bsp", "common", "config"},
    "driver": {"bsp", "common", "config"},
    "mcu": {"bsp"},
    "bsp": set(),
    "config": set(),
    "common": set(),
}
SOURCE = {".c", ".cpp", ".h", ".hpp", ".cc"}
INCLUDE = re.compile(r'^\s*#\s*include\s*[<"]([^">]+)')
TOKENS = re.compile(r'//[^\n]*|/\*.*?\*/|"(?:\\.|[^"\\])*"|\'(?:\\.|[^\'\\])*\'', re.DOTALL)


def audit(root):
    root = root.resolve(strict=True)
    files = {}
    names = {}
    for layer in ALLOWED:
        base = root / layer
        if not base.is_dir() or base.resolve() != base:
            raise ValueError(f"缺少独立层目录 {layer}")
        for item in base.rglob("*"):
            if item.resolve() != item:
                raise ValueError(f"不支持链接 {item}")
            if item.is_file() and item.suffix.lower() in SOURCE:
                files[item] = layer
                names.setdefault(item.name, []).append(item)
    if not files:
        raise ValueError("无可检查源文件")
    issues = []
    for path, layer in sorted(files.items()):
        rel = path.relative_to(root).as_posix()
        if layer == "bsp" and path.suffix.lower() not in {".h", ".hpp"}:
            issues.append(f"{rel}: BSP 仅放接口头")
        src = path.read_text("utf-8-sig").replace("\\\n", "")
        clean = TOKENS.sub(lambda m: " " + "\n" * m[0].count("\n")
                           if m[0].startswith("/") else m[0], src)
        for n, line in enumerate(clean.splitlines(), 1):
            prefix = f"{rel}:{n}"
            inc = INCLUDE.match(line)
            if inc:
                header = inc[1].replace("\\", "/")
                if layer != "mcu" and re.match(
                    r"(stm32|gd32|ch32|core_cm|core_riscv|cmsis)", header.split("/")[-1], re.IGNORECASE
                ):
                    issues.append(f"{prefix} 厂商头 {header}")
                parts = header.split("/")
                local = (path.parent / header).resolve()
                targets = names.get(parts[-1], [])
                dest = files.get(local)
                if not dest and parts[0] in ALLOWED:
                    dest = parts[0]
                if not dest and len(targets) == 1:
                    dest = files[targets[0]]
                if not dest and len(targets) > 1:
                    issues.append(f"{prefix} 同名头需核实搜索路径 {header}")
                main = layer == "app" and path.name == "main.c" and dest == "mcu"
                if dest and dest != layer and dest not in ALLOWED[layer] and not main:
                    issues.append(f"{prefix} {layer} -> {dest}")
            if layer != "mcu":
                code = TOKENS.sub(" ", line)
                if re.search(r"\bHAL_\w+\s*\(", code):
                    issues.append(f"{prefix} HAL 调用应移到 mcu")
    return len(files), issues


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("root", type=Path)
    args = parser.parse_args()
    try:
        count, issues = audit(args.root)
    except (OSError, ValueError, RuntimeError) as exc:
        print(exc, file=sys.stderr)
        return 2
    print(f"扫描 {count} 个文件，{len(issues)} 项待核")
    for msg in issues:
        print(msg)
    return int(bool(issues))


if __name__ == "__main__":
    sys.exit(main())
