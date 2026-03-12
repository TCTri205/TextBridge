import importlib.util
import json
import pathlib
import subprocess
import sys
import unittest


ROOT = pathlib.Path(__file__).resolve().parents[1]
CONTENT_POLICY_PATH = (
    ROOT / "services" / "worker-parse" / "src" / "textbridge_worker_parse" / "content_policy.py"
)
PARSE_MAIN_PATH = ROOT / "services" / "worker-parse" / "src" / "textbridge_worker_parse" / "main.py"


def load_module(path: pathlib.Path, module_name: str):
    spec = importlib.util.spec_from_file_location(module_name, path)
    module = importlib.util.module_from_spec(spec)
    assert spec.loader is not None
    sys.modules[module_name] = module
    spec.loader.exec_module(module)
    return module


def run_node(script: str) -> dict[str, object]:
    completed = subprocess.run(
        [
            "node",
            "--experimental-strip-types",
            "--input-type=module",
            "-e",
            script,
        ],
        cwd=ROOT,
        check=True,
        capture_output=True,
        text=True,
    )
    return json.loads(completed.stdout)


class ContentPolicyRuntimeContractTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.runtime_module = load_module(CONTENT_POLICY_PATH, "test_content_policy_runtime")
        cls.parse_main = load_module(PARSE_MAIN_PATH, "test_content_policy_parse_main")

    def test_runtime_policy_rejects_prohibited_class_with_canonical_error(self):
        verifier = self.parse_main.create_parse_content_policy_verifier()
        decision = verifier.evaluate(
            [
                self.runtime_module.PolicySignal(
                    detected_class="receipt",
                    confidence=0.91,
                    source_ref="classifier-z",
                ),
                self.runtime_module.PolicySignal(
                    detected_class="passport",
                    confidence=0.91,
                    source_ref="classifier-a",
                ),
            ]
        )

        self.assertEqual(decision.action, "reject")
        self.assertEqual(decision.error_code, "ERROR_CONTENT_POLICY_VIOLATION")
        self.assertEqual(decision.violating_class, "PASSPORT")
        self.assertEqual(
            verifier.build_public_error(decision, request_id="req-policy-runtime"),
            {
                "error": {
                    "code": "ERROR_CONTENT_POLICY_VIOLATION",
                    "message": "Processing blocked by content policy",
                    "details": {
                        "requestId": "req-policy-runtime",
                        "detectedClass": "PASSPORT",
                        "confidence": 0.91,
                    },
                }
            },
        )

    def test_contract_evaluator_matches_runtime_envelope(self):
        payload = run_node(
            """
import {
  buildContentPolicyErrorResponse,
  evaluateContentPolicy,
} from "./packages/contracts/src/index.ts";

const decision = evaluateContentPolicy({
  signals: [
    {
      detected_class: "ui screenshot",
      confidence: 0.99,
      source_ref: "classifier-b",
    },
    {
      detected_class: "bank statement",
      confidence: 0.97,
      source_ref: "classifier-a",
    },
  ],
});

console.log(JSON.stringify({
  decision,
  envelope: buildContentPolicyErrorResponse({
    decision,
    request_id: "req-policy-1",
  }),
}));
""".strip()
        )

        self.assertEqual(payload["decision"]["action"], "reject")
        self.assertEqual(payload["decision"]["status_code"], 403)
        self.assertEqual(payload["decision"]["violating_class"], "BANK_STATEMENT")
        self.assertEqual(
            payload["envelope"],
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

    def test_contract_public_error_rejects_internal_only_keys(self):
        payload = run_node(
            """
import { assertPublicContentPolicyErrorSafe } from "./packages/contracts/src/index.ts";

try {
  assertPublicContentPolicyErrorSafe({
    error: {
      code: "ERROR_CONTENT_POLICY_VIOLATION",
      message: "Processing blocked by content policy",
      details: {
        detectedClass: "BANK_STATEMENT",
        confidence: 0.99,
        sourceRef: "provider-classifier",
      },
    },
  });
  console.log(JSON.stringify({ ok: true }));
} catch (error) {
  console.log(JSON.stringify({ ok: false, message: error instanceof Error ? error.message : String(error) }));
}
""".strip()
        )

        self.assertFalse(payload["ok"])
        self.assertIn("internal-only", payload["message"])


if __name__ == "__main__":
    unittest.main()
