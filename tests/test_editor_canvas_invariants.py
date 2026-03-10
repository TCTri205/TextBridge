import importlib.util
import pathlib
import sys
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


class EditorCanvasInvariantTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.module = load_module(
            "editor_canvas_invariants",
            ROOT / "scripts" / "editor_canvas_invariants.py",
        )

    def make_blocks(self):
        BlockRecord = self.module.BlockRecord
        return [
            BlockRecord(block_id="block_text_001", block_type="TEXT", page=0),
            BlockRecord(block_id="block_text_002", block_type="TEXT", page=0),
            BlockRecord(block_id="block_figure_001", block_type="FIGURE", page=0),
            BlockRecord(block_id="block_table_001", block_type="TABLE", page=1),
        ]

    def make_anchors(self):
        LayoutAnchorRecord = self.module.LayoutAnchorRecord
        return [
            LayoutAnchorRecord(anchor_id="block_text_001", block_id="block_text_001"),
            LayoutAnchorRecord(anchor_id="block_text_002", block_id="block_text_002"),
        ]

    def test_preflight_accepts_canonical_text_anchors_only(self):
        result = self.module.preflight_markdown(
            markdown="[Hello]{#block_text_001}\n[World]{#block_text_002}",
            blocks=self.make_blocks(),
            anchors=self.make_anchors(),
        )

        self.assertTrue(result["ok"])
        self.assertIsNone(result["code"])
        self.assertEqual(
            result["mappingReport"],
            {"missingAnchors": [], "duplicateAnchors": [], "orphanAnchors": []},
        )

    def test_preflight_rejects_malformed_anchor_before_api_call(self):
        result = self.module.preflight_markdown(
            markdown="[Hello]{#block_text_001",
            blocks=self.make_blocks(),
            anchors=self.make_anchors(),
        )

        self.assertFalse(result["ok"])
        self.assertEqual(result["code"], self.module.CLIENT_MARKDOWN_SYNTAX_INVALID)
        self.assertIsNone(result["mappingReport"])

    def test_preflight_reports_missing_duplicate_and_orphan_anchors(self):
        result = self.module.preflight_markdown(
            markdown="[Hello]{#block_text_001}\n[Again]{#block_text_001}\n[Ghost]{#block_missing}",
            blocks=self.make_blocks(),
            anchors=self.make_anchors(),
        )

        self.assertFalse(result["ok"])
        self.assertEqual(result["code"], self.module.ERROR_MAPPING_FAILED)
        self.assertEqual(
            result["mappingReport"],
            {
                "missingAnchors": ["block_text_002"],
                "duplicateAnchors": ["block_text_001"],
                "orphanAnchors": ["block_missing"],
            },
        )

    def test_canvas_selection_ignores_non_editable_blocks(self):
        editable_ids = self.module.derive_editable_anchor_ids(
            self.make_blocks(),
            self.make_anchors(),
        )

        self.assertEqual(
            self.module.select_block_from_canvas(
                block_id="block_text_002",
                editable_anchor_ids=editable_ids,
            ),
            "block_text_002",
        )
        self.assertIsNone(
            self.module.select_block_from_canvas(
                block_id="block_figure_001",
                editable_anchor_ids=editable_ids,
            )
        )

    def test_non_text_anchor_contract_is_rejected(self):
        LayoutAnchorRecord = self.module.LayoutAnchorRecord

        with self.assertRaises(self.module.EditorCanvasInvariantError):
            self.module.derive_editable_anchor_ids(
                self.make_blocks(),
                [LayoutAnchorRecord(anchor_id="block_figure_001", block_id="block_figure_001")],
            )

    def test_render_action_state_blocks_validator_lock_and_active_job(self):
        self.assertEqual(
            self.module.derive_render_action_state(
                is_mapping_valid=False,
                snapshot_status="DRAFT",
                job_status=None,
            ),
            "blocked_by_validator",
        )
        self.assertEqual(
            self.module.derive_render_action_state(
                is_mapping_valid=True,
                snapshot_status="LOCKED",
                job_status=None,
            ),
            "blocked_by_lock",
        )
        self.assertEqual(
            self.module.derive_render_action_state(
                is_mapping_valid=True,
                snapshot_status="ARCHIVED",
                job_status=None,
            ),
            "blocked_by_lock",
        )
        self.assertEqual(
            self.module.derive_render_action_state(
                is_mapping_valid=True,
                snapshot_status="DRAFT",
                job_status="RUNNING",
            ),
            "blocked_by_active_job",
        )
        self.assertEqual(
            self.module.derive_render_action_state(
                is_mapping_valid=True,
                snapshot_status="DRAFT",
                job_status="FAILED",
            ),
            "enabled",
        )

    def test_render_submit_conflict_follows_existing_active_job(self):
        result = self.module.apply_render_submit_result(
            current_job_id=None,
            current_job_status=None,
            response_code=self.module.ERROR_RENDER_ALREADY_IN_PROGRESS,
            error_details={
                "documentId": "doc-1",
                "activeJobId": "job-existing",
                "activeJobStatus": "RUNNING",
            },
        )

        self.assertEqual(result["activeJobId"], "job-existing")
        self.assertEqual(result["jobStatus"], "RUNNING")
        self.assertEqual(result["renderActionState"], "blocked_by_active_job")
        self.assertTrue(result["followExistingJob"])

    def test_render_submit_accepts_new_job_and_blocks_cta(self):
        result = self.module.apply_render_submit_result(
            current_job_id=None,
            current_job_status=None,
            response_code=None,
            accepted_job_id="job-new",
        )

        self.assertEqual(result["activeJobId"], "job-new")
        self.assertEqual(result["jobStatus"], "PENDING")
        self.assertEqual(result["renderActionState"], "blocked_by_active_job")
        self.assertFalse(result["followExistingJob"])

    def test_poll_delay_uses_server_retry_after_over_local_cadence(self):
        delay_ms = self.module.derive_next_job_poll_delay_ms(
            job_status="RUNNING",
            pending_ms=2500,
            running_ms=1200,
            background_multiplier=3,
            is_background=True,
            retry_after_seconds=7,
        )

        self.assertEqual(delay_ms, 7000)

    def test_poll_delay_falls_back_to_status_cadence_and_background_multiplier(self):
        pending_delay = self.module.derive_next_job_poll_delay_ms(
            job_status="PENDING",
            pending_ms=2500,
            running_ms=1200,
            background_multiplier=3,
            is_background=False,
        )
        running_background_delay = self.module.derive_next_job_poll_delay_ms(
            job_status="RUNNING",
            pending_ms=2500,
            running_ms=1200,
            background_multiplier=3,
            is_background=True,
        )

        self.assertEqual(pending_delay, 2500)
        self.assertEqual(running_background_delay, 3600)

    def test_terminal_job_status_stops_polling_even_in_background(self):
        completed_delay = self.module.derive_next_job_poll_delay_ms(
            job_status="COMPLETED",
            pending_ms=2500,
            running_ms=1200,
            background_multiplier=3,
            is_background=True,
        )
        failed_delay = self.module.derive_next_job_poll_delay_ms(
            job_status="FAILED",
            pending_ms=2500,
            running_ms=1200,
            background_multiplier=3,
            is_background=False,
        )

        self.assertIsNone(completed_delay)
        self.assertIsNone(failed_delay)

    def test_snapshot_conflict_keeps_local_draft_and_stops_auto_persist(self):
        result = self.module.apply_patch_response(
            local_markdown="[Draft]{#block_text_001}",
            server_markdown="[Server]{#block_text_001}",
            base_snapshot_id="snap-001",
            response_code=self.module.ERROR_SNAPSHOT_CONFLICT,
        )

        self.assertEqual(result["layoutMarkdown"], "[Draft]{#block_text_001}")
        self.assertEqual(result["serverMarkdown"], "[Server]{#block_text_001}")
        self.assertEqual(result["saveStatus"], "conflict")
        self.assertEqual(result["syncStatus"], "stale_local")
        self.assertTrue(result["hasUnsavedChanges"])

    def test_unsaved_changes_warn_before_unload_until_save_completes(self):
        self.assertTrue(
            self.module.should_warn_before_unload(
                has_unsaved_changes=True,
                save_status="debouncing",
            )
        )
        self.assertTrue(
            self.module.should_warn_before_unload(
                has_unsaved_changes=True,
                save_status="conflict",
            )
        )
        self.assertFalse(
            self.module.should_warn_before_unload(
                has_unsaved_changes=False,
                save_status="saved",
            )
        )

    def test_degraded_network_banner_preserves_local_draft_and_surfaces_retry_hint(self):
        result = self.module.derive_unsaved_changes_banner(
            has_unsaved_changes=True,
            save_status="error",
            is_network_degraded=True,
            retry_after_seconds=7,
        )

        self.assertEqual(result["tone"], "warning")
        self.assertTrue(result["preservesLocalDraft"])
        self.assertFalse(result["blocksAutoPersist"])
        self.assertEqual(result["retryAfterMs"], 7000)

    def test_conflict_banner_blocks_auto_persist_until_merge(self):
        result = self.module.derive_unsaved_changes_banner(
            has_unsaved_changes=True,
            save_status="conflict",
            is_network_degraded=False,
        )

        self.assertEqual(result["tone"], "warning")
        self.assertTrue(result["blocksAutoPersist"])
        self.assertTrue(result["preservesLocalDraft"])

    def test_successful_patch_promotes_local_draft_to_server_snapshot(self):
        result = self.module.apply_patch_response(
            local_markdown="[Saved]{#block_text_001}",
            server_markdown="[Old]{#block_text_001}",
            base_snapshot_id="snap-001",
            response_code=None,
            next_snapshot_id="snap-002",
        )

        self.assertEqual(result["layoutMarkdown"], "[Saved]{#block_text_001}")
        self.assertEqual(result["serverMarkdown"], "[Saved]{#block_text_001}")
        self.assertEqual(result["currentSnapshotId"], "snap-002")
        self.assertEqual(result["baseSnapshotId"], "snap-002")
        self.assertEqual(result["saveStatus"], "saved")
        self.assertFalse(result["hasUnsavedChanges"])


if __name__ == "__main__":
    unittest.main()
