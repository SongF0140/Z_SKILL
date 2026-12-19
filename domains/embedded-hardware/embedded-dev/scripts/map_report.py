"""Offline read-only memory report for GCC and Keil ARMCC/ARMCLANG .map files."""

import argparse
import json
import re
import sys
from pathlib import Path

KEIL_RO_RE = re.compile(r"Total RO\s+Size\s*\([^)]+\)\s+(\d+)")
KEIL_RW_RE = re.compile(r"Total RW\s+Size\s*\([^)]+\)\s+(\d+)")
KEIL_ROM_RE = re.compile(r"Total ROM\s+Size\s*\([^)]+\)\s+(\d+)")
KEIL_SUMMARY_RE = re.compile(
    r"Code=(\d+)\s+RO-data=(\d+)\s+RW-data=(\d+)\s+ZI-data=(\d+)"
)
GCC_SEC_RE = re.compile(
    r"^\s*(\.(?:text|rodata|data|bss|isr_vector|flash\.text|flash\.rodata|dram0\.data|dram0\.bss|iram0\.text))\s+"
    r"(0x[0-9a-fA-F]+)\s+(0x[0-9a-fA-F]+)\b"
)
GCC_SYM_RE = re.compile(
    r"^\s*0x([0-9a-fA-F]+)\s+(0x[0-9a-fA-F]+)\s+([A-Za-z_][A-Za-z0-9_.$]*)\s*$"
)
GCC_MEM_RE = re.compile(
    r"^\s*(FLASH|ROM|RAM|SRAM|IRAM)\s+0x[0-9a-fA-F]+\s+0x([0-9a-fA-F]+)\b",
    re.IGNORECASE,
)


def parse_size(text: str) -> int:
    t = text.strip().upper()
    if t.startswith("0X"):
        return int(t, 16)
    mult = 1
    if t.endswith("KB"):
        mult, t = 1024, t[:-2]
    elif t.endswith("K"):
        mult, t = 1024, t[:-1]
    elif t.endswith("MB"):
        mult, t = 1024 * 1024, t[:-2]
    elif t.endswith("M"):
        mult, t = 1024 * 1024, t[:-1]
    elif t.endswith("B"):
        t = t[:-1]
    return int(float(t) * mult)


def parse_map(path: Path) -> dict:
    raw = path.read_text(encoding="utf-8", errors="replace")
    m_sum = KEIL_SUMMARY_RE.search(raw)
    m_ro = KEIL_RO_RE.search(raw)
    m_rw = KEIL_RW_RE.search(raw)
    m_rom = KEIL_ROM_RE.search(raw)
    if m_sum or (m_ro and m_rw and m_rom):
        sections = {}
        if m_sum:
            code, ro_d, rw_d, zi_d = (int(x) for x in m_sum.groups())
            sections = {"code": code, "ro_data": ro_d, "rw_data": rw_d, "zi_data": zi_d}
            flash_used = code + ro_d + rw_d
            ram_used = rw_d + zi_d
        else:
            flash_used = int(m_rom.group(1))
            ram_used = int(m_rw.group(1))
            sections = {"ro_size": int(m_ro.group(1)), "rw_size": ram_used, "rom_size": flash_used}
        return {
            "format": "keil",
            "path": str(path),
            "flash_used": flash_used,
            "ram_used": ram_used,
            "flash_total": None,
            "ram_total": None,
            "sections": sections,
            "top_symbols": [],
        }

    sections: dict[str, int] = {}
    symbols: list[tuple[int, str]] = []
    flash_total = None
    ram_total = None
    in_mem = False
    for line in raw.splitlines():
        if line.strip().startswith("Memory Configuration"):
            in_mem = True
            continue
        if in_mem:
            if line.strip().startswith("Linker script"):
                in_mem = False
            else:
                mm = GCC_MEM_RE.match(line)
                if mm:
                    name, size_hex = mm.group(1).upper(), mm.group(2)
                    val = int(size_hex, 16)
                    if name in ("FLASH", "ROM") and flash_total is None:
                        flash_total = val
                    elif name in ("RAM", "SRAM") and ram_total is None:
                        ram_total = val
        ms = GCC_SEC_RE.match(line)
        if ms:
            sec, _, sz_hex = ms.groups()
            sz = int(sz_hex, 16)
            sections[sec] = sections.get(sec, 0) + sz
            continue
        my = GCC_SYM_RE.match(line)
        if my:
            sz = int(my.group(2), 16)
            if sz > 0:
                symbols.append((sz, my.group(3)))

    if not sections:
        raise ValueError(f"Unrecognized .map format: {path}")

    flash_used = (
        sections.get(".isr_vector", 0)
        + sections.get(".text", 0)
        + sections.get(".rodata", 0)
        + sections.get(".data", 0)
        + sections.get(".flash.text", 0)
        + sections.get(".flash.rodata", 0)
    )
    ram_used = (
        sections.get(".data", 0)
        + sections.get(".bss", 0)
        + sections.get(".dram0.data", 0)
        + sections.get(".dram0.bss", 0)
    )
    symbols.sort(reverse=True)
    return {
        "format": "gcc",
        "path": str(path),
        "flash_used": flash_used,
        "ram_used": ram_used,
        "flash_total": flash_total,
        "ram_total": ram_total,
        "sections": sections,
        "top_symbols": [{"name": n, "size": s} for s, n in symbols],
    }


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("map_file", type=Path)
    parser.add_argument("--compare", type=Path, help="Baseline .map file for delta report")
    parser.add_argument("--flash-bytes", help="Override total Flash size (e.g. 65536 or 64K)")
    parser.add_argument("--ram-bytes", help="Override total RAM size (e.g. 20480 or 20K)")
    parser.add_argument("--top", type=int, default=10)
    parser.add_argument("--warn-percent", type=float, default=85.0)
    args = parser.parse_args()

    try:
        cur = parse_map(args.map_file)
        if args.flash_bytes:
            cur["flash_total"] = parse_size(args.flash_bytes)
        if args.ram_bytes:
            cur["ram_total"] = parse_size(args.ram_bytes)
        cur["top_symbols"] = cur["top_symbols"][: max(0, args.top)]

        warnings = []
        for kind in ("flash", "ram"):
            used = cur[f"{kind}_used"]
            total = cur[f"{kind}_total"]
            if total and total > 0:
                pct = round(used * 100.0 / total, 2)
                cur[f"{kind}_percent"] = pct
                if pct >= args.warn_percent:
                    warnings.append(f"{kind.upper()} usage {pct}% >= {args.warn_percent}%")
        cur["warnings"] = warnings

        if args.compare:
            base = parse_map(args.compare)
            cur["delta"] = {
                "baseline": str(args.compare),
                "flash_bytes": cur["flash_used"] - base["flash_used"],
                "ram_bytes": cur["ram_used"] - base["ram_used"],
            }
    except (OSError, ValueError) as exc:
        print(json.dumps({"status": "failure", "error": str(exc)}, ensure_ascii=False))
        return 2

    print(json.dumps(cur, ensure_ascii=False, indent=2))
    return 1 if warnings else 0


if __name__ == "__main__":
    sys.exit(main())
