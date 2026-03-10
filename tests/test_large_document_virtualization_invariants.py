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


class LargeDocumentVirtualizationInvariantTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.module = load_module(
            "large_document_virtualization_invariants",
            ROOT / "scripts" / "large_document_virtualization_invariants.py",
        )

    def test_window_request_prefetches_neighbor_pages_in_standard_mode(self):
        window = self.module.derive_blocks_window_request(current_page=8, total_pages=24)

        self.assertEqual(window.page_start, 7)
        self.assertEqual(window.page_end, 9)
        self.assertEqual(
            self.module.derive_loaded_page_range(current_page=8, total_pages=24),
            {"from": 7, "to": 9},
        )

    def test_degraded_mode_collapses_prefetch_to_viewport_page(self):
        mode = self.module.derive_large_document_mode(text_block_count=3600)
        behavior = self.module.derive_prefetch_behavior(mode=mode, is_background=False)
        loaded_range = self.module.derive_loaded_page_range(
            current_page=8,
            total_pages=24,
            prefetch_radius=0,
        )

        self.assertEqual(mode, "degraded")
        self.assertEqual(behavior, "viewport_only")
        self.assertEqual(loaded_range, {"from": 8, "to": 8})

    def test_background_mode_uses_viewport_only_prefetch_without_degraded_threshold(self):
        mode = self.module.derive_large_document_mode(text_block_count=1800)
        behavior = self.module.derive_prefetch_behavior(mode=mode, is_background=True)

        self.assertEqual(mode, "standard")
        self.assertEqual(behavior, "viewport_only")

    def test_window_request_clamps_at_document_edges(self):
        window = self.module.derive_blocks_window_request(current_page=0, total_pages=2)
        tail_window = self.module.derive_blocks_window_request(current_page=5, total_pages=2)

        self.assertEqual(window.page_start, 0)
        self.assertEqual(window.page_end, 1)
        self.assertEqual(tail_window.page_start, 0)
        self.assertEqual(tail_window.page_end, 1)

    def test_negative_inputs_are_rejected(self):
        with self.assertRaises(self.module.LargeDocumentVirtualizationError):
            self.module.derive_blocks_window_request(current_page=-1, total_pages=24)

        with self.assertRaises(self.module.LargeDocumentVirtualizationError):
            self.module.derive_large_document_mode(text_block_count=-1)


if __name__ == "__main__":
    unittest.main()
