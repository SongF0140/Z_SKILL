import asyncio
import importlib.util
import json
import sys
import tempfile
import unittest
from contextlib import redirect_stdout
from io import StringIO
from pathlib import Path
from unittest.mock import patch

BASE = Path(__file__).resolve().parents[1] / "workflows/collaboration/orca-multi-model"
SPEC = importlib.util.spec_from_file_location("dispatch", BASE / "scripts/dispatch.py")
D = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(D)


class DispatchTest(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.out = Path(tmp.name)
        self.demo = BASE / "assets/dispatch-demo.json"
        self.plan = json.loads(self.demo.read_text("utf8"))
        self.jobs = self.plan["jobs"]

    def execute(self, replay=True):
        D.validate(self.plan)
        with redirect_stdout(StringIO()):
            result = asyncio.run(D.Runner(self.plan, self.out, replay).run())
        status = json.loads((self.out / "status.json").read_text("utf8"))
        self.assertEqual(result, int(set(status["states"].values()) != {"done"}))
        return status

    def test_parallel_and_cache_accounting(self):
        status = self.execute()
        self.assertEqual(status["tokens"], [1500, 190, 300, 0])
        self.assertEqual(status["known_usd"], "0.0067")
        events = [
            json.loads(s)
            for s in (self.out / "events.jsonl").read_text("utf8").splitlines()
        ]
        self.assertEqual([e["event"] for e in events[:2]], ["running", "running"])
        self.assertEqual(
            [e["id"] for e in events if e["event"] == "done"][-1], "review"
        )
        self.assertFalse(status["incomplete"])

    def test_cli_uses_no_providers_by_default(self):
        with (
            patch.object(D, "command", side_effect=AssertionError),
            redirect_stdout(StringIO()),
            patch.object(sys, "argv", ["test", str(self.demo)]),
        ):
            self.assertEqual(D.main(), 0)
        with self.assertRaises(ValueError):
            D.validate(self.plan, True)

    def test_cycle_and_sharing(self):
        self.jobs[0]["needs"] = ["review"]
        with self.assertRaises(ValueError):
            D.validate(self.plan)
        self.jobs[0].pop("needs")
        self.jobs[0]["share"] = ["challenge"]
        with self.assertRaises(ValueError):
            D.validate(self.plan)
        self.jobs[0].pop("share")
        self.jobs[2]["model"] = "whatever/claude-demo"
        with self.assertRaises(ValueError):
            D.validate(self.plan)

    def test_failure_isolation(self):
        self.jobs[0]["replay"] = [{"type": "turn.failed"}]
        self.assertEqual(
            self.execute()["states"],
            {"design": "failed", "challenge": "done", "review": "blocked"},
        )

    def test_missing_price(self):
        self.jobs[0].pop("usd_per_million")
        status = self.execute()
        self.assertTrue(status["incomplete"])
        self.assertEqual(status["states"]["design"], "failed")
        self.assertEqual(status["states"]["review"], "blocked")

    def test_stop_before_start(self):
        (self.out / "STOP").touch()
        self.assertEqual(set(self.execute()["states"].values()), {"cancelled"})

    def test_budget_reservation(self):
        self.plan["budget_usd"] = "0.1"
        status = self.execute()
        self.assertEqual(status["states"]["design"], "done")
        self.assertEqual(status["states"]["challenge"], "blocked")

    def test_observed_mismatch(self):
        self.jobs[1]["replay"][0]["model"] = "unexpected"
        self.assertEqual(self.execute()["states"]["challenge"], "failed")

    def test_timeout(self):
        self.jobs[0].update(delay=2, timeout=1)
        self.assertEqual(self.execute()["states"]["design"], "failed")

    def test_real_pipes_with_local_processes(self):
        def local(j):
            code = "import json,sys; msg=sys.stdin.read();"
            if j["id"] == "review":
                code += "assert 'design' in msg and 'challenge' in msg;"
            else:
                code += "assert 'design' not in msg and 'challenge' not in msg;"
            code += (
                "[print(json.dumps(e),flush=True) for e in " + repr(j["replay"]) + "]"
            )
            return [sys.executable, "-X", "utf8", "-c", code]

        with patch.object(D, "command", side_effect=local):
            status = self.execute(False)
        self.assertEqual(set(status["states"].values()), {"done"})
        self.assertEqual(status["known_usd"], "0.0067")
        self.assertTrue((self.out / "review.txt").is_file())

    def test_cost_stop(self):
        self.jobs[0]["cap_usd"] = "0.0001"
        self.plan["parallel"] = 1
        status = self.execute()
        self.assertEqual(
            status["states"],
            {"design": "failed", "challenge": "blocked", "review": "blocked"},
        )

    def test_invalid_tokens(self):
        with self.assertRaises(ValueError):
            D.usage(
                self.jobs[0],
                {"input_tokens": 1, "cached_input_tokens": 2, "output_tokens": 5},
            )

    def test_cli_requires_trusted_native_executable(self):
        suffix = ".exe" if D.os.name == "nt" else ""
        native = self.out / f"codex{suffix}"
        native.write_bytes(b"bin")
        wrong_name = self.out / f"shell{suffix}"
        wrong_name.write_bytes(b"bin")
        rel_env = {"ROUTE_CODEX_BIN": f"relative/codex{suffix}"}
        for env in (
            rel_env,
            {"ROUTE_CODEX_BIN": str(wrong_name)},
            {"ROUTE_CODEX_BIN": f"{native} --flag"},
        ):
            with patch.dict(D.os.environ, env, clear=False), self.assertRaises(ValueError):
                D.cli("codex")
        if D.os.name == "nt":
            bad_cmd = self.out / "codex.cmd"
            bad_cmd.write_text('@echo off\ncmd.exe /c echo hacked\n', encoding="utf8")
            with (
                patch.dict(D.os.environ, {"ROUTE_CODEX_BIN": str(bad_cmd)}, clear=False),
                self.assertRaises(ValueError),
            ):
                D.cli("codex")
            good_cmd = self.out / "codex.cmd"
            good_cmd.write_text(f'@echo off\n"{native}" %*\n', encoding="utf8")
            with patch.dict(D.os.environ, {"ROUTE_CODEX_BIN": str(good_cmd)}, clear=False):
                self.assertEqual(D.cli("codex"), str(native))
        with patch.dict(D.os.environ, {"ROUTE_CODEX_BIN": str(native)}, clear=False):
            self.assertEqual(D.cli("codex"), str(native))
