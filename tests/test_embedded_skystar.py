import json
import runpy
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

SKILL = Path(__file__).resolve().parents[1] / "domains/embedded-hardware/embedded-dev"
SCRIPT = SKILL / "scripts/skystar.py"
INDEX = runpy.run_path(str(SCRIPT))


class SkyStarTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        self.catalog = self.root / INDEX["CATALOG"]
        self.catalog.parent.mkdir(parents=True)
        self.data = {"board": "STM32F407VET6", "device": "STM32F407VETx", "entries": []}
        for kind, tag, pin in [("代码例程", "012", "PB6"), ("传感器类", "SHT20", "PA1")]:
            row = {
                "group": kind, "title": "SHT20", "id": tag, "folder": tag,
                "project": "Project.uvprojx", "local": "Local_AC5.uvprojx",
                "drivers": ["bsp/sht20.c"], "focus": "bsp/sht20.h",
                "note": f"软件I2C SCL {pin}", "build": {"errors": 0, "warnings": 1, "log": "test.txt"},
            }
            self.data["entries"].append(row)
            for name in [row["project"], row["local"], *row["drivers"], row["focus"], "app/main.c"]:
                path = self.root / tag / name
                path.parent.mkdir(exist_ok=True, parents=True)
                path.touch()
        (self.root / "test.txt").touch()
        self.data["entries"].append({
            "group": "手册", "title": "参考手册", "id": "RM0090",
            "folder": "docs", "focus": "reference.pdf",
        })
        (self.root / "docs").mkdir()
        (self.root / "docs/reference.pdf").touch()
        self.save()

    def save(self):
        self.catalog.write_text(json.dumps(self.data), encoding="utf-8")

    def search(self, query):
        return list(INDEX["lookup"](self.root, query))

    def test_both_variants_and_document(self):
        matches = self.search("sht20 软件IIC")
        self.assertEqual(len(matches), 2)
        self.assertIn("PB6", matches[0])
        self.assertIn("PA1", matches[1])
        self.assertEqual(self.search("012 SHT20"), matches[:1])
        self.assertIn("sht20.h", matches[0])
        self.assertIn("1 警告", matches[1])
        self.assertIn("reference.pdf", self.search("RM0090")[0])

    def test_no_escaping_paths_or_other_device(self):
        row = self.data["entries"][0]
        for path in ("../test.txt", str(self.root / "test.txt")):
            row["focus"] = path
            self.save()
            with self.assertRaises(ValueError):
                self.search("012")
        self.data["device"] = "STM32F407VGTx"
        self.save()
        with self.assertRaises(ValueError):
            self.search("RM0090")

    def test_number_and_pin_are_distinct_from_longer_codes(self):
        self.data["entries"][1]["note"] = "PA10 GP2Y1014AU"
        self.save()
        self.assertEqual(self.search("014"), [])
        self.assertEqual(self.search("PA1"), [])
        self.assertEqual(len(self.search("PA10")), 1)
        self.assertEqual(len(self.search("GP2Y1014AU")), 1)
        self.assertEqual(len(self.search("012 软件I²C")), 1)

    def test_cli_no_match_missing_and_success(self):
        command = [sys.executable, "-B", "-X", "utf8", str(SCRIPT), "--workspace", str(self.root)]
        (self.root / "012/Local_AC5.uvprojx").unlink()
        for term, status in (("参考手册", 0), ("F103C8", 1), ("012", 2)):
            result = subprocess.run([*command, term], capture_output=True, check=False)
            self.assertEqual(result.returncode, status, result.stderr)
        self.catalog.unlink()
        with self.assertRaises(FileNotFoundError):
            self.search("RM0090")
