import json
import runpy
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

SKILL = Path(__file__).resolve().parents[1] / "domains/embedded-hardware/embedded-dev"
DECODE = runpy.run_path(str(SKILL / "scripts/fault.py"))["decode"]


class FirmwareLab(unittest.TestCase):
    def cmd(self, *args, success=True):
        result = subprocess.run(
            [sys.executable, "-X", "utf8", *args],
            capture_output=True,
            timeout=80,
            check=False,
        )
        self.assertEqual(
            result.returncode == 0, success, (result.stdout, result.stderr)
        )
        return result

    def test_trace(self):
        lab = SKILL / "assets/vision-link"
        check = runpy.run_path(str(lab / "check_trace.py"))["inspect_trace"]
        records = list(
            map(
                json.loads,
                (lab / "test/simulated.jsonl").read_text("utf8").splitlines(),
            )
        )
        self.assertEqual(check(records)["replies"], 2)
        for bad in [
            records[:-1],
            records[:4] + [{"dir": "rx", "ms": 150, "hex": "0a"}] + records[4:],
            records[:-1] + [{"ms": 228, "dir": "end"}],
        ]:
            with self.assertRaises(ValueError):
                check(bad)

    def test_frame(self):
        x = {
            "core": "cortex-m3",
            "exc_return": "0xfffffffd",
            "cfsr": 0x8200,
            "hfsr": 1 << 30,
            "bfar": 44,
            "mmfar": 99,
            "frame": [0] * 6 + [66, 1 << 24],
        }
        d = DECODE(x)
        self.assertEqual(
            (d["stack"], d["bfar"], d["flags"]),
            ("PSP", "0x2c", ["PRECISERR", "FORCED"]),
        )
        self.assertNotIn("mmfar", d)
        self.assertIn("warning", DECODE(dict(x, cfsr=1024)))
        for change in [
            {"core": "riscv"},
            {"exc_return": 1},
            {"frame": []},
            {"cfsr": 1 << 12},
            {"frame": [0] * 8},
        ]:
            with self.assertRaises(ValueError):
                DECODE({**x, **change})

    def test_generate_and_build(self):
        with tempfile.TemporaryDirectory() as tmp:
            dest = Path(tmp) / "vision test"
            self.cmd(SKILL / "scripts/mcu.py", "init", dest)
            self.cmd(SKILL / "scripts/mcu.py", "init", dest, success=False)
            self.assertTrue((dest / ".github/workflows/firmware.yml").is_file())
            gate = dest / "gate.py"
            if shutil.which("gcc") or shutil.which("clang"):
                self.assertIn(b"ACK 43 0", self.cmd(gate, "host").stdout)
            if all(
                shutil.which(n)
                for n in ("clang", "ld.lld", "llvm-nm", "llvm-size", "llvm-addr2line")
            ):
                self.cmd(gate, "arm", "--flash", "1", success=False)
                self.cmd(gate, "arm")
                build = dest / "build"
                snap = build / "synthetic.json"
                args = [dest / "tools/fault.py", snap, "--elf", build / "vision.elf"]
                self.assertIn("vision.c", json.loads(self.cmd(*args).stdout)["trace"])
                data = json.loads(snap.read_text("utf8"))
                data["elf_sha256"] = "0" * 64
                snap.write_text(json.dumps(data), "utf8")
                self.cmd(*args, success=False)
            (dest / "service/invalid.c").write_text(
                "void bad(void) { HAL_Init(); }", "utf8"
            )
            self.cmd(dest / "tools/layers.py", dest, success=False)
