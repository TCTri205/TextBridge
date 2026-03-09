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


class ParseDocumentInvariantTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.module = load_module(
            "parse_document_invariants",
            ROOT / "scripts" / "parse_document_invariants.py",
        )

    def test_start_parse_transitions_uploaded_to_parsing(self):
        store = self.module.InMemoryParseDocumentStore()
        document = store.register_uploaded_document(
            workspace_id="ws-1",
            actor_id="actor-1",
            file_url="https://storage.example.com/uploads/doc-1.png",
        )

        decision = store.start_parse(
            workspace_id="ws-1",
            actor_id="actor-1",
            file_url=document.file_url,
            authenticated=True,
            request_id="req-1",
        )

        self.assertEqual(decision.action, "accept")
        self.assertEqual(decision.status_code, 202)
        self.assertEqual(decision.document.status, "PARSING")
        self.assertEqual(store.get_document(document.file_url).status, "PARSING")
        audit_event = store.last_guardrail_audit_event()
        self.assertEqual(audit_event["result_code"], 202)
        self.assertEqual(audit_event["request_id"], "req-1")

    def test_success_envelope_stays_public_safe(self):
        document = self.module.ParseDocumentRecord(
            document_id="doc-1",
            workspace_id="ws-1",
            actor_id="actor-1",
            file_url="https://storage.example.com/uploads/doc-1.png",
            status="PARSING",
            provider_payload_ref="s3://provider/raw/doc-1.json",
            provider_payload_hash="hash-1",
        )

        envelope = self.module.build_parse_accepted_envelope(
            document,
            request_id="req-2",
            timestamp="2026-03-09T10:00:00+00:00",
        )

        self.assertEqual(
            envelope,
            {
                "data": {"documentId": "doc-1", "status": "PARSING"},
                "meta": {
                    "requestId": "req-2",
                    "timestamp": "2026-03-09T10:00:00+00:00",
                },
            },
        )
        envelope_text = str(envelope)
        self.assertNotIn("provider_payload_ref", envelope_text)
        self.assertNotIn("provider_payload_hash", envelope_text)

    def test_unauthenticated_request_rejects_before_state_change(self):
        store = self.module.InMemoryParseDocumentStore()
        document = store.register_uploaded_document(
            workspace_id="ws-1",
            actor_id="actor-1",
            file_url="https://storage.example.com/uploads/doc-2.png",
        )

        decision = store.start_parse(
            workspace_id="ws-1",
            actor_id="actor-1",
            file_url=document.file_url,
            authenticated=False,
            request_id="req-3",
        )

        self.assertEqual(decision.action, "reject")
        self.assertEqual(decision.status_code, 401)
        self.assertEqual(decision.reason, "unauthenticated")
        self.assertEqual(store.get_document(document.file_url).status, "UPLOADED")
        self.assertIsNone(store.last_dispatch_payload())

    def test_cross_workspace_or_actor_request_rejects_as_forbidden(self):
        store = self.module.InMemoryParseDocumentStore()
        document = store.register_uploaded_document(
            workspace_id="ws-1",
            actor_id="actor-1",
            file_url="https://storage.example.com/uploads/doc-3.png",
        )

        decision = store.start_parse(
            workspace_id="ws-2",
            actor_id="actor-1",
            file_url=document.file_url,
            authenticated=True,
            request_id="req-4",
        )
        self.assertEqual(decision.action, "reject")
        self.assertEqual(decision.status_code, 403)
        self.assertEqual(decision.reason, "forbidden_scope")
        self.assertEqual(store.get_document(document.file_url).status, "UPLOADED")

        second = store.start_parse(
            workspace_id="ws-1",
            actor_id="actor-2",
            file_url=document.file_url,
            authenticated=True,
            request_id="req-5",
        )
        self.assertEqual(second.status_code, 403)
        self.assertEqual(store.get_document(document.file_url).status, "UPLOADED")

    def test_unknown_file_url_rejects_with_bad_request(self):
        store = self.module.InMemoryParseDocumentStore()

        decision = store.start_parse(
            workspace_id="ws-1",
            actor_id="actor-1",
            file_url="https://storage.example.com/uploads/missing.png",
            authenticated=True,
            request_id="req-6",
        )

        self.assertEqual(decision.action, "reject")
        self.assertEqual(decision.status_code, 400)
        self.assertEqual(decision.reason, "unknown_file_url")

    def test_parse_cannot_restart_once_document_left_uploaded_state(self):
        store = self.module.InMemoryParseDocumentStore()
        document = store.register_uploaded_document(
            workspace_id="ws-1",
            actor_id="actor-1",
            file_url="https://storage.example.com/uploads/doc-4.png",
        )

        first = store.start_parse(
            workspace_id="ws-1",
            actor_id="actor-1",
            file_url=document.file_url,
            authenticated=True,
            request_id="req-7",
        )
        self.assertEqual(first.status_code, 202)

        second = store.start_parse(
            workspace_id="ws-1",
            actor_id="actor-1",
            file_url=document.file_url,
            authenticated=True,
            request_id="req-8",
        )
        self.assertEqual(second.action, "reject")
        self.assertEqual(second.status_code, 400)
        self.assertEqual(second.reason, "invalid_document_state")

    def test_internal_dispatch_payload_keeps_provider_fields_off_public_response(self):
        store = self.module.InMemoryParseDocumentStore()
        document = store.register_uploaded_document(
            workspace_id="ws-1",
            actor_id="actor-1",
            file_url="https://storage.example.com/uploads/doc-5.png",
            provider_payload_ref="s3://provider/raw/doc-5.json",
            provider_payload_hash="hash-5",
        )

        decision = store.start_parse(
            workspace_id="ws-1",
            actor_id="actor-1",
            file_url=document.file_url,
            authenticated=True,
            request_id="req-9",
            force_ocr=True,
            provider_hint="auto",
        )

        self.assertEqual(decision.status_code, 202)
        dispatch = store.last_dispatch_payload()
        self.assertIsNotNone(dispatch)
        self.assertEqual(dispatch["provider_payload_ref"], "s3://provider/raw/doc-5.json")
        self.assertEqual(dispatch["provider_payload_hash"], "hash-5")
        self.assertEqual(dispatch["provider_hint"], "auto")

        envelope = self.module.build_parse_accepted_envelope(
            decision.document,
            request_id="req-10",
            timestamp="2026-03-09T10:05:00+00:00",
        )
        self.module.assert_public_parse_response_safe(envelope)
        self.assertNotIn("provider_payload_ref", str(envelope))
        self.assertNotIn("provider_hint", str(envelope))

    def test_public_payload_guard_rejects_internal_only_keys(self):
        with self.assertRaises(self.module.ParseDocumentInvariantError):
            self.module.assert_public_parse_response_safe(
                {
                    "data": {
                        "documentId": "doc-6",
                        "status": "PARSING",
                        "providerPayloadRef": "s3://provider/raw/doc-6.json",
                    },
                    "meta": {"requestId": "req-11", "timestamp": "2026-03-09T11:00:00Z"},
                }
            )

    def test_rate_limit_guard_rejects_before_state_change_with_canonical_error(self):
        store = self.module.InMemoryParseDocumentStore()
        document = store.register_uploaded_document(
            workspace_id="ws-1",
            actor_id="actor-1",
            file_url="https://storage.example.com/uploads/doc-6.png",
        )

        decision = store.start_parse(
            workspace_id="ws-1",
            actor_id="actor-1",
            file_url=document.file_url,
            authenticated=True,
            request_id="req-12",
            rate_limit_remaining=0,
            retry_after_seconds=30,
        )

        self.assertEqual(decision.action, "reject")
        self.assertEqual(decision.status_code, 429)
        self.assertEqual(decision.reason, "rate_limit_exceeded")
        self.assertEqual(decision.error_code, "ERROR_RATE_LIMIT_EXCEEDED")
        self.assertEqual(store.get_document(document.file_url).status, "UPLOADED")
        self.assertIsNone(store.last_dispatch_payload())
        self.assertEqual(store.last_guardrail_audit_event()["endpoint"], "/v2/documents/parse")
        self.assertEqual(store.last_guardrail_audit_event()["decision"], "reject")
        self.assertEqual(store.last_guardrail_audit_event()["result_code"], 429)

        guardrail = self.module.evaluate_parse_guardrail(
            request_id="req-12",
            workspace_id="ws-1",
            actor_id="actor-1",
            rate_limit_remaining=0,
            retry_after_seconds=30,
        )
        envelope = self.module.build_guardrail_error_envelope(
            guardrail,
            request_id="req-12",
        )
        self.assertEqual(envelope["error"]["code"], "ERROR_RATE_LIMIT_EXCEEDED")
        self.assertEqual(envelope["error"]["details"]["retryAfterSeconds"], 30)

    def test_payload_size_limit_rejects_before_dispatch_with_canonical_error(self):
        store = self.module.InMemoryParseDocumentStore()
        document = store.register_uploaded_document(
            workspace_id="ws-2",
            actor_id="actor-2",
            file_url="https://storage.example.com/uploads/doc-8.png",
        )

        decision = store.start_parse(
            workspace_id="ws-2",
            actor_id="actor-2",
            file_url=document.file_url,
            authenticated=True,
            request_id="req-14",
            payload_size_bytes=10485761,
            payload_size_limit_bytes=10485760,
        )

        self.assertEqual(decision.action, "reject")
        self.assertEqual(decision.status_code, 413)
        self.assertEqual(decision.reason, "payload_size_exceeded")
        self.assertEqual(decision.error_code, "ERROR_PAYLOAD_TOO_LARGE")
        self.assertEqual(store.get_document(document.file_url).status, "UPLOADED")
        self.assertIsNone(store.last_dispatch_payload())
        audit_event = store.last_guardrail_audit_event()
        self.assertEqual(audit_event["limit_name"], "payload_size_bytes")
        self.assertEqual(audit_event["observed_value"], 10485761)
        self.assertEqual(audit_event["limit_value"], 10485760)

        guardrail = self.module.evaluate_parse_guardrail(
            request_id="req-14",
            workspace_id="ws-2",
            actor_id="actor-2",
            payload_size_bytes=10485761,
            payload_size_limit_bytes=10485760,
        )
        envelope = self.module.build_guardrail_error_envelope(
            guardrail,
            request_id="req-14",
        )
        self.assertEqual(envelope["error"]["code"], "ERROR_PAYLOAD_TOO_LARGE")
        self.assertEqual(envelope["error"]["details"]["payloadSizeBytes"], 10485761)
        self.assertEqual(
            envelope["error"]["details"]["maxPayloadSizeBytes"], 10485760
        )

    def test_page_count_limit_rejects_before_dispatch(self):
        store = self.module.InMemoryParseDocumentStore()
        document = store.register_uploaded_document(
            workspace_id="ws-3",
            actor_id="actor-3",
            file_url="https://storage.example.com/uploads/doc-9.png",
        )

        decision = store.start_parse(
            workspace_id="ws-3",
            actor_id="actor-3",
            file_url=document.file_url,
            authenticated=True,
            request_id="req-15",
            page_count=11,
            max_page_count=10,
        )

        self.assertEqual(decision.action, "reject")
        self.assertEqual(decision.status_code, 422)
        self.assertEqual(decision.reason, "page_count_exceeded")
        self.assertEqual(decision.error_code, "ERROR_PAGE_COUNT_LIMIT_EXCEEDED")
        self.assertEqual(store.get_document(document.file_url).status, "UPLOADED")
        self.assertIsNone(store.last_dispatch_payload())
        audit_event = store.last_guardrail_audit_event()
        self.assertEqual(audit_event["limit_name"], "page_count")
        self.assertEqual(audit_event["observed_value"], 11)
        self.assertEqual(audit_event["limit_value"], 10)

    def test_timeout_budget_rejects_before_dispatch(self):
        store = self.module.InMemoryParseDocumentStore()
        document = store.register_uploaded_document(
            workspace_id="ws-4",
            actor_id="actor-4",
            file_url="https://storage.example.com/uploads/doc-10.png",
        )

        decision = store.start_parse(
            workspace_id="ws-4",
            actor_id="actor-4",
            file_url=document.file_url,
            authenticated=True,
            request_id="req-16",
            elapsed_seconds=16,
            timeout_budget_seconds=15,
        )

        self.assertEqual(decision.action, "reject")
        self.assertEqual(decision.status_code, 408)
        self.assertEqual(decision.reason, "timeout_exceeded")
        self.assertEqual(decision.error_code, "ERROR_REQUEST_TIMEOUT")
        self.assertEqual(store.get_document(document.file_url).status, "UPLOADED")
        self.assertIsNone(store.last_dispatch_payload())
        audit_event = store.last_guardrail_audit_event()
        self.assertEqual(audit_event["limit_name"], "timeout_seconds")
        self.assertEqual(audit_event["observed_value"], 16)
        self.assertEqual(audit_event["limit_value"], 15)

    def test_quota_guard_rejects_before_dispatch_and_keeps_auditability(self):
        store = self.module.InMemoryParseDocumentStore()
        document = store.register_uploaded_document(
            workspace_id="ws-9",
            actor_id="actor-9",
            file_url="https://storage.example.com/uploads/doc-7.png",
        )

        decision = store.start_parse(
            workspace_id="ws-9",
            actor_id="actor-9",
            file_url=document.file_url,
            authenticated=True,
            request_id="req-13",
            quota_remaining=0,
        )

        self.assertEqual(decision.action, "reject")
        self.assertEqual(decision.status_code, 429)
        self.assertEqual(decision.reason, "quota_exceeded")
        self.assertEqual(decision.error_code, "ERROR_QUOTA_EXCEEDED")
        self.assertEqual(store.get_document(document.file_url).status, "UPLOADED")
        self.assertIsNone(store.last_dispatch_payload())
        audit_event = store.last_guardrail_audit_event()
        self.assertEqual(audit_event["workspace_id"], "ws-9")
        self.assertEqual(audit_event["request_id"], "req-13")
        self.assertEqual(audit_event["reason"], "quota_exceeded")
        self.assertEqual(audit_event["result_code"], 429)


if __name__ == "__main__":
    unittest.main()
