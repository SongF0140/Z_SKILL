import re
import runpy
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

SKILL = Path(__file__).resolve().parents[1] / "domains/embedded-hardware/embedded-dev"
SCRIPT = SKILL / "scripts/lookup.py"
INDEX = runpy.run_path(str(SCRIPT))
RTU = runpy.run_path(str(SKILL / "scripts/rtu.py"))


class RtuTests(unittest.TestCase):
    request = "01 03 00 00 00 01 84 0A"
    reply = "01 03 02 00 2A 39 9B"

    def test_known_crc_and_big_endian_registers(self):
        self.assertEqual(RTU["crc16"](b"123456789"), 0x4B37)
        check = RTU["inspect"]
        self.assertEqual(check(self.request, self.reply), (0, "站号 1，起始偏移 0，原始值 [42]"))
        self.assertEqual(check("010300000002C40B", "010304002A0000DBFB")[1],
                         "站号 1，起始偏移 0，原始值 [42, 0]")
        self.assertEqual(check(self.request, "018302C0F1"), (1, "站号 1，异常码 02"))

    def test_rejects_bad_or_mismatched_frames(self):
        for reply, reason in [
            ("01 03 02 00 2B 39 9B", "CRC"),
            ("020302002A7D9B", "站号"),
            ("010402002A38EF", "功能码"),
            ("010304002AD99A", "字节数"),
            ("010304002A0000DBFB", "字节数"),
            ("01", "长度"),
            ("0X", "十六进制"),
        ]:
            with self.subTest(reply=reply), self.assertRaisesRegex(ValueError, reason):
                RTU["inspect"](self.request, reply)
        for request in ("01030000000045CA", "01030000007EC5EA", "0103FFFF0002C42F"):
            with self.subTest(request=request), self.assertRaisesRegex(ValueError, "越界"):
                RTU["inspect"](request, self.reply)

    def test_documented_command_and_exit_codes(self):
        guide = (SKILL / "references/serial-can.md").read_text(encoding="utf-8")
        self.assertIn(f'scripts/rtu.py "{self.request}" "{self.reply}"', guide)
        for response, status in ((self.reply, 0), ("018302C0F1", 1), ("010302002B399B", 2)):
            result = subprocess.run([sys.executable, "-X", "utf8", "scripts/rtu.py", self.request, response],
                                    cwd=SKILL, capture_output=True, encoding="utf-8", check=False)
            self.assertEqual(result.returncode, status)
            self.assertEqual("原始值" in result.stdout, status == 0)


class EmbeddedTests(unittest.TestCase):
    def test_cc3200_experiment_index_and_evidence_gaps(self):
        guide = (SKILL / "references/cc3200.md").read_text(encoding="utf-8")
        rows = re.findall(r"^\| (\d+\.\d+) \| ([^|\n]+) \| ([^|\n]+) \|$", guide, re.MULTILINE)
        expected = [f"1.{n}" for n in range(1, 12)] + [f"2.{n}" for n in range(1, 9)]
        self.assertEqual([number for number, _, _ in rows], expected)
        plans = {number: name for number, name, evidence in rows if evidence.startswith("仅方案")}
        self.assertEqual(plans, {"2.3": "EasyLink 配网", "2.6": "MQTT", "2.8": "串口与 Wi-Fi 透传"})

    def test_references_resolve_from_installed_skill(self):
        pending = [SKILL / "SKILL.md"]
        seen = set()
        while pending:
            source = pending.pop()
            if source in seen:
                continue
            seen.add(source)
            for link in re.findall(r"\]\(([^)]+)\)", source.read_text(encoding="utf-8")):
                if link.startswith("https://"):
                    continue
                target = (source.parent / link.split("#")[0]).resolve()
                self.assertTrue(target.is_relative_to(SKILL.resolve()) and target.is_file(), link)
                if target.suffix == ".md":
                    pending.append(target)
        self.assertEqual(seen - {SKILL / "SKILL.md"}, set((SKILL / "references").glob("*.md")))

    def test_modbus_replay_examples(self):
        guide = (SKILL / "references/transport.md").read_text(encoding="utf-8")
        normal, error = (bytes.fromhex(text) for text in re.findall(r"`(00 01 [0-9A-F ]+)`", guide))
        for data in (normal, error):
            self.assertEqual(int.from_bytes(data[4:6], "big"), len(data) - 6)
            self.assertEqual(data[:4], bytes.fromhex("00 01 00 00"))
        self.assertEqual(normal[6:9], bytes([1, 3, 2]))
        self.assertEqual(int.from_bytes(normal[9:], "big"), 42)
        self.assertEqual(error[6:], bytes([1, 0x83, 2]))

    def test_routes_match_index_and_references(self):
        entry = (SKILL / "SKILL.md").read_text(encoding="utf-8")
        routes = re.findall(r"\((references/[^)]+)\) · `([\w-]+)`", entry)
        self.assertEqual(set(INDEX["TOPICS"]), {k for _, k in routes})
        for filename, key in routes:
            self.assertIn("## " + key + " ·", (SKILL / filename).read_text(encoding="utf-8"))
        names = [s for group in INDEX["TOPICS"].values() for s in group.split()]
        self.assertEqual(len(names), len(set(names)))
        self.assertTrue({"02-adc-continuous", "04-Modbus-RTU", "19-thread-movetothread"} <= set(names))

    def test_notes_exact_matches_and_missing(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            notes = root / "blog_knowledge/嵌入式笔记"
            notes.mkdir(parents=True)
            adc = notes / "02-adc-continuous.md"
            adc.write_bytes(b"\xff")
            (notes / "05-camera-old.md").touch()
            for folder in (root, notes.parent):
                hits = dict(INDEX["lookup"]("capture", folder))
                self.assertEqual(hits["02-adc-continuous"], adc.resolve())
                self.assertIsNone(hits["05-camera"])
            (root / "outside.md").touch()
            self.assertIsNone(INDEX["locate"](notes.parent, ["../outside.md"]))
            self.assertEqual(adc.read_bytes(), b"\xff")

    def test_qt_offline_cli(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            for page in INDEX["PAGES"]["qt-io"].split():
                file = root / (page + ".html")
                file.parent.mkdir(parents=True, exist_ok=True)
                file.touch()
            command = [sys.executable, "-X", "utf8", str(SCRIPT)]
            for topic, code in (("qt-io", 0), ("qt-ui", 1), ("wire", 2)):
                result = subprocess.run([*command, topic, "--qt-docs", tmp], capture_output=True,
                                        encoding="utf-8", check=False)
                self.assertEqual(result.returncode, code, result.stderr)
                if code == 0:
                    self.assertIn("qserialport.html", result.stdout)
                elif code == 1:
                    self.assertIn("未找到", result.stdout)
