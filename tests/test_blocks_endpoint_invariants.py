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


class BlocksEndpointInvariantTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.module = load_module(
            "blocks_endpoint_invariants",
            ROOT / "scripts" / "blocks_endpoint_invariants.py",
        )

    def make_blocks(self):
        Block = self.module.CanonicalBlock
        return [
            Block(
                block_id="block-figure",
                page=1,
                block_type="FIGURE",
                polygon=[[0, 0], [10, 0], [10, 10], [0, 10]],
                bounding_box={"x": 0, "y": 0, "w": 10, "h": 10},
                original_text="Figure caption",
                reading_order=2,
            ),
            Block(
                block_id="block-text-1",
                page=0,
                block_type="TEXT",
                polygon=[[10, 10], [100, 10], [100, 50], [10, 50]],
                bounding_box={"x": 10, "y": 10, "w": 90, "h": 40},
                original_text="Hello",
                reading_order=2,
            ),
            Block(
                block_id="block-text-0",
                page=0,
                block_type="TEXT",
                polygon=[[0, 0], [8, 0], [8, 8], [0, 8]],
                bounding_box={"x": 0, "y": 0, "w": 8, "h": 8},
                original_text="Intro",
                reading_order=1,
            ),
            Block(
                block_id="block-table",
                page=2,
                block_type="TABLE",
                polygon=[[0, 0], [10, 0], [10, 10], [0, 10]],
                bounding_box={"x": 0, "y": 0, "w": 10, "h": 10},
                original_text="Row 1",
            ),
        ]

    def make_text_anchor(self, block_id: str):
        return self.module.LayoutAnchor(anchor_id=block_id, block_id=block_id)

    def test_build_blocks_envelope_returns_window_metadata(self):
        envelope = self.module.build_blocks_envelope(
            document_id="doc-1",
            blocks=self.make_blocks(),
            anchors=[
                self.make_text_anchor("block-text-0"),
                self.make_text_anchor("block-text-1"),
            ],
            request_id="req-1",
            page_start=0,
            page_end=2,
            page_size=2,
            timestamp="2026-03-09T10:00:00+00:00",
        )

        self.assertEqual(envelope["meta"]["requestId"], "req-1")
        self.assertEqual(envelope["data"]["totalPages"], 3)
        self.assertEqual(envelope["data"]["loadedPageRange"], {"from": 0, "to": 1})
        self.assertEqual(
            [block["id"] for block in envelope["data"]["blocks"]],
            ["block-text-0", "block-text-1", "block-figure"],
        )
        for block in envelope["data"]["blocks"]:
            self.assertNotIn("editable", block)
            self.assertNotIn("readOnly", block)

    def test_page_size_without_explicit_range_returns_first_page_window(self):
        filtered, total_pages, loaded_page_range = self.module.filter_blocks_window(
            self.make_blocks(),
            page_size=1,
        )

        self.assertEqual(total_pages, 3)
        self.assertEqual(loaded_page_range, {"from": 0, "to": 0})
        self.assertEqual(
            [block.block_id for block in filtered],
            ["block-text-0", "block-text-1"],
        )

    def test_non_text_anchor_is_rejected(self):
        with self.assertRaises(self.module.BlocksEndpointInvariantError):
            self.module.assert_text_only_anchor_editability(
                self.make_blocks(),
                [self.make_text_anchor("block-figure")],
            )

    def test_unknown_anchor_target_is_rejected(self):
        with self.assertRaises(self.module.BlocksEndpointInvariantError):
            self.module.assert_text_only_anchor_editability(
                self.make_blocks(),
                [self.make_text_anchor("missing-block")],
            )

    def test_page_end_before_page_start_is_rejected(self):
        with self.assertRaises(self.module.BlocksEndpointInvariantError):
            self.module.filter_blocks_window(
                self.make_blocks(),
                page_start=2,
                page_end=1,
            )

    def test_page_size_over_contract_cap_is_rejected(self):
        with self.assertRaises(self.module.BlocksEndpointInvariantError):
            self.module.filter_blocks_window(self.make_blocks(), page_size=501)

    def test_payload_shape_rejects_explicit_editable_field(self):
        with self.assertRaises(self.module.BlocksEndpointInvariantError):
            self.module.assert_blocks_payload_contract_shape(
                {
                    "documentId": "doc-2",
                    "blocks": [
                        {
                            "id": "block-1",
                            "page": 0,
                            "blockType": "TEXT",
                            "polygon": [[0, 0], [1, 0], [1, 1], [0, 1]],
                            "boundingBox": {"x": 0, "y": 0, "w": 1, "h": 1},
                            "originalText": "Hello",
                            "editable": True,
                        }
                    ],
                }
            )

    def test_anchor_id_must_match_block_id(self):
        with self.assertRaises(self.module.BlocksEndpointInvariantError):
            self.module.assert_text_only_anchor_editability(
                self.make_blocks(),
                [self.module.LayoutAnchor(anchor_id="anchor-1", block_id="block-text-0")],
            )


if __name__ == "__main__":
    unittest.main()

