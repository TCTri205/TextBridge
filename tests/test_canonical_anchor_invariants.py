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


class CanonicalAnchorInvariantTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.module = load_module(
            "canonical_anchor_invariants",
            ROOT / "services" / "worker-parse" / "src" / "textbridge_worker_parse" / "anchor_invariants.py",
        )

    def make_blocks(self):
        return [
            {
                "id": "block_010",
                "blockType": "TEXT",
                "originalText": " Xin chao\r\nthế   giới ",
            },
            {
                "id": "block_002",
                "blockType": "TEXT",
                "originalText": "Cafe\u0301\t世界",
            },
            {
                "id": "figure_001",
                "blockType": "FIGURE",
                "originalText": "ignored",
            },
        ]

    def test_build_canonical_markdown_normalizes_text_and_sorts_by_block_id(self):
        markdown = self.module.build_canonical_markdown(self.make_blocks())

        self.assertEqual(
            markdown,
            "[Café 世界]{#block_002}\n[Xin chao thế giới]{#block_010}",
        )

    def test_validate_anchor_mapping_accepts_exact_one_to_one_mapping(self):
        blocks = self.make_blocks()
        markdown = "[Café 世界]{#block_002}\n[Xin chao thế giới]{#block_010}"

        report = self.module.validate_anchor_mapping(blocks, markdown)

        self.assertTrue(report.ok)
        self.assertIsNone(report.code)
        self.assertEqual(report.missing_anchors, ())
        self.assertEqual(report.duplicate_anchors, ())
        self.assertEqual(report.orphan_anchors, ())
        self.assertEqual(
            [anchor.block_id for anchor in report.anchors],
            ["block_002", "block_010"],
        )

    def test_validator_report_orders_missing_duplicate_and_orphan_by_block_id(self):
        blocks = self.make_blocks()
        markdown = "\n".join(
            [
                "[Xin chao thế giới]{#block_010}",
                "[duplicate early]{#block_002}",
                "[duplicate late]{#block_002}",
                "[orphan z]{#block_999}",
                "[orphan a]{#block_111}",
            ]
        )

        report = self.module.validate_anchor_mapping(blocks, markdown)

        self.assertFalse(report.ok)
        self.assertEqual(report.code, self.module.ERROR_MAPPING_FAILED)
        self.assertEqual(report.missing_anchors, ())
        self.assertEqual(report.duplicate_anchors, ("block_002",))
        self.assertEqual(report.orphan_anchors, ("block_111", "block_999"))

    def test_validator_marks_missing_anchors_using_block_id_order(self):
        blocks = [
            {"id": "block_010", "blockType": "TEXT", "originalText": "ten"},
            {"id": "block_002", "blockType": "TEXT", "originalText": "two"},
            {"id": "block_111", "blockType": "TEXT", "originalText": "one one one"},
        ]

        report = self.module.validate_anchor_mapping(
            blocks,
            "[two]{#block_002}",
        )

        self.assertEqual(report.missing_anchors, ("block_010", "block_111"))

    def test_validator_report_is_stable_across_reordered_inputs_and_runs(self):
        blocks = [
            {"id": "block_111", "blockType": "TEXT", "originalText": "one one one"},
            {"id": "block_010", "blockType": "TEXT", "originalText": "ten"},
            {"id": "block_002", "blockType": "TEXT", "originalText": "two"},
        ]
        reversed_blocks = list(reversed(blocks))
        markdown = "\n".join(
            [
                "[orphan z]{#block_999}",
                "[two]{#block_002}",
                "[duplicate second]{#block_010}",
                "[orphan a]{#block_001}",
                "[duplicate first]{#block_010}",
            ]
        )

        first = self.module.validate_anchor_mapping(blocks, markdown)
        second = self.module.validate_anchor_mapping(reversed_blocks, markdown)
        third = self.module.validate_anchor_mapping(blocks, markdown)

        self.assertEqual(first.to_payload(), second.to_payload())
        self.assertEqual(first.to_payload(), third.to_payload())
        self.assertEqual(first.missing_anchors, ("block_111",))
        self.assertEqual(first.duplicate_anchors, ("block_010",))
        self.assertEqual(first.orphan_anchors, ("block_001", "block_999"))

    def test_normalization_accepts_utf8_bom_bytes_and_removes_zero_width_chars(self):
        normalized = self.module.normalize_anchor_text(
            b"\xef\xbb\xbfHello\xe2\x80\x8b \xe4\xb8\x96\xe7\x95\x8c"
        )

        self.assertEqual(normalized, "Hello 世界")

    def test_malformed_anchor_syntax_raises_anchor_normalization_error(self):
        with self.assertRaises(self.module.CanonicalAnchorInvariantError) as error:
            self.module.parse_canonical_anchors("[broken]{#block_001")

        self.assertEqual(
            error.exception.code,
            self.module.ERROR_ANCHOR_NORMALIZATION_FAILED,
        )

    def test_invalid_utf8_and_control_characters_are_rejected(self):
        with self.assertRaises(self.module.CanonicalAnchorInvariantError) as utf8_error:
            self.module.normalize_anchor_text(b"\xff")
        with self.assertRaises(self.module.CanonicalAnchorInvariantError) as control_error:
            self.module.normalize_anchor_text("bad\x07text")

        self.assertEqual(
            utf8_error.exception.code,
            self.module.ERROR_ANCHOR_NORMALIZATION_FAILED,
        )
        self.assertEqual(
            control_error.exception.code,
            self.module.ERROR_ANCHOR_NORMALIZATION_FAILED,
        )


if __name__ == "__main__":
    unittest.main()
