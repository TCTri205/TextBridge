import importlib.util
import pathlib
import sys
import unittest
from datetime import datetime, timezone

import yaml


ROOT = pathlib.Path(__file__).resolve().parents[1]
OPENAPI_PATH = ROOT / "docs" / "04_API_Contracts" / "openapi.v2.1.full.yaml"


def load_module(module_name: str, file_path: pathlib.Path):
    spec = importlib.util.spec_from_file_location(module_name, file_path)
    if spec is None or spec.loader is None:
        raise RuntimeError(f"Unable to load module from {file_path}")
    module = importlib.util.module_from_spec(spec)
    sys.modules[module_name] = module
    spec.loader.exec_module(module)
    return module


class WebhookRetryInvariantTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.module = load_module(
            "webhook_retry_invariants",
            ROOT / "scripts" / "webhook_retry_invariants.py",
        )
        cls.spec = yaml.safe_load(OPENAPI_PATH.read_text(encoding="utf-8"))
        cls.schemas = cls.spec["components"]["schemas"]

    def test_openapi_callback_contract_makes_retry_and_dead_letter_policy_explicit(self):
        webhook_url = self.schemas["RenderRequestV2"]["properties"]["webhookUrl"]["description"]
        callback_request = self.schemas["WebhookCallbackRequestV2"]["description"]

        self.assertIn("exponential backoff", webhook_url)
        self.assertIn("maxAttempts = 3", webhook_url)
        self.assertIn("DEAD_LETTER", webhook_url)
        self.assertIn("without", callback_request)
        self.assertIn("DEAD_LETTER", callback_request)
        self.assertIn("terminal render lifecycle", callback_request)

    def test_retryable_failures_back_off_exponentially_and_dead_letter_at_budget(self):
        attempted_at = datetime(2026, 3, 9, 10, 0, tzinfo=timezone.utc)
        delivery = self.module.build_callback_delivery(
            delivery_id="wd-retry",
            event_type="RENDER.COMPLETED",
            job_id="job-1",
            render_status="COMPLETED",
        )

        first = self.module.apply_delivery_attempt(
            delivery,
            attempted_at=attempted_at,
            response_status=503,
        )
        self.assertEqual(first.decision, "RETRY")
        self.assertEqual(first.error_code, "WEBHOOK_UPSTREAM_5XX")
        self.assertEqual(first.backoff_ms, 500)
        self.assertEqual(first.backoff_window_ms, {"min": 400, "nominal": 500, "max": 600})
        self.assertEqual(first.delivery.status, "PENDING")
        self.assertEqual(first.delivery.attempt_count, 1)
        self.assertEqual(first.next_retry_at, "2026-03-09T10:00:00.500000+00:00")

        second = self.module.apply_delivery_attempt(
            first.delivery,
            attempted_at=attempted_at,
            response_status=429,
        )
        self.assertEqual(second.decision, "RETRY")
        self.assertEqual(second.error_code, "WEBHOOK_RATE_LIMITED")
        self.assertEqual(second.backoff_ms, 1000)
        self.assertEqual(second.backoff_window_ms, {"min": 800, "nominal": 1000, "max": 1200})
        self.assertEqual(second.delivery.status, "PENDING")
        self.assertEqual(second.delivery.attempt_count, 2)
        self.assertEqual(second.next_retry_at, "2026-03-09T10:00:01+00:00")

        third = self.module.apply_delivery_attempt(
            second.delivery,
            attempted_at=attempted_at,
            transport_error="connection_reset",
        )
        self.assertEqual(third.decision, "DEAD_LETTER")
        self.assertEqual(third.error_code, "WEBHOOK_TRANSPORT_ERROR")
        self.assertIsNone(third.backoff_ms)
        self.assertEqual(third.delivery.status, "DEAD_LETTER")
        self.assertEqual(third.delivery.attempt_count, 3)
        self.assertEqual(third.delivery.dead_lettered_at, attempted_at.isoformat())
        self.assertIsNone(third.delivery.next_retry_at)

    def test_non_retryable_4xx_moves_directly_to_dead_letter(self):
        attempted_at = datetime(2026, 3, 9, 10, 0, tzinfo=timezone.utc)
        delivery = self.module.build_callback_delivery(
            delivery_id="wd-terminal",
            event_type="RENDER.FAILED",
            job_id="job-2",
            render_status="FAILED",
        )

        decision = self.module.apply_delivery_attempt(
            delivery,
            attempted_at=attempted_at,
            response_status=400,
        )

        self.assertEqual(decision.decision, "DEAD_LETTER")
        self.assertEqual(decision.error_code, "WEBHOOK_NON_RETRYABLE_RESPONSE")
        self.assertEqual(decision.delivery.status, "DEAD_LETTER")
        self.assertEqual(decision.delivery.attempt_count, 1)
        self.assertIsNone(decision.delivery.next_retry_at)

    def test_successful_delivery_preserves_terminal_render_outcome(self):
        attempted_at = datetime(2026, 3, 9, 10, 0, tzinfo=timezone.utc)
        delivery = self.module.build_callback_delivery(
            delivery_id="wd-success",
            event_type="RENDER.FAILED",
            job_id="job-3",
            render_status="FAILED",
        )

        decision = self.module.apply_delivery_attempt(
            delivery,
            attempted_at=attempted_at,
            response_status=204,
        )

        self.assertEqual(decision.decision, "DELIVERED")
        self.assertEqual(decision.delivery.status, "DELIVERED")
        self.assertEqual(decision.delivery.render_status, "FAILED")
        self.assertEqual(decision.delivery.attempt_count, 1)
        self.assertIsNone(decision.delivery.dead_lettered_at)

    def test_terminal_delivery_cannot_transition_again(self):
        attempted_at = datetime(2026, 3, 9, 10, 0, tzinfo=timezone.utc)
        delivery = self.module.build_callback_delivery(
            delivery_id="wd-noop",
            event_type="RENDER.COMPLETED",
            job_id="job-4",
            render_status="COMPLETED",
        )
        dead_lettered = self.module.apply_delivery_attempt(
            delivery,
            attempted_at=attempted_at,
            response_status=400,
        ).delivery

        with self.assertRaises(self.module.WebhookRetryInvariantError):
            self.module.apply_delivery_attempt(
                dead_lettered,
                attempted_at=attempted_at,
                response_status=200,
            )


if __name__ == "__main__":
    unittest.main()
