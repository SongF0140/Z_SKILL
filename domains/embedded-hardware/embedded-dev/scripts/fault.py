"""Offline ARMv7-M Cortex-M3 basic fault snapshot decoder."""

import argparse
import hashlib
import json
import shutil
import subprocess
import sys
from pathlib import Path

BITS = {
    0: "IACCVIOL",
    1: "DACCVIOL",
    3: "MUNSTKERR",
    4: "MSTKERR",
    8: "IBUSERR",
    9: "PRECISERR",
    10: "IMPRECISERR",
    11: "UNSTKERR",
    12: "STKERR",
    16: "UNDEFINSTR",
    17: "INVSTATE",
    18: "INVPC",
    19: "NOCP",
    24: "UNALIGNED",
    25: "DIVBYZERO",
}


def number(raw):
    v = int(raw, 0) if isinstance(raw, str) else raw
    if type(v) is not int or not 0 <= v <= 0xFFFFFFFF:
        raise ValueError("32-bit unsigned value required")
    return v


def decode(snapshot, elf=None):
    if snapshot["core"] != "cortex-m3":
        raise ValueError("只支持 Cortex-M3 基本异常帧")
    exc = number(snapshot["exc_return"])
    if exc not in (0xFFFFFFF1, 0xFFFFFFF9, 0xFFFFFFFD):
        raise ValueError("unsupported EXC_RETURN")
    status = number(snapshot["cfsr"])
    hard = number(snapshot["hfsr"])
    flags = [name for bit, name in BITS.items() if status & (1 << bit)]
    if hard & (1 << 30):
        flags.append("FORCED")
    if hard & 2:
        flags.append("VECTTBL")
    result = {"stack": "PSP" if exc & 4 else "MSP", "flags": flags, "symbolized": False}
    for mask, key in [(1 << 7, "mmfar"), (1 << 15, "bfar")]:
        if status & mask:
            result[key] = (
                hex(number(snapshot[key])) if key in snapshot else "not captured"
            )
    if status & 0x1818:
        raise ValueError("异常栈不可信，禁止定位 " + str(result))
    words = [number(w) for w in snapshot["frame"]]
    if len(words) != 8 or not words[7] & (1 << 24):
        raise ValueError("basic frame/xPSR invalid")
    pc = words[6]
    result.update(
        pc=hex(pc), lr=hex(words[5]), synthetic=snapshot.get("synthetic", False)
    )
    if status & (1 << 10) or hard & 2:
        result["warning"] = "非精确总线错误或向量读取失败，PC 不能指认故障指令"
        return result
    if elf:
        raw = elf.read_bytes()
        if hashlib.sha256(raw).hexdigest() != snapshot["elf_sha256"]:
            raise ValueError("ELF SHA-256 不匹配")
        if raw[:6] != b"\x7fELF\x01\x01" or raw[18:20] != b"\x28\x00":
            raise ValueError("需 ARM 32-bit little-endian ELF")
        tool = shutil.which("arm-none-eabi-addr2line") or shutil.which("llvm-addr2line")
        if not tool:
            raise ValueError("missing addr2line")
        trace = (
            subprocess.run(
                [tool, "-f", "-C", "-e", str(elf.resolve()), hex(pc & ~1)],
                capture_output=True,
                check=True,
                timeout=10,
            )
            .stdout.decode("utf8", "replace")
            .strip()
        )
        if not trace or "??" in trace or len(trace.splitlines()) < 2:
            raise ValueError("无法定位，核对调试符号和地址")
        result.update(symbolized=True, trace=trace)
    return result


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("snapshot", type=Path)
    parser.add_argument("--elf", type=Path)
    args = parser.parse_args()
    result = decode(json.loads(args.snapshot.read_text("utf-8-sig")), args.elf)
    print(json.dumps(result, ensure_ascii=False, indent=2))
    return int(args.elf is not None and not result["symbolized"])


if __name__ == "__main__":
    try:
        sys.exit(main())
    except (
        ValueError,
        KeyError,
        TypeError,
        OSError,
        subprocess.SubprocessError,
    ) as exc:
        sys.exit(str(exc))
