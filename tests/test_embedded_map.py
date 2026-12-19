import json
import subprocess
import sys
from pathlib import Path

SCRIPT = (
    Path(__file__).resolve().parents[1]
    / "domains/embedded-hardware/embedded-dev/scripts/map_report.py"
)

GCC_MAP_BASE = """
Memory Configuration
Name             Origin             Length             Attributes
FLASH            0x08000000         0x00010000         xr
RAM              0x20000000         0x00005000         xrw
Linker script and memory map
.text           0x08000000      0x1000
.rodata         0x08001000       0x200
.data           0x20000000       0x100
.bss            0x20000100       0x400
"""

GCC_MAP_BIG = """
Memory Configuration
Name             Origin             Length             Attributes
FLASH            0x08000000         0x00010000         xr
RAM              0x20000000         0x00005000         xrw
Linker script and memory map
.text           0x08000000      0xe000
.rodata         0x0800e000       0x400
.data           0x20000000       0x200
.bss            0x20000200       0x800
"""

KEIL_MAP = """
Program Size: Code=2892 RO-data=268 RW-data=52 ZI-data=2052
Total RO  Size (Code + RO Data)                 3160 (   3.09kB)
Total RW  Size (RW Data + ZI Data)              2104 (   2.05kB)
Total ROM Size (Code + RO Data + RW Data)       3212 (   3.14kB)
"""


def run(*args):
    return subprocess.run(
        [sys.executable, "-X", "utf8", str(SCRIPT), *args],
        capture_output=True,
        text=True,
        encoding="utf-8",
        check=False,
    )


def test_gcc_map_and_compare(tmp_path):
    base = tmp_path / "base.map"
    big = tmp_path / "big.map"
    base.write_text(GCC_MAP_BASE, encoding="utf-8")
    big.write_text(GCC_MAP_BIG, encoding="utf-8")

    r0 = run(str(base))
    assert r0.returncode == 0
    d0 = json.loads(r0.stdout)
    assert d0["format"] == "gcc"
    assert d0["flash_used"] == 0x1300
    assert d0["ram_used"] == 0x500

    r1 = run(str(big), "--compare", str(base))
    assert r1.returncode == 1  # exceeds default 85% warn threshold
    d1 = json.loads(r1.stdout)
    assert d1["delta"]["flash_bytes"] == (0xE600 - 0x1300)
    assert d1["warnings"]


def test_keil_map(tmp_path):
    k = tmp_path / "project.map"
    k.write_text(KEIL_MAP, encoding="utf-8")
    r = run(str(k), "--flash-bytes", "64K", "--ram-bytes", "20K")
    assert r.returncode == 0
    d = json.loads(r.stdout)
    assert d["format"] == "keil"
    assert d["flash_used"] == 2892 + 268 + 52
    assert d["ram_used"] == 52 + 2052


def test_invalid_map(tmp_path):
    bad = tmp_path / "bad.map"
    bad.write_text("not a linker map\n", encoding="utf-8")
    r = run(str(bad))
    assert r.returncode == 2
