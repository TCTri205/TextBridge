import importlib.util
import pathlib
import sys
import unittest
from datetime import datetime, timedelta, timezone


ROOT = pathlib.Path(__file__).resolve().parents[1]


def load_module(module_name: str, file_path: pathlib.Path):
    spec = importlib.util.spec_from_file_location(module_name, file_path)
    if spec is None or spec.loader is None:
        raise RuntimeError(f"Unable to load module from {file_path}")
    module = importlib.util.module_from_spec(spec)
    sys.modules[module_name] = module
    spec.loader.exec_module(module)
    return module


class WebhookSecurityInvariantTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.module = load_module(
            "webhook_security_invariants",
            ROOT / "scripts" / "webhook_security_invariants.py",
        )

    def test_missing_signature_rejected_as_unauthorized(self):
        now = datetime.now(timezone.utc)
        decision = self.module.evaluate_webhook_request(
            now_utc=now,
            signature=None,
            timestamp=now.isoformat(),
            nonce="n-1",
            seen_nonces=set(),
        )
        self.assertEqual(decision.action, "reject")
        self.assertEqual(decision.error_code, "ERROR_CALLBACK_UNAUTHORIZED")
        self.assertEqual(decision.reason, "missing_signature")

    def test_timestamp_too_old_rejected(self):
        now = datetime.now(timezone.utc)
        old = now - timedelta(seconds=self.module.REPLAY_WINDOW_SECONDS + 1)
        decision = self.module.evaluate_webhook_request(
            now_utc=now,
            signature="sig",
            timestamp=old.isoformat(),
            nonce="n-2",
            seen_nonces=set(),
        )
        self.assertEqual(decision.action, "reject")
        self.assertEqual(decision.error_code, "ERROR_CALLBACK_REPLAY_REJECTED")
        self.assertEqual(decision.reason, "timestamp_too_old")

    def test_timestamp_too_new_rejected(self):
        now = datetime.now(timezone.utc)
        future = now + timedelta(seconds=self.module.SKEW_TOLERANCE_SECONDS + 1)
        decision = self.module.evaluate_webhook_request(
            now_utc=now,
            signature="sig",
            timestamp=future.isoformat(),
            nonce="n-3",
            seen_nonces=set(),
        )
        self.assertEqual(decision.action, "reject")
        self.assertEqual(decision.error_code, "ERROR_CALLBACK_REPLAY_REJECTED")
        self.assertEqual(decision.reason, "timestamp_too_new")

    def test_nonce_replay_rejected(self):
        now = datetime.now(timezone.utc)
        seen = set()
        first = self.module.evaluate_webhook_request(
            now_utc=now,
            signature="sig",
            timestamp=now.isoformat(),
            nonce="n-4",
            seen_nonces=seen,
        )
        second = self.module.evaluate_webhook_request(
            now_utc=now,
            signature="sig",
            timestamp=now.isoformat(),
            nonce="n-4",
            seen_nonces=seen,
        )
        self.assertEqual(first.action, "accept")
        self.assertEqual(second.action, "reject")
        self.assertEqual(second.error_code, "ERROR_CALLBACK_REPLAY_REJECTED")
        self.assertEqual(second.reason, "nonce_replayed")

    def test_valid_request_accepted(self):
        now = datetime.now(timezone.utc)
        decision = self.module.evaluate_webhook_request(
            now_utc=now,
            signature="sig",
            timestamp=now.isoformat().replace("+00:00", "Z"),
            nonce="n-5",
            seen_nonces=set(),
        )
        self.assertEqual(decision.action, "accept")
        self.assertIsNone(decision.error_code)


if __name__ == "__main__":
    unittest.main()
