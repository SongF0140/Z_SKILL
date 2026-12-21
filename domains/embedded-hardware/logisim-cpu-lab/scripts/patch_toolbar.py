"""Ensure Logisim 2.7.1 .circ file(s) include default 3-item <mappings> and 9-item <toolbar>."""
from __future__ import annotations

import argparse
import sys
import xml.etree.ElementTree as ET
from pathlib import Path

DEFAULT_MAPPINGS_XML = """
<mappings>
  <tool lib="6" map="Button2" name="Menu Tool"/>
  <tool lib="6" map="Button3" name="Menu Tool"/>
  <tool lib="6" map="Ctrl Button1" name="Menu Tool"/>
</mappings>
"""

DEFAULT_TOOLBAR_XML = """
<toolbar>
  <tool lib="6" name="Poke Tool"/>
  <tool lib="6" name="Edit Tool"/>
  <tool lib="6" name="Text Tool"/>
  <sep/>
  <tool lib="0" name="Pin">
    <a name="tristate" val="false"/>
  </tool>
  <tool lib="0" name="Pin">
    <a name="facing" val="west"/>
    <a name="output" val="true"/>
    <a name="labelloc" val="east"/>
  </tool>
  <tool lib="1" name="NOT Gate"/>
  <tool lib="1" name="AND Gate"/>
  <tool lib="1" name="OR Gate"/>
</toolbar>
"""


def patch_file(path: Path) -> bool:
    tree = ET.parse(path)
    root = tree.getroot()
    tb = root.find("toolbar")
    mp = root.find("mappings")
    if tb is not None and len(tb) == 9 and mp is not None and len(mp) == 3:
        return False

    for tag in ("mappings", "toolbar"):
        old = root.find(tag)
        if old is not None:
            root.remove(old)

    # Insert right before first <main> or <circuit>
    insert_idx = len(root)
    for i, child in enumerate(list(root)):
        if child.tag in ("main", "options", "circuit"):
            insert_idx = i
            break

    root.insert(insert_idx, ET.fromstring(DEFAULT_MAPPINGS_XML.strip()))
    root.insert(insert_idx + 1, ET.fromstring(DEFAULT_TOOLBAR_XML.strip()))

    ET.indent(tree, space="  ")
    tree.write(path, encoding="UTF-8", xml_declaration=True)
    return True


def main() -> int:
    parser = argparse.ArgumentParser(description="Patch missing Logisim 2.7.1 toolbar & mappings into .circ file(s).")
    parser.add_argument("target", help="Path to a .circ file or directory")
    args = parser.parse_args()

    target = Path(args.target)
    files = [target] if target.is_file() else sorted(target.rglob("*.circ"))
    if not files:
        print(f"No .circ files found under {target}")
        return 1

    patched = 0
    for f in files:
        if patch_file(f):
            print(f"[PATCHED] {f}")
            patched += 1
        else:
            print(f"[OK]      {f} (already has 9-item toolbar & 3-item mappings)")

    print(f"\nDone: {patched}/{len(files)} file(s) patched.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
