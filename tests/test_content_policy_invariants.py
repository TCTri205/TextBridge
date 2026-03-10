import copy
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


class ContentPolicyInvariantTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.module = load_module(
            "content_policy_invariants",
            ROOT / "scripts" / "content_policy_invariants.py",
        )

    def test_allowed_content_passes_without_public_error(self):
        decision = self.module.evaluate_content_policy(
            [
                self.module.PolicySignal(
                    detected_class="UI_SCREENSHOT",
                    confidence=0.98,
                    source_ref="classifier-a",
                )
            ]
        )

        self.assertEqual(decision.action, "allow")
        self.assertEqual(decision.status_code, 202)
        self.assertEqual(decision.reason, "content_policy_clear")
        self.assertIsNone(decision.error_code)

    def test_prohibited_classes_reject_with_canonical_error(self):
        decision = self.module.evaluate_content_policy(
            [
                self.module.PolicySignal(
                    detected_class="UI_SCREENSHOT",
                    confidence=0.99,
                    source_ref="classifier-b",
                ),
                self.module.PolicySignal(
                    detected_class="bank statement",
                    confidence=0.97,
                    source_ref="classifier-a",
                ),
            ]
        )

        self.assertEqual(decision.action, "reject")
        self.assertEqual(decision.status_code, 403)
        self.assertEqual(decision.error_code, "ERROR_CONTENT_POLICY_VIOLATION")
        self.assertEqual(decision.violating_class, "BANK_STATEMENT")
        self.assertEqual(decision.confidence, 0.97)

        envelope = self.module.build_content_policy_error_envelope(
            decision,
            request_id="req-policy-1",
        )
        self.assertEqual(
            envelope,
            {
                "error": {
                    "code": "ERROR_CONTENT_POLICY_VIOLATION",
                    "message": "Processing blocked by content policy",
                    "details": {
                        "requestId": "req-policy-1",
                        "detectedClass": "BANK_STATEMENT",
                        "confidence": 0.97,
                    },
                }
            },
        )

    def test_same_signals_replay_identically(self):
        signals = [
            self.module.PolicySignal(
                detected_class="receipt",
                confidence=0.91,
                source_ref="classifier-z",
            ),
            self.module.PolicySignal(
                detected_class="passport",
                confidence=0.91,
                source_ref="classifier-a",
            ),
        ]

        first = self.module.evaluate_content_policy(copy.deepcopy(signals))
        second = self.module.evaluate_content_policy(copy.deepcopy(signals))

        self.assertEqual(first.to_payload(), second.to_payload())

    def test_public_error_payload_rejects_internal_only_details(self):
        with self.assertRaises(self.module.ContentPolicyInvariantError):
            self.module.assert_public_policy_error_safe(
                {
                    "error": {
                        "code": "ERROR_CONTENT_POLICY_VIOLATION",
                        "message": "Processing blocked by content policy",
                        "details": {
                            "detectedClass": "BANK_STATEMENT",
                            "confidence": 0.99,
                            "sourceRef": "provider-classifier",
                        },
                    }
                }
            )

    def test_invalid_confidence_is_rejected(self):
        with self.assertRaisesRegex(
            self.module.ContentPolicyInvariantError,
            "confidence",
        ):
            self.module.evaluate_content_policy(
                [
                    self.module.PolicySignal(
                        detected_class="passport",
                        confidence=True,
                        source_ref="classifier-a",
                    )
                ]
            )


if __name__ == "__main__":
    unittest.main()
