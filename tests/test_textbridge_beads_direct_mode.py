import importlib.util
import pathlib
import sys
import unittest
from unittest import mock


ROOT = pathlib.Path(__file__).resolve().parents[1]

SELECTOR_MODULES = {
    "agents": ROOT / ".agents" / "skills" / "textbridge-beads-executor" / "scripts" / "select_leaf_task.py",
    "opencode": ROOT / ".opencode" / "skill" / "textbridge-beads-executor" / "scripts" / "select_leaf_task.py",
}


def load_module(module_name: str, file_path: pathlib.Path):
    spec = importlib.util.spec_from_file_location(module_name, file_path)
    if spec is None or spec.loader is None:
        raise RuntimeError(f"Unable to load module from {file_path}")
    module = importlib.util.module_from_spec(spec)
    sys.modules[module_name] = module
    spec.loader.exec_module(module)
    return module


class TextBridgeBeadsDirectModeTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.modules = {
            name: load_module(f"textbridge_select_leaf_task_{name}", path)
            for name, path in SELECTOR_MODULES.items()
        }

    def _assert_first_tokens(self, cmd, expected_tail):
        self.assertEqual(cmd[:2], ["bd", "--no-daemon"])
        self.assertEqual(cmd[2:], expected_tail)

    def test_claim_issue_uses_no_daemon_for_both_skill_copies(self):
        for name, module in self.modules.items():
            with self.subTest(skill_copy=name):
                calls = []

                def fake_run(cmd, **kwargs):
                    calls.append(cmd)
                    return mock.Mock(returncode=0, stdout="", stderr="")

                with mock.patch.object(module.subprocess, "run", side_effect=fake_run):
                    ok, reason = module._claim_issue("TextBridge-test.1.1.1")

                self.assertTrue(ok)
                self.assertEqual(reason, "claimed")
                self._assert_first_tokens(
                    calls[0],
                    ["update", "TextBridge-test.1.1.1", "--status", "in_progress"],
                )

    def test_revert_issue_uses_no_daemon_for_both_skill_copies(self):
        for name, module in self.modules.items():
            with self.subTest(skill_copy=name):
                calls = []

                def fake_run(cmd, **kwargs):
                    calls.append(cmd)
                    return mock.Mock(returncode=0, stdout="", stderr="")

                with mock.patch.object(module.subprocess, "run", side_effect=fake_run):
                    ok, reason = module._revert_issue_to_open("TextBridge-test.1.1.1")

                self.assertTrue(ok)
                self.assertEqual(reason, "reverted_to_open")
                self._assert_first_tokens(
                    calls[0],
                    ["update", "TextBridge-test.1.1.1", "--status", "open"],
                )

    def test_load_from_bd_uses_no_daemon_for_both_skill_copies(self):
        payload = '[{"id":"TextBridge-test.1.1.1","status":"open","issue_type":"task"}]'
        for name, module in self.modules.items():
            with self.subTest(skill_copy=name):
                calls = []

                def fake_run(cmd, **kwargs):
                    calls.append(cmd)
                    return mock.Mock(returncode=0, stdout=payload, stderr="")

                with mock.patch.object(module.subprocess, "run", side_effect=fake_run):
                    rows = module._load_from_bd(7)

                self.assertEqual(len(rows), 1)
                self.assertEqual(rows[0]["id"], "TextBridge-test.1.1.1")
                self._assert_first_tokens(
                    calls[0],
                    ["ready", "--type", "task", "--sort", "priority", "--limit", "7", "--json"],
                )


if __name__ == "__main__":
    unittest.main()
