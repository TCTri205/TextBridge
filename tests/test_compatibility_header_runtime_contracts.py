import json
import pathlib
import subprocess
import unittest


ROOT = pathlib.Path(__file__).resolve().parents[1]
API_MAIN_PATH = ROOT / "apps" / "api" / "src" / "main.ts"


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


class CompatibilityHeaderRuntimeContractTests(unittest.TestCase):
    def test_contract_builder_emits_compatibility_and_deprecation_headers(self):
        payload = run_node(
            """
import {
  buildV2CompatibilityHeaders,
  formatDeprecationHeader,
  formatSunsetHeader,
} from "./packages/contracts/src/index.ts";

const deprecationAt = new Date("2026-05-09T00:00:00.000Z");
const sunsetAt = new Date("2026-06-08T00:00:00.000Z");
const success = buildV2CompatibilityHeaders({
  endpoint: "/v2/render",
  status_code: 202,
});
const deprecated = buildV2CompatibilityHeaders({
  endpoint: "/v2/documents/parse",
  status_code: 409,
  deprecation_plan: {
    deprecation_at: deprecationAt,
    sunset_at: sunsetAt,
    documentation_url: "/docs/04_API_Contracts/V2_Migration_Notes.md",
  },
});

console.log(JSON.stringify({
  success,
  deprecated,
  deprecationHeader: formatDeprecationHeader(deprecationAt),
  sunsetHeader: formatSunsetHeader(sunsetAt),
}));
""".strip()
        )

        self.assertEqual(
            payload["success"],
            {"X-TextBridge-Compatibility": "backward-safe"},
        )
        self.assertEqual(payload["deprecated"]["X-TextBridge-Compatibility"], "backward-safe")
        self.assertEqual(payload["deprecated"]["Deprecation"], payload["deprecationHeader"])
        self.assertEqual(payload["deprecated"]["Sunset"], payload["sunsetHeader"])
        self.assertEqual(
            payload["deprecated"]["Link"],
            '</docs/04_API_Contracts/V2_Migration_Notes.md>; rel="deprecation"; type="text/markdown"',
        )

    def test_contract_builder_rejects_invalid_warning_window_and_non_v2_route(self):
        payload = run_node(
            """
import { buildV2CompatibilityHeaders, validateDeprecationPlan } from "./packages/contracts/src/index.ts";

const failures = [];
try {
  validateDeprecationPlan({
    deprecation_at: new Date("2026-06-08T00:00:00.000Z"),
    sunset_at: new Date("2026-06-08T00:00:00.000Z"),
    documentation_url: "/docs/04_API_Contracts/V2_Migration_Notes.md",
  });
} catch (error) {
  failures.push(error instanceof Error ? error.message : String(error));
}

try {
  buildV2CompatibilityHeaders({
    endpoint: "/internal/v2/extraction/provider-ingest",
    status_code: 200,
  });
} catch (error) {
  failures.push(error instanceof Error ? error.message : String(error));
}

console.log(JSON.stringify({ failures }));
""".strip()
        )

        self.assertEqual(len(payload["failures"]), 2)
        self.assertIn("warning window", payload["failures"][0])
        self.assertIn("public `/v2/` endpoints", payload["failures"][1])

    def test_api_runtime_seam_is_exposed_in_bootstrap_source(self):
        api_text = API_MAIN_PATH.read_text(encoding="utf-8")

        self.assertIn("buildV2CompatibilityHeaders", api_text)
        self.assertIn("validateDeprecationPlan", api_text)
        self.assertIn("type DeprecationPlan", api_text)
        self.assertIn("export interface CompatibilityHeaderGateway", api_text)
        self.assertIn("setDeprecationPlan(endpoint: string, plan: DeprecationPlan)", api_text)
        self.assertIn("export function createCompatibilityHeaderGateway()", api_text)
        self.assertIn("deprecationPlans = new Map<string, DeprecationPlan>()", api_text)
        self.assertIn("compatibilityHeaders: createCompatibilityHeaderGateway()", api_text)


if __name__ == "__main__":
    unittest.main()
