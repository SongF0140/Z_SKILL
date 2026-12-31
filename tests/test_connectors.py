import json
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from tools.check_connectors import inventory, mcp_inventory, vault_status

ROOT = Path(__file__).resolve().parents[1]


class ConnectorsTest(unittest.TestCase):
    def test_no_executable_or_enabled_plugin(self):
        with patch("shutil.which", return_value=None):
            entries = list(inventory(ROOT))
            self.assertIn(("knowledge", "Obsidian", None), entries)
            self.assertIn(("desktop", "FreeCAD", None), entries)
            self.assertIn(("3d", "Blender", None), entries)
            self.assertIn(("3d", "Sculta", None), entries)
            self.assertIn(("embedded", "ESP-IDF", None), entries)
            self.assertIn(("embedded", "CMake", None), entries)
            self.assertIn(("embedded", "Qt 6 qmake", None), entries)
        with tempfile.TemporaryDirectory() as tmp:
            vault = Path(tmp)
            self.assertIn("未找到", vault_status(vault))
            file = vault / ".obsidian/plugins/obsidian-excalidraw-plugin/main.js"
            file.parent.mkdir(parents=True)
            file.touch()
            self.assertIn("无法读取", vault_status(vault))
            (vault / ".obsidian/community-plugins.json").write_text('["obsidian-excalidraw-plugin"]')
            self.assertIn("已登记启用", vault_status(vault))

    def test_mcp_catalog_declarative_and_no_secrets(self):
        data = json.loads((ROOT / "connectors/mcp.json").read_text(encoding="utf-8"))
        servers = data["servers"]
        for expected in ("github", "git", "filesystem", "sqlite", "playwright", "chrome-devtools", "qt-docs", "context7", "obsidian", "blender-mcp", "sculta-mcp"):
            self.assertIn(expected, servers)
        raw = (ROOT / "connectors/mcp.json").read_text(encoding="utf-8")
        for forbidden in ("ghp_", "github_pat_", "sk-", "AKIA", "Bearer "):
            self.assertNotIn(forbidden, raw)
        with patch("shutil.which", return_value=None) as which_mock:
            rows = list(mcp_inventory(ROOT))
            self.assertEqual(len(rows), len(servers))
            self.assertLess(which_mock.call_count, len(servers))
