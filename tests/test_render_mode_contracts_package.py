import json
import pathlib
import subprocess
import unittest


ROOT = pathlib.Path(__file__).resolve().parents[1]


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


class RenderModeContractsPackageTests(unittest.TestCase):
    def test_contract_package_exports_render_mode_helpers(self):
        payload = run_node(
            """
import {
  assertRenderSemanticParity,
  buildRenderSemanticContract,
  compareRenderSemanticContracts,
  resolveRenderExecutionProfile,
} from "./packages/contracts/src/index.ts";

const preview = resolveRenderExecutionProfile("preview");
const exportMode = resolveRenderExecutionProfile("export");
const previewContract = buildRenderSemanticContract({
  mapping_digest: "map-v1",
  fallback_decision: "solid_patch",
  warning_codes: ["WARN_COMPLEX_BG", "WARN_OVERFLOW_UNRESOLVED"],
  error_code: null,
  manifest_fingerprint: "manifest-v3",
});
const exportContract = buildRenderSemanticContract({
  mapping_digest: "map-v1",
  fallback_decision: "solid_patch",
  warning_codes: ["WARN_OVERFLOW_UNRESOLVED", "WARN_COMPLEX_BG"],
  error_code: null,
  manifest_fingerprint: "manifest-v3",
});
const parity = compareRenderSemanticContracts(previewContract, exportContract);
assertRenderSemanticParity(previewContract, exportContract);

console.log(JSON.stringify({ preview, exportMode, parity }));
""".strip()
        )

        self.assertEqual(payload["preview"]["delivery_mode"], "preview")
        self.assertEqual(payload["preview"]["optimization_goal"], "latency_first")
        self.assertTrue(payload["preview"]["allow_budget_pressure_degrade"])
        self.assertEqual(payload["exportMode"]["delivery_mode"], "export")
        self.assertEqual(payload["exportMode"]["optimization_goal"], "quality_first")
        self.assertFalse(payload["exportMode"]["allow_budget_pressure_degrade"])
        self.assertEqual(payload["parity"], {"status": "match", "mismatch_fields": []})


if __name__ == "__main__":
    unittest.main()
