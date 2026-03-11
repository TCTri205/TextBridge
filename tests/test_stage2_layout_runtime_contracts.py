import importlib.util
import json
import pathlib
import subprocess
import sys
import unittest


ROOT = pathlib.Path(__file__).resolve().parents[1]
PARSE_MAIN_PATH = (
    ROOT / "services" / "worker-parse" / "src" / "textbridge_worker_parse" / "main.py"
)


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


class Stage2LayoutRuntimeContractTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.parse_module = load_module(PARSE_MAIN_PATH, "test_stage2_layout_parse_worker")

    def test_parse_worker_resolves_ui_layout_deterministically(self):
        result = self.parse_module.resolve_stage2_layout(
            [
                {
                    "id": "block_002",
                    "page": 0,
                    "blockType": "TEXT",
                    "boundingBox": {"x": 110, "y": 12, "w": 90, "h": 40},
                    "angle": 0,
                },
                {
                    "id": "block_001",
                    "page": 0,
                    "blockType": "TEXT",
                    "boundingBox": {"x": 10, "y": 10, "w": 90, "h": 40},
                    "angle": 0,
                },
                {
                    "id": "block_004",
                    "page": 0,
                    "blockType": "TEXT",
                    "boundingBox": {"x": 100, "y": 60, "w": 80, "h": 40},
                    "angle": 0,
                },
                {
                    "id": "block_003",
                    "page": 0,
                    "blockType": "TEXT",
                    "boundingBox": {"x": 10, "y": 58, "w": 80, "h": 40},
                    "angle": 0,
                },
            ],
            domain="UI",
        )

        self.assertEqual(result.layout_policy_version, "layout-stage2-v1")
        self.assertEqual(result.reading_order_source, "heuristic")
        self.assertEqual(
            result.ordered_block_ids,
            ("block_001", "block_002", "block_003", "block_004"),
        )
        self.assertEqual(result.lines[0].block_ids, ("block_001", "block_002"))
        self.assertEqual(len(result.paragraphs), 1)

    def test_parse_worker_prefers_manga_extraction_order_at_confidence_threshold(self):
        result = self.parse_module.resolve_stage2_layout(
            [
                {
                    "id": "block_a",
                    "page": 0,
                    "blockType": "TEXT",
                    "boundingBox": {"x": 300, "y": 10, "w": 80, "h": 40},
                    "angle": 0,
                    "readingOrder": 30,
                },
                {
                    "id": "block_b",
                    "page": 0,
                    "blockType": "TEXT",
                    "boundingBox": {"x": 20, "y": 10, "w": 80, "h": 40},
                    "angle": 0,
                    "readingOrder": 10,
                },
            ],
            domain="MANGA",
            reading_order_confidence=0.70,
        )

        self.assertEqual(result.reading_order_source, "extraction")
        self.assertEqual(result.ordered_block_ids, ("block_b", "block_a"))

    def test_contract_snapshot_normalizes_and_validates_stage2_payload(self):
        payload = run_node(
            """
import { STAGE2_LAYOUT_POLICY_VERSION, createStage2LayoutSnapshot } from "./packages/contracts/src/index.ts";

const snapshot = createStage2LayoutSnapshot({
  domain: " ui ",
  layoutPolicyVersion: STAGE2_LAYOUT_POLICY_VERSION,
  readingOrderSource: "heuristic",
  readingOrderConfidence: null,
  heightMedian: 40,
  orderedBlockIds: [" block_001 ", "block_002"],
  lines: [
    {
      lineId: " line-001 ",
      page: 0,
      blockIds: [" block_001 ", "block_002"],
      top: 10,
      bottom: 50,
      left: 10,
      right: 200,
      engineReadingOrder: null,
    },
  ],
  paragraphs: [
    {
      paragraphId: " paragraph-001 ",
      page: 0,
      lineIds: [" line-001 "],
      blockIds: ["block_001", "block_002"],
    },
  ],
});

console.log(JSON.stringify(snapshot));
""".strip()
        )

        self.assertEqual(payload["domain"], "UI")
        self.assertEqual(payload["orderedBlockIds"], ["block_001", "block_002"])
        self.assertEqual(payload["lines"][0]["lineId"], "line-001")
        self.assertEqual(payload["paragraphs"][0]["paragraphId"], "paragraph-001")

    def test_contract_snapshot_rejects_invalid_policy_version(self):
        payload = run_node(
            """
import { createStage2LayoutSnapshot } from "./packages/contracts/src/index.ts";

try {
  createStage2LayoutSnapshot({
    domain: "UI",
    layoutPolicyVersion: "layout-stage2-v0",
    readingOrderSource: "heuristic",
    readingOrderConfidence: null,
    heightMedian: 40,
    orderedBlockIds: ["block_001"],
    lines: [],
    paragraphs: [],
  });
  console.log(JSON.stringify({ ok: true }));
} catch (error) {
  console.log(JSON.stringify({ ok: false, message: error instanceof Error ? error.message : String(error) }));
}
""".strip()
        )

        self.assertFalse(payload["ok"])
        self.assertIn("layout-stage2-v1", payload["message"])


if __name__ == "__main__":
    unittest.main()
