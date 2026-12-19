import runpy
import tempfile
import unittest
from pathlib import Path

CHECK = runpy.run_path(str(Path(__file__).resolve().parents[1] /
                           "domains/embedded-hardware/embedded-dev/scripts/layers.py"))


class LayerTest(unittest.TestCase):
    def test_boundaries(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            with self.assertRaises(ValueError):
                CHECK["audit"](root)
            for layer in CHECK["ALLOWED"]:
                (root / layer).mkdir()
            with self.assertRaises(ValueError):
                CHECK["audit"](root)
            (root / "bsp/io.h").touch()
            (root / "mcu/io.c").write_text('#include "bsp/io.h"\nHAL_Init();')
            (root / "mcu/port.h").touch()
            (root / "app/main.c").write_text('#include "mcu/port.h"')
            src = root / "service/read.c"
            src.write_text('#include "io.h"\n/*HAL_Init();*/\nputs("HAL_Test()");')
            self.assertEqual(CHECK["audit"](root), (5, []))
            src.write_text('#include "../mcu/port.h"\n#include <stm32f1xx.h>\nHAL_Init();')
            (root / "bsp/bad.c").touch()
            _, issues = CHECK["audit"](root)
            self.assertEqual(len(issues), 4)
            self.assertIn("service -> mcu", "\n".join(issues))
