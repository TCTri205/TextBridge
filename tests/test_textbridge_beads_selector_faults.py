import importlib.util
import json
import pathlib
import sys
import tempfile
import unittest
from unittest import mock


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
            "issue_type": "task",
            "status": "open",
            "external_ref": "E9-S9-T1",
            "labels": ["subtask", "story:E9-S9"],
            "priority": 2,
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

    def test_hydrate_issue_isolation_from_comment_metadata(self):
        issue = self._minimal_issue()
        issue["comments"] = [
            {
                "text": "Isolation metadata: owned_paths=scripts/a.py, tests/test_a.py; shared_paths=none; no_touch=docs/**."
            }
        ]

        with mock.patch.object(self.module, "_repo_root_from_script", return_value=ROOT):
            hydrated = self.module._hydrate_issue_isolation(issue, None, ROOT)

        self.assertEqual(hydrated["owned_paths"], ["scripts/a.py", "tests/test_a.py"])
        self.assertEqual(hydrated["shared_paths"], [])
        self.assertEqual(hydrated["no_touch_paths"], ["docs/**"])
        self.assertEqual(hydrated["isolation_metadata_source"], "comment")
        self.assertEqual(hydrated["isolation_metadata_status"], "ready")

    def test_hydrate_issue_isolation_from_scope_note(self):
        issue = self._minimal_issue()
        issue["external_ref"] = "E9-S9-T1"

        with tempfile.TemporaryDirectory() as tmp:
            repo_root = pathlib.Path(tmp)
            scope_dir = repo_root / "docs" / "09_Execution_Governance"
            scope_dir.mkdir(parents=True, exist_ok=True)
            scope_path = scope_dir / "E9-S9-T1_Scope_Note.md"
            scope_path.write_text(
                "\n".join(
                    [
                        "# Scope Note",
                        "## Isolation Metadata (for parallel-safe execution)",
                        "",
                        "- `owned_paths`: `docs/09_Execution_Governance/E9-S9-T1_Scope_Note.md`",
                        "- `shared_paths`: `none`",
                        "- `no_touch`: `docs/06_Frontend_Design/**`",
                        "",
                        "## Verification",
                    ]
                ),
                encoding="utf-8",
            )

            hydrated = self.module._hydrate_issue_isolation(issue, None, repo_root)

        self.assertEqual(
            hydrated["owned_paths"],
            ["docs/09_Execution_Governance/E9-S9-T1_Scope_Note.md"],
        )
        self.assertEqual(hydrated["shared_paths"], [])
        self.assertEqual(hydrated["no_touch_paths"], ["docs/06_Frontend_Design/**"])
        self.assertEqual(hydrated["isolation_metadata_source"], "scope_note")
        self.assertEqual(hydrated["isolation_metadata_status"], "ready")

    def test_parallel_selection_excludes_missing_owned_paths_metadata(self):
        issue_missing = self._minimal_issue("TextBridge-test.1.1.1")
        issue_missing["comments"] = [{"text": "Isolation metadata: no_touch=docs/**."}]
        issue_ready = self._minimal_issue("TextBridge-test.1.1.2")
        issue_ready["external_ref"] = "E9-S10-T1"
        issue_ready["labels"] = ["subtask", "story:E9-S10"]
        issue_ready["comments"] = [{"text": "Isolation metadata: owned_paths=scripts/b.py; shared_paths=none; no_touch=docs/**."}]

        hydrated = [
            self.module._hydrate_issue_isolation(issue_missing, None, ROOT),
            self.module._hydrate_issue_isolation(issue_ready, None, ROOT),
        ]

        leaves, excluded_assigned, excluded_story, excluded_paths, excluded_missing = self.module._eligible_leaves(
            hydrated,
            dep_index=None,
            include_in_progress=False,
            blocked_story_tokens=set(),
            active_allocations=[],
            assigned_task_ids=set(),
            require_parallel_safe_metadata=True,
        )

        self.assertEqual([item["id"] for item in leaves], ["TextBridge-test.1.1.2"])
        self.assertEqual(excluded_assigned, 0)
        self.assertEqual(excluded_story, 0)
        self.assertEqual(excluded_paths, 0)
        self.assertEqual(excluded_missing, 1)

    def test_runtime_replacement_is_treated_as_leaf_task(self):
        issue = {
            "id": "TextBridge-le1",
            "title": "E2-S2 runtime replacement: single-active render job orchestration under runtime-owned paths",
            "issue_type": "task",
            "status": "open",
            "labels": ["correction:runtime-alignment", "runtime-replacement", "story:E2-S2"],
            "priority": 2,
        }

        self.assertTrue(self.module._is_leaf_subtask(issue))

    def test_runtime_replacement_is_dispatchable_before_owned_paths_exist(self):
        issue = {
            "title": "E2-S2 runtime replacement: single-active render job orchestration under runtime-owned paths",
            "close_gate": "runtime_paths_required",
            "alignment_metadata_source": "fallback_inferred",
            "alignment_metadata_complete": False,
            "runtime_owned_paths_present": False,
        }

        ok, reason = self.module._is_runtime_alignment_dispatchable(issue)

        self.assertTrue(ok)
        self.assertEqual(reason, "")


if __name__ == "__main__":
    unittest.main()
