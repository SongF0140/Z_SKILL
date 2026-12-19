"""Generate an isolated MCU lab or inventory tools and probes without opening them."""

import argparse
import json
import os
import re
import shutil
import subprocess
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
PROBES = re.compile("ST[- ]?LINK|WCH[- ]?Link|J-Link|CMSIS-DAP|DAPLink", re.IGNORECASE)


def _has_link(path: Path) -> bool:
    for p in (path, *path.parents):
        if p.is_symlink():
            return True
        is_junction = getattr(p, "is_junction", None)
        if is_junction and is_junction():
            return True
    return False


def init(dest):
    folder = dest.absolute()
    if folder.exists() or _has_link(folder):
        raise ValueError("需要未占用的普通路径，不覆盖已有工程")
    src = HERE.parent / "assets/vision-link"
    files = [
        p
        for p in src.rglob("*")
        if p.is_file() and "__pycache__" not in p.parts and "build" not in p.parts
    ]
    if not (src / "gate.py").is_file() or any(p.resolve() != p for p in files):
        raise ValueError("模板缺失或含链接")
    folder.mkdir(parents=True, exist_ok=False)
    for p in files:
        target = folder / p.relative_to(src)
        if p.name == "gitignore.in":
            target = folder / ".gitignore"
        target.parent.mkdir(exist_ok=True, parents=True)
        with target.open("xb") as out:
            out.write(p.read_bytes())
    (folder / "tools").mkdir()
    for name in ("layers.py", "fault.py"):
        shutil.copyfile(HERE / name, folder / "tools" / name)
    print(folder)


def probes():
    if os.name == "nt":
        cmd = [
            "powershell.exe",
            "-NoProfile",
            "-NonInteractive",
            "-Command",
            (
                "$ErrorActionPreference='Stop'; [Console]::OutputEncoding=[Text.Encoding]::UTF8; "
                "Get-CimInstance Win32_PnPEntity | Where-Object {$_.Name -match 'ST[- ]?LINK|WCH[- ]?Link|J-Link|CMSIS-DAP|DAPLink'} | "
                "Select-Object Name,Status,ConfigManagerErrorCode | ConvertTo-Json -Compress"
            ),
        ]
        raw = (
            subprocess.run(cmd, capture_output=True, check=True, timeout=25)
            .stdout.decode("utf-8-sig")
            .strip()
        )
        items = json.loads(raw or "[]")
        return items if isinstance(items, list) else [items]
    raw = subprocess.run(
        ["system_profiler", "SPUSBDataType"] if sys.platform == "darwin" else ["lsusb"],
        capture_output=True,
        text=True,
        check=True,
        timeout=15,
    ).stdout
    return [{"Name": m[0], "Status": "enumerated"} for m in PROBES.finditer(raw)]


def doctor(args):
    tools = [
        "gcc",
        "clang",
        "ld.lld",
        "llvm-size",
        "llvm-nm",
        "llvm-objcopy",
        "llvm-addr2line",
        "arm-none-eabi-gcc",
        "arm-none-eabi-addr2line",
        "armclang",
        "fromelf",
        "riscv-none-elf-gcc",
        "riscv64-unknown-elf-gcc",
        "openocd",
        "wlink",
        "JLinkExe",
        "STM32_Programmer_CLI",
    ]
    found = {k: shutil.which(k) for k in tools}
    for folder in args.bin_dir:
        for name in tools:
            found[name] = found[name] or shutil.which(
                name, path=str(folder.resolve(strict=True))
            )
    host = bool(found["gcc"] or found["clang"])
    arm = all(found[n] for n in ("clang", "ld.lld", "llvm-size", "llvm-nm"))
    risc = bool(found["riscv-none-elf-gcc"] or found["riscv64-unknown-elf-gcc"])
    devices = probes() if args.probe else None
    ready = not args.probe or any(
        x.get("Status") in {"OK", "enumerated"}
        and x.get("ConfigManagerErrorCode", 0) == 0
        for x in devices
    )
    print(
        json.dumps(
            {
                "found": {k: v for k, v in found.items() if v},
                "missing": [k for k, v in found.items() if not v],
                "host": host,
                "reference_arm": arm,
                "riscv_compiler": risc,
                "probe_inventory": devices,
                "board_communication": "not tested",
            },
            ensure_ascii=False,
            indent=2,
        )
    )
    return int(
        not (ready and host and {"host": True, "arm": arm, "riscv": risc}[args.require])
    )


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(dest="op", required=True)
    sub.add_parser("init").add_argument("dest", type=Path)
    doc = sub.add_parser("doctor")
    doc.add_argument("--require", choices=["host", "arm", "riscv"], default="host")
    doc.add_argument("--probe", action="store_true")
    doc.add_argument("--bin-dir", action="append", type=Path, default=[])
    args = parser.parse_args()
    if args.op == "init":
        init(args.dest)
        return 0
    return doctor(args)


if __name__ == "__main__":
    try:
        sys.exit(main())
    except (ValueError, OSError, subprocess.SubprocessError) as exc:
        sys.exit(str(exc))
