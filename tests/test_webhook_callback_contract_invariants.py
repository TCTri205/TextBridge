import pathlib
import unittest

import yaml


ROOT = pathlib.Path(__file__).resolve().parents[1]
OPENAPI_PATH = ROOT / "docs" / "04_API_Contracts" / "openapi.v2.1.full.yaml"


class WebhookCallbackContractInvariantTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.spec = yaml.safe_load(OPENAPI_PATH.read_text(encoding="utf-8"))
        cls.components = cls.spec["components"]
        cls.schemas = cls.components["schemas"]
        cls.headers = cls.components["headers"]

    def test_render_request_webhook_url_references_signed_callback_contract(self):
        webhook_url = self.schemas["RenderRequestV2"]["properties"]["webhookUrl"]

        self.assertEqual(webhook_url["format"], "uri")
        self.assertIn("WebhookCallbackRequestV2", webhook_url["description"])
        self.assertIn("X-Signature", webhook_url["description"])
        self.assertIn("X-Signature-Timestamp", webhook_url["description"])

    def test_callback_signing_headers_are_machine_readable(self):
        timestamp_header = self.headers["XSignatureTimestamp"]
        signature_header = self.headers["XSignature"]

        self.assertEqual(timestamp_header["schema"]["pattern"], "^[0-9]{13}$")
        self.assertIn("X-Signature", timestamp_header["description"])
        self.assertEqual(signature_header["schema"]["pattern"], "^[A-Fa-f0-9]{64}$")
        self.assertIn("HMAC-SHA256", signature_header["description"])

    def test_callback_request_contract_is_limited_to_terminal_events(self):
        event_type = self.schemas["WebhookCallbackEventTypeV2"]
        callback_request = self.schemas["WebhookCallbackRequestV2"]

        self.assertEqual(
            event_type["enum"],
            ["RENDER.COMPLETED", "RENDER.FAILED"],
        )
        self.assertEqual(
            callback_request["oneOf"],
            [
                {"$ref": "#/components/schemas/WebhookCompletedCallbackV2"},
                {"$ref": "#/components/schemas/WebhookFailedCallbackV2"},
            ],
        )

    def test_completed_callback_requires_delivery_attempt_and_terminal_payload(self):
        callback = self.schemas["WebhookCompletedCallbackV2"]
        payload = self.schemas["WebhookCompletedPayloadV2"]

        self.assertEqual(
            callback["required"],
            ["eventType", "deliveryId", "attemptNo", "payload"],
        )
        self.assertEqual(callback["properties"]["eventType"]["const"], "RENDER.COMPLETED")
        self.assertEqual(callback["properties"]["attemptNo"]["minimum"], 1)
        self.assertEqual(
            payload["required"],
            ["jobId", "snapshotId", "status", "resultUrl"],
        )
        self.assertEqual(payload["properties"]["status"]["const"], "COMPLETED")

    def test_failed_callback_requires_terminal_error_payload(self):
        callback = self.schemas["WebhookFailedCallbackV2"]
        payload = self.schemas["WebhookFailedPayloadV2"]

        self.assertEqual(callback["properties"]["eventType"]["const"], "RENDER.FAILED")
        self.assertEqual(
            payload["required"],
            ["jobId", "snapshotId", "status", "error"],
        )
        self.assertEqual(payload["properties"]["status"]["const"], "FAILED")
        self.assertEqual(
            payload["properties"]["error"]["$ref"],
            "#/components/schemas/ErrorObjectV2",
        )


if __name__ == "__main__":
    unittest.main()
