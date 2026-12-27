import importlib.util
import io
import json
import os
import subprocess
import tempfile
import unittest
from contextlib import redirect_stderr, redirect_stdout
from pathlib import Path
from unittest.mock import patch

import install

SKILL = install.SKILL_ROOT / "workflows" / "collaboration" / "orca-multi-model"
SPEC = importlib.util.spec_from_file_location("orca_team", SKILL / "scripts" / "team.py")
team = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(team)


class HandoffTests(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name).resolve() / "示例 项目"
        self.root.mkdir()
        self.docs = self.root / "docs" / "orca"
        self.run_cli("init")

    def run_cli(self, cmd, *options, expected=0):
        out = io.StringIO()
        with redirect_stdout(out), redirect_stderr(out), patch.object(team.subprocess, "run") as proc:
            code = team.main([cmd, str(self.root), *options])
            proc.assert_not_called()
        self.assertEqual(code, expected, out.getvalue())
        return out.getvalue()

    def approve(self):
        spec = self.docs / "spec.md"
        ac = self.docs / "acceptance.md"
        spec.write_text("定稿依据：本轮确认显示空结果\n用户原始需求：显示空态\nGET /items 返回 []", encoding="utf-8")
        ac.write_text("## AC-1 空结果\n无记录时显示空态", encoding="utf-8")

    def test_installer_and_idempotent_init(self):
        self.assertIn(SKILL, install.discover())
        self.approve()
        before = {p: p.read_bytes() for p in self.docs.iterdir()}
        self.run_cli("init")
        self.assertEqual(before, {p: p.read_bytes() for p in self.docs.iterdir()})
        self.assertFalse((self.root / ".git").exists())
        (self.docs / "spec.md").unlink()
        self.run_cli("init", expected=1)
        self.assertFalse((self.docs / "spec.md").exists())

    def test_draft_and_duplicate_ac_are_blocked(self):
        self.run_cli("brief", "frontend", "--round", "1", "--scope", "full", expected=1)
        self.approve()
        with (self.docs / "acceptance.md").open("a", encoding="utf-8") as f:
            f.write("\n## AC-1 有结果\n显示列表")
        self.run_cli("brief", "frontend", "--round", "1", "--scope", "full", expected=1)
        self.assertFalse((self.docs / "briefs").exists())

    def test_three_standalone_briefs_without_execution(self):
        self.approve()
        for role in ("implementer", "frontend", "evaluator"):
            extra = ("--build", "build-17 localhost") if role == "evaluator" else ()
            cmd = self.run_cli("brief", role, "--round", "2", "--scope", "full", *extra)
            agent, model = team.ROLES[role]
            self.assertIn(f"--agent {agent} --model {model}", cmd)
            self.assertIn("--environment local --worktree current", cmd)
            path = self.docs / "briefs" / f"r2-{role}.md"
            self.assertIn(path.relative_to(self.root).as_posix(), cmd)
            body = path.read_text(encoding="utf-8")
            self.assertEqual("GET /items" in body, role != "evaluator")
            self.assertIn("用户原始需求：显示空态", body)
            self.assertIn("AC-1 空结果", body)
            if role == "evaluator":
                self.assertIn("build-17 localhost", body)
                self.assertIn("reports/orca/r2/report.md", body)
            self.run_cli("brief", role, "--round", "2", "--scope", "full", *extra, expected=1)
            self.assertEqual(body, path.read_text(encoding="utf-8"))

    def test_evaluation_requires_build_and_preserves_reports(self):
        self.approve()
        self.run_cli("brief", "evaluator", "--round", "1", expected=1)
        report = self.root / "reports" / "orca" / "r1"
        report.mkdir(parents=True)
        self.run_cli("brief", "evaluator", "--round", "1", "--build", "v2", expected=1)
        self.assertFalse((self.docs / "briefs").exists())
        self.run_cli("brief", "evaluator", "--round", "2", "--build", "v2")

    def test_changed_spec_needs_new_round(self):
        self.approve()
        self.run_cli("brief", "implementer", "--round", "1", "--scope", "full")
        with (self.docs / "spec.md").open("a", encoding="utf-8") as stream:
            stream.write("\n新增权限要求")
        self.run_cli("brief", "frontend", "--round", "1", "--scope", "full", expected=1)
        self.assertFalse((self.docs / "briefs/r1-frontend.md").exists())
        self.run_cli("brief", "frontend", "--round", "2", "--scope", "full")

    def test_empty_acceptance_item_is_not_a_case(self):
        self.approve()
        with (self.docs / "acceptance.md").open("a", encoding="utf-8") as stream:
            stream.write("\n## AC-2 未写验证方法\n")
        self.run_cli("brief", "implementer", "--round", "1", expected=1)

    def test_routing_and_approval(self):
        self.approve()
        self.assertEqual(team.routing("L0", "full"), ("coordinator",))
        self.assertEqual(team.routing("L1", "ui"), ("frontend",))
        self.assertNotIn("frontend", team.routing("L2", "core"))
        self.run_cli("brief", "frontend", "--round", "1", "--scope", "core", expected=1)
        self.run_cli("brief", "implementer", "--round", "1", "--level", "L3", expected=1)
        self.run_cli("brief", "implementer", "--round", "1", "--level", "L3", "--approval", "ADR-1", expected=1)

    def test_lean_default_and_design_isolation(self):
        output = io.StringIO()
        with redirect_stdout(output):
            self.assertEqual(team.main(["plan"]), 0)
        self.assertEqual(output.getvalue().splitlines()[0], "implementer → evaluator")
        self.assertEqual(team.routing("L1", "auto"), ("implementer",))
        flags = ("--round", "1", "--request", "学习进度恢复")
        self.assertIn("gemini-4-neon", self.run_cli("explore", "proposal", *flags))
        self.run_cli("explore", "challenge", "--round", "1", "--request", "其他", expected=1)
        self.assertIn("gpt-6.3-astra", self.run_cli("explore", "challenge", *flags))
        self.run_cli("explore", "challenge", *flags, expected=1)
        self.run_cli("brief", "implementer", "--round", "1", expected=1)
        self.approve()
        self.run_cli("brief", "implementer", "--round", "1")
        self.run_cli("brief", "frontend", "--round", "2", expected=1)
        self.run_cli("brief", "reviewer", "--round", "1", "--build", "b", expected=1)

    def test_fresh_review_on_same_build(self):
        self.approve()
        for idx, scope in enumerate(("auto", "core", "ui", "full"), 1):
            roles = team.routing("L3", scope)
            self.assertIn("reviewer", roles)
            for writer in set(roles).intersection(("frontend", "implementer")):
                self.assertNotEqual(team.assignment("reviewer", scope), team.ROLES[writer])
            flags = ("--round", str(idx), "--level", "L3", "--scope", scope, "--review", "risk-notes",
                     "--approval", "ADR-1", "--diagnosis", "private")
            self.run_cli("brief", "implementer" if scope != "ui" else "frontend", *flags)
            self.run_cli("brief", "evaluator", *flags, "--build", "b1")
            self.run_cli("brief", "reviewer", *flags, "--build", "b2", expected=1)
            self.run_cli("brief", "reviewer", *flags, "--build", "b1")
            body = (self.docs / f"briefs/r{idx}-reviewer.md").read_text("utf8")
            self.assertIn(f"review-r{idx}/report.md", body)
            for hidden in ("GET /items", "private", "ADR-1", "risk-notes"):
                self.assertNotIn(hidden, body)

    def test_requires_independent_request(self):
        self.approve()
        (self.docs / "spec.md").write_text("定稿依据：确认\n技术结论", encoding="utf-8")
        self.run_cli("brief", "evaluator", "--round", "1", "--build", "b1", expected=1)

    def test_retry_bound(self):
        self.approve()
        flags = ("brief", "implementer", "--round", "9", "--failures")
        for count in ("-1", "2", "3"):
            self.run_cli(*flags, count, expected=1)
        self.run_cli(*flags, "3", "--diagnosis", "再试", expected=1)
        self.run_cli(*flags, "2", "--diagnosis", "改用不同数据验证缓存")

    def test_isolated_workers_and_integrated_evaluation(self):
        self.approve()
        base = subprocess.check_output(["git", "-C", str(SKILL), "rev-parse", "HEAD"], text=True).strip()
        with patch.dict(os.environ, GIT_DIR=subprocess.check_output(
                ["git", "-C", str(SKILL), "rev-parse", "--absolute-git-dir"], text=True).strip()):
            for role in ("implementer", "frontend"):
                out = io.StringIO()
                with redirect_stdout(out):
                    self.assertEqual(team.main(["brief", str(self.root), role, "--round", "2", "--scope", "full", "--base", base]), 0)
                self.assertIn(f"new-child --name r2-{role}-{base[:8]} --base-branch {base}", out.getvalue())
                text = (self.docs / f"briefs/r2-{role}.md").read_text(encoding="utf-8")
                self.assertIn(f"r2_{role}_{base[:8]}", text)
        flags = ("brief", "evaluator", "--round", "2", "--scope", "full", "--build", "integrated-1 localhost")
        self.run_cli(*flags, expected=1)
        self.assertIn("--worktree current", self.run_cli(*flags, "--base", base))

    def test_no_write_through_link(self):
        self.approve()
        target = self.root.parent / "outside"
        target.mkdir()
        link = self.docs / "briefs"
        install.link_skill(target, link)
        try:
            self.run_cli("brief", "implementer", "--round", "1", expected=1)
            self.assertEqual(list(target.iterdir()), [])
        finally:
            install.remove_target(link)


class ProbeTests(unittest.TestCase):
    def test_provider_pair_and_misleading_labels(self):
        item = {"id": '["deepseek-official","deepseek-v4-flash"]'}
        self.assertEqual(team.model_id("dsh", item), "deepseek-official/deepseek-v4-flash")
        item = {"id": '["other","deepseek-v4-flash"]', "label": "deepseek-v4-flash"}
        self.assertNotEqual(team.model_id("dsh", item), team.ROLES["evaluator"][1])

    def test_respects_executable_pin_and_rejects_error_envelope(self):
        proc = subprocess.CompletedProcess([], 0, json.dumps({"ok": False, "result": {}}))
        with patch.dict(os.environ, ORCA_CLI_COMMAND="my custom orca"), patch.object(
            team.subprocess, "run", return_value=proc
        ) as run:
            with self.assertRaises(ValueError):
                team.query("status")
            self.assertEqual(run.call_args.args[0], ["my custom orca", "status", "--environment", "local", "--json"])

    def test_missing_agent_or_capability_fails(self):
        def answers():
            return [
                {"runtime": {"state": "ready", "reachable": True}},
                {"agents": [{"id": a} for a, _ in team.ROLES.values()]},
                *({"models": [{"id": m}]} for _, m in team.ROLES.values()),
                {"supports": {"windows": {"list": True}, "observation": {"screenshot": True},
                              "actions": {"click": True}}},
            ]

        for case in ("ok", "agent", "screenshot"):
            results = answers()
            if case == "agent":
                results[1]["agents"].pop()
                results.pop(-2)
            if case == "screenshot":
                results[-1]["supports"]["observation"]["screenshot"] = False
            with (
                self.subTest(case=case),
                patch.object(team, "query", side_effect=results),
                redirect_stdout(io.StringIO()),
                redirect_stderr(io.StringIO()),
            ):
                self.assertEqual(team.main(["doctor", "--scope", "full"]), 0 if case == "ok" else 1)
