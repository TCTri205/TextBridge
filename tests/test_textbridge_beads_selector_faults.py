import importlib.util
import json
import pathlib
import sys
import tempfile
import unittest


ROOT = pathlib.Path(__file__).resolve().parents[1]


def load_module(module_name: str, file_path: pathlib.Path):
    spec = importlib.util.spec_from_file_location(module_name, file_path)
    if spec is None or spec.loader is None:
        raise RuntimeError(f"Unable to load module from {file_path}")
    module = importlib.util.module_from_spec(spec)
    sys.modules[module_name] = module
    spec.loader.exec_module(module)
    return module


class TextBridgeSelectorFaultTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.module = load_module(
            "textbridge_select_leaf_task",
            ROOT / ".opencode" / "skill" / "textbridge-beads-executor" / "scripts" / "select_leaf_task.py",
        )

    def _minimal_issue(self, issue_id: str = "TextBridge-test.1.1.1") -> dict:
        return {
            "id": issue_id,
            "title": "Fault Injection Task",
            "owned_paths": [],
            "shared_paths": [],
            "no_touch_paths": [],
        }

    def _checked_in_roster(self, path: pathlib.Path, agent_uid: str = "agent-x") -> None:
        payload = {
            "version": "1",
            "agents": [
                {
                    "agent_uid": agent_uid,
                    "agent_slot": 1,
                    "state": "checked_in",
                    "last_heartbeat_at": 999_999,
                    "lease_expires_at": 9_999_999_999,
                    "claimed_tasks": [],
                }
            ],
            "assignments": [],
        }
        path.write_text(json.dumps(payload, ensure_ascii=True, indent=2) + "\n", encoding="utf-8")

    def test_pending_reservation_release_failure_sets_terminal_state(self):
        with tempfile.TemporaryDirectory() as tmp:
            roster_file = pathlib.Path(tmp) / "AGENT_ROSTER.json"
            self._checked_in_roster(roster_file)
            issue = self._minimal_issue()

            calls = []

            def fake_reserve(**kwargs):
                calls.append("reserve")
                return True, "pending_reserved", 1

            def fake_claim(issue_id):
                calls.append("claim")
                return False, "claim_failed"

            def fake_finalize(**kwargs):
                calls.append("finalize")
                self.assertFalse(kwargs["claim_ok"])
                return False, "pending_release_io_error", 1

            orig_reserve = getattr(self.module, "_reserve_pending_assignment")
            orig_claim = getattr(self.module, "_claim_issue")
            orig_finalize = getattr(self.module, "_finalize_or_release_pending_assignment")
            try:
                setattr(self.module, "_reserve_pending_assignment", fake_reserve)
                setattr(self.module, "_claim_issue", fake_claim)
                setattr(self.module, "_finalize_or_release_pending_assignment", fake_finalize)

                selected, attempts = self.module._dispatch_single_from_leaves(
                    [issue],
                    enable_claim=True,
                    roster_file=roster_file,
                    agent_uid="agent-x",
                    lease_ttl_sec=900,
                    grace_sec=120,
                )
            finally:
                setattr(self.module, "_reserve_pending_assignment", orig_reserve)
                setattr(self.module, "_claim_issue", orig_claim)
                setattr(self.module, "_finalize_or_release_pending_assignment", orig_finalize)

            self.assertIsNone(selected)
            self.assertEqual(calls, ["reserve", "claim", "finalize"])
            self.assertEqual(len(attempts), 1)
            self.assertEqual(attempts[0]["terminal_failure"], "pending_release_failed")
            self.assertFalse(attempts[0]["ok"])


if __name__ == "__main__":
    unittest.main()
