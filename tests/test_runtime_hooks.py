import importlib.util
import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

from tools import run_state

SCRIPTS = Path(__file__).resolve().parents[1] / "workflows/development/agents-md-guard/scripts"


def load_mod(name: str):
    spec = importlib.util.spec_from_file_location(name, SCRIPTS / f"{name}.py")
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


pre_tool_guard = load_mod("pre_tool_guard")
stop_require_green = load_mod("stop_require_green")


class RuntimeHooksTest(unittest.TestCase):
    def make_repo(self) -> Path:
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        repo = Path(tmp.name)
        subprocess.run(["git", "init", "-q"], cwd=repo, check=True)
        subprocess.run(["git", "config", "user.email", "t@example.com"], cwd=repo, check=True)
        subprocess.run(["git", "config", "user.name", "t"], cwd=repo, check=True)
        (repo / "tests").mkdir()
        (repo / "tests/test_old.py").write_text("assert True\n", encoding="utf-8")
        subprocess.run(["git", "add", "."], cwd=repo, stderr=subprocess.DEVNULL, check=True)
        subprocess.run(["git", "commit", "-qm", "init"], cwd=repo, check=True)
        return repo

    def test_pre_tool_guard_blocks_risky_actions_and_allows_safe_ones(self):
        repo = self.make_repo()
        self.assertIsNotNone(pre_tool_guard.check_event({"tool_name": "Bash", "tool_input": {"command": "git push --force origin feat"}}, repo))
        self.assertIsNotNone(pre_tool_guard.check_event({"tool_name": "Bash", "tool_input": {"command": "git push origin master"}}, repo))
        self.assertIsNotNone(pre_tool_guard.check_event({"tool_name": "Bash", "tool_input": {"command": "git commit --no-verify -m x"}}, repo))
        self.assertIsNone(pre_tool_guard.check_event({"tool_name": "Bash", "tool_input": {"command": "git status"}}, repo))

        self.assertIsNotNone(pre_tool_guard.check_event({"tool_name": "Edit", "tool_input": {"file_path": ".githooks/pre-commit"}}, repo))
        self.assertIsNotNone(pre_tool_guard.check_event({"tool_name": "Edit", "tool_input": {"file_path": "tests/test_old.py"}}, repo))
        self.assertIsNone(
            pre_tool_guard.check_event(
                {"tool_name": "Edit", "tool_input": {"file_path": "tests/test_old.py"}},
                repo,
                allow_existing_test_edit=True,
            )
        )
        self.assertIsNone(pre_tool_guard.check_event({"tool_name": "Write", "tool_input": {"file_path": "tests/test_new.py"}}, repo))

    def test_stop_require_green_handles_loop_guard_and_caps_output(self):
        code, msg = stop_require_green.run_stop_check({"stop_hook_active": True}, [sys.executable, "-c", "import sys; sys.exit(1)"])
        self.assertEqual((code, msg), (0, ""))

        code, msg = stop_require_green.run_stop_check({}, [sys.executable, "-c", "print('ok')"])
        self.assertEqual((code, msg), (0, ""))

        spam = "import sys; print('\\n'.join(f'FAIL line {i}' for i in range(40))); sys.exit(1)"
        code, msg = stop_require_green.run_stop_check({}, [sys.executable, "-c", spam])
        self.assertEqual(code, 2)
        self.assertLessEqual(len(msg.splitlines()), stop_require_green.MAX_ERROR_LINES + 1)
        self.assertIn("FAIL line 0", msg)


class RunStateTest(unittest.TestCase):
    def test_state_rejected_traces_and_honest_exits(self):
        with tempfile.TemporaryDirectory() as tmp:
            st_path = Path(tmp) / "state.json"
            log_path = Path(tmp) / "traces.jsonl"
            run_state.init_state(st_path, "fix bug", max_rounds=5)
            run_state.append_unique(st_path, "rejected", "patch global config")
            run_state.append_unique(st_path, "rejected", "patch global config")
            self.assertEqual(run_state.load_state(st_path)["rejected"], ["patch global config"])

            run_state.append_trace(log_path, step="verify", passed=False, failures=4, summary="4 failing")
            entries = [json.loads(ln) for ln in log_path.read_text(encoding="utf-8").splitlines()]
            self.assertEqual(len(entries), 1)
            self.assertEqual(entries[0]["failures"], 4)

        self.assertEqual(run_state.exit_status([12, 7, 4]), "CONTINUE")
        self.assertEqual(run_state.exit_status([12, 7, 4, 4, 4]), "STALL")
        self.assertEqual(run_state.exit_status([9, 8, 7, 6, 5], max_rounds=5), "BUDGET")
        self.assertEqual(run_state.exit_status([4, 0]), "SUCCESS")


if __name__ == "__main__":
    unittest.main()
