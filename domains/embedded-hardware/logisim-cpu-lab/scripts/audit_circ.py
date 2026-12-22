"""Static auditor for Logisim 2.7.1 .circ files.

Checks:
  - <toolbar> (9 items) and <mappings> (3 items)
  - 10px grid alignment on component/wire coordinates
  - Tree-style intermediate tunnels (_L0_0, _s0_0, zb00, etc.)
  - Subcircuits containing hidden Clock components (should expose CLK Pin instead)
  - Decoder components missing disabled="0"
  - Multi-input OR/NOR gate, tunnel count & subcircuit reuse summary
"""
from __future__ import annotations

import argparse
import re
import sys
import xml.etree.ElementTree as ET
from pathlib import Path

TREE_TUNNEL_RE = re.compile(r"(_L\d+_\d+|_s\d+_\d+|^z[a-g]\d+$)")
COORD_RE = re.compile(r"\((-?\d+),(-?\d+)\)")


def parse_xy(text: str | None) -> tuple[int, int] | None:
    if not text:
        return None
    m = COORD_RE.fullmatch(text.strip())
    if not m:
        return None
    return int(m.group(1)), int(m.group(2))


def audit_file(path: Path) -> tuple[int, int]:
    errors = 0
    warns = 0
    try:
        tree = ET.parse(path)
    except ET.ParseError as exc:
        print(f"[ERROR] {path}: XML parse error: {exc}")
        return 1, 0

    root = tree.getroot()
    tb = root.find("toolbar")
    mp = root.find("mappings")
    tb_n = len(tb) if tb is not None else 0
    mp_n = len(mp) if mp is not None else 0
    if tb_n != 9 or mp_n != 3:
        print(f"[ERROR] {path}: toolbar={tb_n} (expect 9), mappings={mp_n} (expect 3) -> run patch_toolbar.py")
        errors += 1

    circuit_names = {c.attrib.get("name", "") for c in root.findall("circuit")}
    subcircuit_used: set[str] = set()
    for circ in root.findall("circuit"):
        for comp in circ.findall("comp"):
            nm = comp.attrib.get("name", "")
            if nm in circuit_names and "lib" not in comp.attrib and nm != circ.attrib.get("name"):
                subcircuit_used.add(nm)

    for circ in root.findall("circuit"):
        cname = circ.attrib.get("name", "<unnamed>")
        tree_tunnels: set[str] = set()
        offgrid_comps: list[str] = []
        bad_decoders: list[str] = []
        hidden_clocks: list[str] = []
        gates: dict[tuple[str, int], int] = {}
        reused: set[str] = set()
        tunnel_count = 0

        for comp in circ.findall("comp"):
            nm = comp.attrib.get("name", "")
            loc = comp.attrib.get("loc", "")
            xy = parse_xy(loc)
            if xy and (xy[0] % 10 != 0 or xy[1] % 10 != 0) and nm != "Text":
                offgrid_comps.append(f"{nm}@{loc}")

            if nm in ("OR Gate", "NOR Gate"):
                inp = 2
                for a in comp.findall("a"):
                    if a.attrib.get("name") == "inputs":
                        inp = int(a.attrib.get("val", "2"))
                gates[(nm, inp)] = gates.get((nm, inp), 0) + 1
            elif nm == "Tunnel":
                tunnel_count += 1
                for a in comp.findall("a"):
                    if a.attrib.get("name") == "label":
                        lbl = a.attrib.get("val", "")
                        if TREE_TUNNEL_RE.search(lbl):
                            tree_tunnels.add(lbl)
            elif nm == "Clock" and cname in subcircuit_used:
                hidden_clocks.append(f"Clock@{loc}")
            elif nm == "Decoder":
                dis = None
                for a in comp.findall("a"):
                    if a.attrib.get("name") == "disabled":
                        dis = a.attrib.get("val")
                if dis != "0":
                    bad_decoders.append(f"Decoder@{loc}(disabled={dis})")
            elif nm in circuit_names and "lib" not in comp.attrib:
                reused.add(nm)

        if tree_tunnels:
            print(f"[ERROR] {path}::{cname}: tree tunnels found: {sorted(tree_tunnels)[:8]} (n={len(tree_tunnels)})")
            errors += 1
        if hidden_clocks:
            print(f"[ERROR] {path}::{cname}: subcircuit hides Clock {hidden_clocks} -> expose CLK input Pin instead")
            errors += 1
        if offgrid_comps:
            print(f"[WARN]  {path}::{cname}: off-grid components: {offgrid_comps[:6]} (n={len(offgrid_comps)})")
            warns += 1
        if bad_decoders:
            print(f"[WARN]  {path}::{cname}: Decoder without disabled='0': {bad_decoders}")
            warns += 1

        if gates or reused or tunnel_count:
            g_str = ", ".join(f"{k[0].replace(' Gate', '')}({k[1]})x{v}" for k, v in sorted(gates.items()))
            r_str = f" | reuses={sorted(reused)}" if reused else ""
            t_str = f" | tunnels={tunnel_count}" if tunnel_count else ""
            print(f"  [OK] {path.name}::{cname}: {g_str or 'no OR/NOR'}{t_str}{r_str}")

    return errors, warns


def main() -> int:
    parser = argparse.ArgumentParser(description="Audit Logisim 2.7.1 .circ file(s).")
    parser.add_argument("target", help="Path to a .circ file or directory to scan recursively")
    args = parser.parse_args()

    target = Path(args.target)
    files = [target] if target.is_file() else sorted(target.rglob("*.circ"))
    if not files:
        print(f"No .circ files found under {target}")
        return 1

    total_err = 0
    total_warn = 0
    for f in files:
        e, w = audit_file(f)
        total_err += e
        total_warn += w

    print(f"\nSUMMARY: files={len(files)}, errors={total_err}, warnings={total_warn}")
    return 1 if total_err else 0


if __name__ == "__main__":
    sys.exit(main())
