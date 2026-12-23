#
# Copyright 2026 Specfuse contributors
# Licensed under the Apache License, Version 2.0. See LICENSE.
#
"""Trust only on the exact tree, a live environment and a pass (FEAT-LOOP-2026-0261/T02)."""

from __future__ import annotations

import os
import subprocess
import tempfile
import unittest
from pathlib import Path
from types import SimpleNamespace
from unittest import mock

from specfuse.loop import judge
from tests._loop_loader import load_loop

import tests.test_judge_close_path as cp  # noqa: E402

loop = load_loop()


class DecideTest(unittest.TestCase):
    def test_table(self):
        cases = [
            (("macos_local", None, "K", "K"), (False, "no_oracle_run")),
            ((None, True, "K", "K"), (False, "no_oracle_env")),
            (("", True, "K", "K"), (False, "no_oracle_env")),
            (("github_actions_ci", True, "K", "K"), (False, "env_reachable")),
            (("macos_local", False, "K", "K"), (False, "oracle_failed")),
            (("linux_docker", True, "K", "J"), (False, "tree_changed")),
            (("macos_local", True, "K", "K"), (True, None)),
            (("linux_docker", True, "K", "K"), (True, None)),
        ]
        for args, want in cases:
            with self.subTest(args=args):
                self.assertEqual(want, judge.decide_driver_oracle(*args))

    def test_first_failing_wins(self):
        self.assertEqual((False, "no_oracle_env"),
                         judge.decide_driver_oracle(None, False, "K", "J"))
        self.assertEqual((False, "env_reachable"),
                         judge.decide_driver_oracle("github_actions_ci", False, "K", "J"))
        self.assertEqual((False, "oracle_failed"),
                         judge.decide_driver_oracle("macos_local", False, "K", "J"))


class TreeKeyTest(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        env = {**os.environ, "GIT_AUTHOR_NAME": "t", "GIT_AUTHOR_EMAIL": "t@example.com",
               "GIT_COMMITTER_NAME": "t", "GIT_COMMITTER_EMAIL": "t@example.com"}
        self._git = lambda *a: subprocess.run(
            ["git", *a], cwd=self.root, env=env, check=True, capture_output=True)
        self._git("init", "-q")
        (self.root / "a.py").write_text("x = 1\n")
        (self.root / ".specfuse").mkdir()
        (self.root / ".specfuse" / "n.md").write_text("one\n")
        self._git("add", "-A")
        self._git("-c", "commit.gpgsign=false", "commit", "-q", "-m", "init")
        old = os.getcwd()
        os.chdir(self.root)
        self.addCleanup(os.chdir, old)

    def test_stable_without_change(self):
        self.assertEqual(loop._working_tree_key(), loop._working_tree_key())
        self.assertIsNotNone(loop._working_tree_key())

    def test_tracked_edit_changes_key(self):
        before = loop._working_tree_key()
        (self.root / "a.py").write_text("x = 22222\n")
        self.assertNotEqual(before, loop._working_tree_key())

    def test_specfuse_edit_keeps_key(self):
        before = loop._working_tree_key()
        (self.root / ".specfuse" / "n.md").write_text("two\n")
        self.assertEqual(before, loop._working_tree_key())

    def test_writes_no_stash_ref(self):
        (self.root / "a.py").write_text("x = 3\n")
        loop._working_tree_key()
        out = subprocess.run(["git", "stash", "list"], cwd=self.root,
                             capture_output=True, text=True, check=False).stdout
        self.assertEqual("", out)


def _close(oracle_env, run_ok=True, run_key="K", judge_key="K", verdict="met"):
    tmp = tempfile.TemporaryDirectory()
    fd = Path(tmp.name)
    (fd / "PLAN.md").write_text("---\nfeature_id: FEAT-2026-9999\n---\n")
    env_line = f"oracle_env: {oracle_env}\n" if oracle_env else ""
    (fd / "GATE-01.md").write_text(f"---\n{env_line}feature_oracle: bash o.sh\n---\n")
    wu_file = fd / "WU-90-close.md"
    wu_file.write_text(f"---\nid: X/G1-CLOSE\nverdict: {verdict}\n---\n")
    gates = []
    if run_ok is not None:
        gates = [{"name": "feature_oracle", "ok": run_ok, "command": "bash o.sh",
                  "exit_code": 0 if run_ok else 1, "tree_key": run_key}]
    wu = SimpleNamespace(file=wu_file, wu_id="X/G1-CLOSE", verdict=verdict,
                         last_gate_results=gates)
    return tmp, fd, wu, judge_key


def _dispatch(oracle_env, answer="met", **kw):
    tmp, fd, wu, judge_key = _close(oracle_env, **kw)
    seen = []

    def runner(prompt, timeout=None):
        seen.append(prompt)
        return f"```result\nverdict: {answer}\n```", {}

    with tmp, mock.patch.object(loop, "_working_tree_key", return_value=judge_key), \
            mock.patch.object(loop, "resolve_gate_start_sha", return_value=("abc", "gate")), \
            mock.patch.object(loop, "capture_gate_diff", return_value="d"):
        payload = loop.judge_close(wu, fd, fd, runner=runner)
    return seen, payload, fd


UNTRUSTED = {
    "no_oracle_run": dict(oracle_env="macos_local", run_ok=None),
    "no_oracle_env": dict(oracle_env=None),
    "env_reachable": dict(oracle_env="github_actions_ci"),
    "oracle_failed": dict(oracle_env="macos_local", run_ok=False),
    "tree_changed": dict(oracle_env="macos_local", judge_key="J"),
}


class PromptUnchangedWhenUntrustedTest(unittest.TestCase):
    def test_no_record_section(self):
        baseline = judge.render_judge_prompt(judge.build_judge_bundle(
            Path(tempfile.mkdtemp()), 1, diff_text="d"))
        for reason, kw in UNTRUSTED.items():
            with self.subTest(reason=reason):
                seen, _, _ = _dispatch(**kw)
                self.assertEqual(1, len(seen))
                self.assertNotIn("settled_by_driver_record", seen[0])
                self.assertNotIn("The driver's own feature_oracle run", seen[0])
                # Same text as a bundle with no record, for this feature dir.
                self.assertNotIn("take that run as the evidence", seen[0])
        self.assertNotIn("settled_by_driver_record", baseline)

    def test_trusted_has_record(self):
        seen, _, _ = _dispatch("macos_local")
        self.assertIn("The driver's own feature_oracle run", seen[0])

    def test_untrusted_reason_values(self):
        for reason, kw in UNTRUSTED.items():
            with self.subTest(reason=reason):
                tmp, fd, wu, jk = _close(**kw)
                with tmp, mock.patch.object(loop, "_working_tree_key", return_value=jk):
                    rec, why = loop._driver_oracle_record(wu, fd / "GATE-01.md")
                self.assertIsNone(rec)
                self.assertEqual(reason, why)


class LoweringTest(cp.JudgeClosePathCase):
    def _lower(self, feature_id, trusted):
        with cp.integration_workspace() as root:
            os.chdir(root)
            fdir = self._write_feature(root, feature_id, close_verdict="met")
            if trusted:
                gate = fdir / "GATE-01.md"
                gate.write_text(gate.read_text().replace(
                    "status: open\n", "status: open\noracle_env: macos_local\n"
                    "feature_oracle: bash o.sh\n", 1))
                subprocess.run(["git", "-C", str(root), "commit", "-qam", "oracle_env"],
                               check=True)
            self._install_stubs(
                fdir, "met",
                self._recording_runner(cp._judge_output("not_met", findings=1)))

            def verify(wu, feature_dir, cfg=None):
                if trusted:
                    wu.last_gate_results = [{
                        "name": "feature_oracle", "ok": True, "command": "bash o.sh",
                        "exit_code": 0, "tree_key": "K"}]
                return True, "(stub pass)"

            self._patch("verify", verify)
            self._patch("_working_tree_key", lambda: "K")
            self._run()
            wu_fm = cp._read_frontmatter(fdir / "WU-close.md")
            return wu_fm.get("verdict"), list(self.judge_prompts)

    def test_not_met_lowers_with_record(self):
        verdict, prompts = self._lower("FEAT-2026-9811", True)
        self.assertEqual("not_met", verdict)
        self.assertIn("settled_by_driver_record:", prompts[0])

    def test_not_met_lowers_without_record(self):
        verdict, prompts = self._lower("FEAT-2026-9812", False)
        self.assertEqual("not_met", verdict)
        self.assertNotIn("settled_by_driver_record:", prompts[0])


class VerdictUnchangedTest(unittest.TestCase):
    def test_met_agrees_with_and_without_record(self):
        for env in ("macos_local", None):
            with self.subTest(env=env):
                _, payload, _ = _dispatch(env, answer="met")
                self.assertIsNotNone(payload)
                self.assertEqual("met", payload["judge_verdict"])
                self.assertFalse(payload["lowered"])
                self.assertEqual("met", payload["verdict"])

    def test_parse_settled_line(self):
        r = judge.parse_judge_result(
            "```result\nverdict: met\nsettled_by_driver_record: T01#1, T02#3\n```")
        self.assertEqual(["T01#1", "T02#3"], r.settled_by_driver_record)
        self.assertEqual("met", r.verdict)

    def test_parse_without_line_unchanged(self):
        text = "```result\nverdict: not_met\n\n### T01#1\nbroken\n```"
        r = judge.parse_judge_result(text)
        self.assertEqual([], r.settled_by_driver_record)
        self.assertEqual("not_met", r.verdict)
        self.assertEqual(["T01#1"], [f.criterion for f in r.findings])

    def test_parse_empty_line(self):
        r = judge.parse_judge_result("```result\nverdict: met\nsettled_by_driver_record:\n```")
        self.assertEqual([], r.settled_by_driver_record)


if __name__ == "__main__":  # pragma: no cover
    unittest.main()
