"""Unit tests for domains/embedded-hardware/logisim-cpu-lab."""
from __future__ import annotations

import importlib.util
import tempfile
import unittest
from pathlib import Path

import install

SKILL_DIR = install.SKILL_ROOT / "domains/embedded-hardware/logisim-cpu-lab"


def _load_script(name: str):
    path = SKILL_DIR / "scripts" / f"{name}.py"
    spec = importlib.util.spec_from_file_location(f"logisim_cpu_lab_{name}", path)
    assert spec and spec.loader
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


MINIMAL_CIRC_NO_TOOLBAR = """<?xml version="1.0" encoding="UTF-8" standalone="no"?>
<project source="2.7.1" version="1.0">
  <lib desc="#Wiring" name="0"/>
  <lib desc="#Gates" name="1"/>
  <main name="七段译码器"/>
  <circuit name="七段译码器">
    <comp lib="1" loc="(200,100)" name="NOR Gate">
      <a name="inputs" val="4"/>
      <a name="size" val="50"/>
    </comp>
  </circuit>
</project>
"""


class LogisimCpuLabTest(unittest.TestCase):
    def test_skill_discovered_and_structured(self):
        names = {p.name for p in install.discover()}
        self.assertIn("logisim-cpu-lab", names)
        for rel in (
            "SKILL.md",
            "assets/default-toolbar.xml",
            "assets/lab-report-outline.md",
            "references/01-Logisim271坐标与元件规范.md",
            "references/02-踩坑清单.md",
            "references/03-高耦合设计与报告文风规范.md",
            "references/04-交付检查清单.md",
        ):
            self.assertTrue((SKILL_DIR / rel).is_file(), f"Missing {rel}")

    def test_patch_toolbar_and_audit_circ(self):
        patch_mod = _load_script("patch_toolbar")
        audit_mod = _load_script("audit_circ")
        with tempfile.TemporaryDirectory() as tmp:
            circ = Path(tmp) / "sample.circ"
            circ.write_text(MINIMAL_CIRC_NO_TOOLBAR, encoding="utf-8")

            # Missing toolbar should be flagged as error before patching
            errs, _ = audit_mod.audit_file(circ)
            self.assertEqual(errs, 1)

            # Patching adds 9-item toolbar & 3-item mappings and is idempotent
            self.assertTrue(patch_mod.patch_file(circ))
            self.assertFalse(patch_mod.patch_file(circ))

            errs_after, warns_after = audit_mod.audit_file(circ)
            self.assertEqual(errs_after, 0)
            self.assertEqual(warns_after, 0)

    def test_audit_detects_tree_tunnel(self):
        audit_mod = _load_script("audit_circ")
        patch_mod = _load_script("patch_toolbar")
        bad_circ = MINIMAL_CIRC_NO_TOOLBAR.replace(
            "</circuit>",
            '    <comp lib="0" loc="(120,100)" name="Tunnel"><a name="label" val="z_a_L0_0"/></comp>\n  </circuit>',
        )
        with tempfile.TemporaryDirectory() as tmp:
            circ = Path(tmp) / "tree.circ"
            circ.write_text(bad_circ, encoding="utf-8")
            patch_mod.patch_file(circ)
            errs, _ = audit_mod.audit_file(circ)
            self.assertEqual(errs, 1)

    def test_audit_detects_hidden_subcircuit_clock(self):
        audit_mod = _load_script("audit_circ")
        patch_mod = _load_script("patch_toolbar")
        hidden_clk_circ = """<?xml version="1.0" encoding="UTF-8" standalone="no"?>
<project source="2.7.1" version="1.0">
  <lib desc="#Wiring" name="0"/>
  <main name="Top"/>
  <circuit name="Reg">
    <comp lib="0" loc="(100,100)" name="Clock"><a name="label" val="CLK"/></comp>
  </circuit>
  <circuit name="Top">
    <comp loc="(200,100)" name="Reg"/>
  </circuit>
</project>
"""
        with tempfile.TemporaryDirectory() as tmp:
            circ = Path(tmp) / "hidden_clk.circ"
            circ.write_text(hidden_clk_circ, encoding="utf-8")
            patch_mod.patch_file(circ)
            errs, _ = audit_mod.audit_file(circ)
            self.assertEqual(errs, 1)
