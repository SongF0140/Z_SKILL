import runpy
import unittest
from pathlib import Path
from xml.etree import ElementTree

DRAW = runpy.run_path(str(Path(__file__).resolve().parents[1] / "applications/cad/cad-sketch/scripts/plate.py"))["draw"]


class PlateTest(unittest.TestCase):
    def test_resize(self):
        for width in (80, 100):
            root = ElementTree.fromstring(DRAW(width, 40, 12, 8))
            holes = root.findall(".//{*}circle")
            self.assertEqual([float(h.attrib["cx"]) for h in holes], [12, width - 12])
            self.assertEqual(root.attrib["width"], f"{width}mm")

    def test_invalid(self):
        for width in (32, -2, float("nan")):
            with self.assertRaises(ValueError):
                DRAW(width, 40, 12, 8)
