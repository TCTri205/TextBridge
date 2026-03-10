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


class LayoutStage2InvariantTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.module = load_module(
            "layout_stage2_invariants",
            ROOT / "scripts" / "layout_stage2_invariants.py",
        )

    def make_ui_blocks(self):
        return [
            {
                "id": "block_002",
                "page": 0,
                "blockType": "TEXT",
                "boundingBox": {"x": 110, "y": 12, "w": 90, "h": 40},
                "angle": 0,
                "originalText": "world",
            },
            {
                "id": "block_001",
                "page": 0,
                "blockType": "TEXT",
                "boundingBox": {"x": 10, "y": 10, "w": 90, "h": 40},
                "angle": 0,
                "originalText": "hello",
            },
            {
                "id": "block_004",
                "page": 0,
                "blockType": "TEXT",
                "boundingBox": {"x": 100, "y": 60, "w": 80, "h": 40},
                "angle": 0,
                "originalText": "line two b",
            },
            {
                "id": "block_003",
                "page": 0,
                "blockType": "TEXT",
                "boundingBox": {"x": 10, "y": 58, "w": 80, "h": 40},
                "angle": 0,
                "originalText": "line two a",
            },
        ]

    def make_manga_blocks(self):
        return [
            {
                "id": "block_a",
                "page": 0,
                "blockType": "TEXT",
                "boundingBox": {"x": 300, "y": 10, "w": 80, "h": 40},
                "angle": 0,
                "readingOrder": 30,
                "originalText": "A",
            },
            {
                "id": "block_b",
                "page": 0,
                "blockType": "TEXT",
                "boundingBox": {"x": 20, "y": 10, "w": 80, "h": 40},
                "angle": 0,
                "readingOrder": 10,
                "originalText": "B",
            },
        ]

    def test_ui_clustering_and_paragraph_grouping_are_deterministic(self):
        result = self.module.resolve_stage2_layout(self.make_ui_blocks(), domain="UI")

        self.assertEqual(result.reading_order_source, "heuristic")
        self.assertEqual(result.ordered_block_ids, ("block_001", "block_002", "block_003", "block_004"))
        self.assertEqual(len(result.lines), 2)
        self.assertEqual(result.lines[0].block_ids, ("block_001", "block_002"))
        self.assertEqual(result.lines[1].block_ids, ("block_003", "block_004"))
        self.assertEqual(len(result.paragraphs), 1)
        self.assertEqual(
            result.paragraphs[0].block_ids,
            ("block_001", "block_002", "block_003", "block_004"),
        )

    def test_high_angle_ui_threshold_keeps_skewed_text_on_same_line(self):
        blocks = [
            {
                "id": "block_001",
                "page": 0,
                "blockType": "TEXT",
                "boundingBox": {"x": 10, "y": 10, "w": 60, "h": 40},
                "angle": 25,
                "originalText": "left",
            },
            {
                "id": "block_002",
                "page": 0,
                "blockType": "TEXT",
                "boundingBox": {"x": 90, "y": 28, "w": 60, "h": 40},
                "angle": 0,
                "originalText": "right",
            },
        ]

        result = self.module.resolve_stage2_layout(blocks, domain="UI")

        self.assertEqual(len(result.lines), 1)
        self.assertEqual(result.lines[0].block_ids, ("block_001", "block_002"))

    def test_ui_alignment_breaks_paragraph_when_left_edges_drift(self):
        blocks = [
            {
                "id": "block_001",
                "page": 0,
                "blockType": "TEXT",
                "boundingBox": {"x": 10, "y": 10, "w": 80, "h": 40},
                "angle": 0,
                "originalText": "line one",
            },
            {
                "id": "block_002",
                "page": 0,
                "blockType": "TEXT",
                "boundingBox": {"x": 70, "y": 58, "w": 80, "h": 40},
                "angle": 0,
                "originalText": "line two",
            },
        ]

        result = self.module.resolve_stage2_layout(blocks, domain="UI")

        self.assertEqual(len(result.lines), 2)
        self.assertEqual(len(result.paragraphs), 2)

    def test_ui_and_manga_use_different_line_clustering_thresholds(self):
        blocks = [
            {
                "id": "block_001",
                "page": 0,
                "blockType": "TEXT",
                "boundingBox": {"x": 10, "y": 10, "w": 80, "h": 40},
                "angle": 0,
                "originalText": "upper",
            },
            {
                "id": "block_002",
                "page": 0,
                "blockType": "TEXT",
                "boundingBox": {"x": 110, "y": 25, "w": 80, "h": 40},
                "angle": 0,
                "originalText": "boundary",
            },
        ]

        ui_result = self.module.resolve_stage2_layout(blocks, domain="UI")
        manga_result = self.module.resolve_stage2_layout(blocks, domain="MANGA")

        self.assertEqual(len(ui_result.lines), 2)
        self.assertEqual(ui_result.ordered_block_ids, ("block_001", "block_002"))
        self.assertEqual(len(manga_result.lines), 1)
        self.assertEqual(manga_result.lines[0].block_ids, ("block_002", "block_001"))

    def test_manga_uses_extraction_order_when_confidence_is_high_enough(self):
        result = self.module.resolve_stage2_layout(
            self.make_manga_blocks(),
            domain="MANGA",
            reading_order_confidence=0.70,
        )

        self.assertEqual(result.reading_order_source, "extraction")
        self.assertEqual(result.ordered_block_ids, ("block_b", "block_a"))

    def test_manga_falls_back_to_heuristic_when_confidence_is_low(self):
        result = self.module.resolve_stage2_layout(
            self.make_manga_blocks(),
            domain="MANGA",
            reading_order_confidence=0.69,
        )

        self.assertEqual(result.reading_order_source, "heuristic")
        self.assertEqual(result.ordered_block_ids, ("block_a", "block_b"))

    def test_manga_falls_back_to_heuristic_when_engine_order_ties(self):
        blocks = [
            {
                "id": "block_a",
                "page": 0,
                "blockType": "TEXT",
                "boundingBox": {"x": 300, "y": 10, "w": 80, "h": 40},
                "angle": 0,
                "readingOrder": 10,
                "originalText": "A",
            },
            {
                "id": "block_b",
                "page": 0,
                "blockType": "TEXT",
                "boundingBox": {"x": 20, "y": 80, "w": 80, "h": 40},
                "angle": 0,
                "readingOrder": 10,
                "originalText": "B",
            },
        ]

        result = self.module.resolve_stage2_layout(
            blocks,
            domain="MANGA",
            reading_order_confidence=0.95,
        )

        self.assertEqual(result.reading_order_source, "heuristic")
        self.assertEqual(result.ordered_block_ids, ("block_a", "block_b"))

    def test_heuristic_sort_uses_block_id_as_final_tie_break(self):
        blocks = [
            {
                "id": "block_010",
                "page": 0,
                "blockType": "TEXT",
                "boundingBox": {"x": 10, "y": 10, "w": 80, "h": 40},
                "angle": 0,
                "originalText": "late id",
            },
            {
                "id": "block_002",
                "page": 0,
                "blockType": "TEXT",
                "boundingBox": {"x": 10, "y": 10, "w": 80, "h": 40},
                "angle": 0,
                "originalText": "early id",
            },
        ]

        result = self.module.resolve_stage2_layout(blocks, domain="UI")

        self.assertEqual(result.reading_order_source, "heuristic")
        self.assertEqual(result.ordered_block_ids, ("block_002", "block_010"))

    def test_same_input_replays_identically(self):
        blocks = self.make_ui_blocks()

        first = self.module.resolve_stage2_layout(copy.deepcopy(blocks), domain="UI")
        second = self.module.resolve_stage2_layout(copy.deepcopy(blocks), domain="UI")

        self.assertEqual(first.to_payload(), second.to_payload())

    def test_payload_includes_policy_metadata_and_preserves_page_boundaries(self):
        blocks = [
            {
                "id": "block_001",
                "page": 0,
                "blockType": "TEXT",
                "boundingBox": {"x": 10, "y": 10, "w": 80, "h": 40},
                "angle": 0,
                "originalText": "page zero",
            },
            {
                "id": "block_002",
                "page": 1,
                "blockType": "TEXT",
                "boundingBox": {"x": 20, "y": 12, "w": 80, "h": 40},
                "angle": 0,
                "originalText": "page one",
            },
        ]

        payload = self.module.resolve_stage2_layout(blocks, domain="UI").to_payload()

        self.assertEqual(payload["layoutPolicyVersion"], "layout-stage2-v1")
        self.assertEqual(payload["orderedBlockIds"], ["block_001", "block_002"])
        self.assertEqual([line["page"] for line in payload["lines"]], [0, 1])
        self.assertEqual([paragraph["page"] for paragraph in payload["paragraphs"]], [0, 1])

    def test_page_and_reading_order_booleans_are_rejected(self):
        invalid_page = [
            {
                "id": "block_001",
                "page": True,
                "blockType": "TEXT",
                "boundingBox": {"x": 10, "y": 10, "w": 80, "h": 40},
                "angle": 0,
            }
        ]
        invalid_reading_order = [
            {
                "id": "block_001",
                "page": 0,
                "blockType": "TEXT",
                "boundingBox": {"x": 10, "y": 10, "w": 80, "h": 40},
                "angle": 0,
                "readingOrder": False,
            }
        ]

        with self.assertRaisesRegex(self.module.Stage2LayoutInvariantError, "page"):
            self.module.resolve_stage2_layout(invalid_page, domain="UI")
        with self.assertRaisesRegex(self.module.Stage2LayoutInvariantError, "readingOrder"):
            self.module.resolve_stage2_layout(invalid_reading_order, domain="MANGA")

    def test_numeric_booleans_in_bounding_box_are_rejected(self):
        invalid_blocks = [
            {
                "id": "block_001",
                "page": 0,
                "blockType": "TEXT",
                "boundingBox": {"x": True, "y": 10, "w": 80, "h": 40},
                "angle": 0,
            }
        ]

        with self.assertRaisesRegex(
            self.module.Stage2LayoutInvariantError,
            "boundingBox.x",
        ):
            self.module.resolve_stage2_layout(invalid_blocks, domain="UI")

    def test_reading_order_confidence_must_be_probability(self):
        for invalid_confidence in (True, -0.1, 1.1):
            with self.subTest(invalid_confidence=invalid_confidence):
                with self.assertRaisesRegex(
                    self.module.Stage2LayoutInvariantError,
                    "reading_order_confidence",
                ):
                    self.module.resolve_stage2_layout(
                        self.make_manga_blocks(),
                        domain="MANGA",
                        reading_order_confidence=invalid_confidence,
                    )


if __name__ == "__main__":
    unittest.main()
