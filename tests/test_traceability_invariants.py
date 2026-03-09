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


class TraceabilityInvariantTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.module = load_module(
            "traceability_invariants",
            ROOT / "scripts" / "traceability_invariants.py",
        )

    def test_migration_sql_covers_required_tables_and_constraints(self):
        sql = self.module.build_traceability_migration_sql()
        self.module.validate_traceability_migration(sql)
        self.assertIn("extraction_ingestions", sql)
        self.assertIn("adapter_events", sql)
        self.assertIn("payload_hash text NOT NULL", sql)
        self.assertIn("UNIQUE (document_id, payload_hash, adapter_version)", sql)

    def test_register_ingestion_requires_pointer_hash_and_blocks_raw_payload(self):
        store = self.module.InMemoryTraceabilityStore()
        with self.assertRaises(self.module.TraceabilityError):
            store.register_ingestion(
                document_id="doc-1",
                provider="azure-document-intelligence",
                provider_payload_version="2025-01-01",
                payload_url="not-a-pointer",
                payload_hash="hash-123",
                adapter_version="adapter-v2",
                normalization_status="COMPLETED",
            )

        with self.assertRaises(self.module.TraceabilityError):
            store.register_ingestion(
                document_id="doc-1",
                provider="azure-document-intelligence",
                provider_payload_version="2025-01-01",
                payload_url="s3://bucket/raw/doc-1.json",
                payload_hash="hash-123",
                adapter_version="adapter-v2",
                normalization_status="COMPLETED",
                raw_payload_text="{\"raw\":true}",
            )

    def test_register_ingestion_enforces_dedupe_tuple(self):
        store = self.module.InMemoryTraceabilityStore()
        store.register_ingestion(
            document_id="doc-1",
            provider="azure-document-intelligence",
            provider_payload_version="2025-01-01",
            payload_url="s3://bucket/raw/doc-1.json",
            payload_hash="hash-123",
            adapter_version="adapter-v2",
            normalization_status="COMPLETED",
        )

        with self.assertRaises(self.module.TraceabilityError):
            store.register_ingestion(
                document_id="doc-1",
                provider="azure-document-intelligence",
                provider_payload_version="2025-01-01",
                payload_url="s3://bucket/raw/doc-1-copy.json",
                payload_hash="hash-123",
                adapter_version="adapter-v2",
                normalization_status="COMPLETED",
            )

    def test_adapter_events_reject_plain_payload_keys_even_when_nested(self):
        store = self.module.InMemoryTraceabilityStore()
        ingestion = store.register_ingestion(
            document_id="doc-2",
            provider="azure-document-intelligence",
            provider_payload_version="2025-01-01",
            payload_url="s3://bucket/raw/doc-2.json",
            payload_hash="hash-456",
            adapter_version="adapter-v2",
            normalization_status="FAILED",
        )

        with self.assertRaises(self.module.TraceabilityError):
            store.append_adapter_event(
                ingestion.ingestion_id,
                event_type="NORMALIZATION",
                code="ERROR_NORMALIZATION_FAILED",
                details_json={
                    "failure_stage": "normalize",
                    "diagnostics": {"raw_payload": "{\"secret\":true}"},
                },
            )

    def test_failed_ingestion_requires_event_trail(self):
        store = self.module.InMemoryTraceabilityStore()
        ingestion = store.register_ingestion(
            document_id="doc-3",
            provider="azure-document-intelligence",
            provider_payload_version="2025-01-01",
            payload_url="s3://bucket/raw/doc-3.json",
            payload_hash="hash-789",
            adapter_version="adapter-v2",
            normalization_status="FAILED",
        )

        with self.assertRaises(self.module.TraceabilityError):
            self.module.assert_failure_has_event_trail(ingestion, store.get_events(ingestion.ingestion_id))

        event = store.append_adapter_event(
            ingestion.ingestion_id,
            event_type="NORMALIZATION",
            code="ERROR_NORMALIZATION_FAILED",
            details_json={
                "failure_stage": "normalize",
                "payload_hash": "hash-789",
                "payload_url": "s3://bucket/raw/doc-3.json",
                "warning_count": 1,
            },
        )

        self.module.assert_failure_has_event_trail(ingestion, store.get_events(ingestion.ingestion_id))
        self.assertEqual(event.details_json["payload_hash"], "hash-789")

    def test_trace_log_line_keeps_pointer_metadata_without_leaking_details(self):
        store = self.module.InMemoryTraceabilityStore()
        ingestion = store.register_ingestion(
            document_id="doc-4",
            provider="azure-document-intelligence",
            provider_payload_version="2025-01-01",
            payload_url="s3://bucket/raw/doc-4.json",
            payload_hash="hash-abc",
            adapter_version="adapter-v2",
            normalization_status="FAILED",
        )
        store.append_adapter_event(
            ingestion.ingestion_id,
            event_type="NORMALIZATION",
            code="ERROR_NORMALIZATION_FAILED",
            details_json={
                "failure_stage": "normalize",
                "payload_hash": "hash-abc",
                "payload_url": "s3://bucket/raw/doc-4.json",
                "provider_error_code": "provider-timeout",
            },
        )

        log_line = self.module.build_trace_log_line(
            ingestion, store.get_events(ingestion.ingestion_id)
        )

        self.assertIn("payload_hash=hash-abc", log_line)
        self.assertIn("payload_url=s3://bucket/raw/doc-4.json", log_line)
        self.assertIn("event_codes=ERROR_NORMALIZATION_FAILED", log_line)
        self.assertNotIn("provider_error_code", log_line)
        self.assertNotIn("raw_payload", log_line)


if __name__ == "__main__":
    unittest.main()
