import importlib.util
import pathlib
import sys
import unittest
from datetime import datetime, timezone


ROOT = pathlib.Path(__file__).resolve().parents[1]


def load_module(module_name: str, file_path: pathlib.Path):
    spec = importlib.util.spec_from_file_location(module_name, file_path)
    if spec is None or spec.loader is None:
        raise RuntimeError(f"Unable to load module from {file_path}")
    module = importlib.util.module_from_spec(spec)
    sys.modules[module_name] = module
    spec.loader.exec_module(module)
    return module


class CompatibilityHeaderInvariantTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.module = load_module(
            "compatibility_header_invariants",
            ROOT / "scripts" / "compatibility_header_invariants.py",
        )

    def test_success_flow_emits_backward_safe_header_for_v2_route(self):
        gateway = self.module.InMemoryCompatibilityGateway()

        response = gateway.build_response(
            endpoint="/v2/render",
            status_code=202,
            payload={"data": {"jobId": "job-1", "status": "PENDING"}},
        )

        self.assertEqual(response.headers["X-TextBridge-Compatibility"], "backward-safe")
        self.assertNotIn("Deprecation", response.headers)
        self.assertNotIn("Sunset", response.headers)

    def test_error_flow_also_emits_backward_safe_header(self):
        gateway = self.module.InMemoryCompatibilityGateway()

        response = gateway.build_response(
            endpoint="/v2/jobs/job-1",
            status_code=429,
            payload={
                "error": {
                    "code": "ERROR_RATE_LIMIT_EXCEEDED",
                    "details": {"retryAfterSeconds": 15},
                }
            },
        )

        self.assertEqual(response.headers["X-TextBridge-Compatibility"], "backward-safe")
        self.assertNotIn("Deprecation", response.headers)

    def test_deprecated_route_emits_standard_deprecation_headers_on_success(self):
        gateway = self.module.InMemoryCompatibilityGateway()
        gateway.set_deprecation_plan(
            "/v2/documents/parse",
            deprecation_at=datetime(2026, 5, 9, 0, 0, tzinfo=timezone.utc),
            sunset_at=datetime(2026, 6, 8, 0, 0, tzinfo=timezone.utc),
            documentation_url="/docs/04_API_Contracts/V2_Migration_Notes.md",
        )

        response = gateway.build_response(
            endpoint="/v2/documents/parse",
            status_code=202,
            payload={"data": {"documentId": "doc-1", "status": "PARSING"}},
        )

        self.assertEqual(response.headers["X-TextBridge-Compatibility"], "backward-safe")
        self.assertEqual(response.headers["Deprecation"], "@1778284800")
        self.assertEqual(response.headers["Sunset"], "Mon, 08 Jun 2026 00:00:00 GMT")
        self.assertEqual(
            response.headers["Link"],
            '</docs/04_API_Contracts/V2_Migration_Notes.md>; rel="deprecation"; type="text/markdown"',
        )

    def test_deprecated_route_emits_standard_deprecation_headers_on_error(self):
        gateway = self.module.InMemoryCompatibilityGateway()
        gateway.set_deprecation_plan(
            "/v2/render",
            deprecation_at=datetime(2026, 5, 9, 0, 0, tzinfo=timezone.utc),
            sunset_at=datetime(2026, 6, 8, 0, 0, tzinfo=timezone.utc),
            documentation_url="https://docs.textbridge.example.com/v2-migration",
        )

        response = gateway.build_response(
            endpoint="/v2/render",
            status_code=409,
            payload={
                "error": {
                    "code": "ERROR_RENDER_ALREADY_IN_PROGRESS",
                    "details": {"activeJobId": "job-2"},
                }
            },
        )

        self.assertEqual(response.headers["Deprecation"], "@1778284800")
        self.assertEqual(response.headers["Sunset"], "Mon, 08 Jun 2026 00:00:00 GMT")
        self.assertIn('rel="deprecation"', response.headers["Link"])
        self.assertTrue(response.headers["Link"].startswith("<https://docs.textbridge.example.com/"))

    def test_deprecation_headers_are_omitted_without_route_plan(self):
        headers = self.module.build_v2_compatibility_headers(
            endpoint="/v2/documents/upload-urls",
            status_code=200,
        )

        self.assertEqual(headers, {"X-TextBridge-Compatibility": "backward-safe"})

    def test_deprecation_plan_requires_a_real_warning_window(self):
        with self.assertRaises(self.module.CompatibilityHeaderError):
            self.module.validate_deprecation_plan(
                self.module.DeprecationPlan(
                    deprecation_at=datetime(2026, 6, 8, 0, 0, tzinfo=timezone.utc),
                    sunset_at=datetime(2026, 6, 8, 0, 0, tzinfo=timezone.utc),
                    documentation_url="/docs/04_API_Contracts/V2_Migration_Notes.md",
                )
            )

    def test_policy_rejects_non_v2_endpoints(self):
        with self.assertRaises(self.module.CompatibilityHeaderError):
            self.module.build_v2_compatibility_headers(
                endpoint="/internal/v2/extraction/provider-ingest",
                status_code=200,
            )


if __name__ == "__main__":
    unittest.main()
