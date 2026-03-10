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


class Stage3InpaintInvariantTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.module = load_module(
            "stage3_inpaint_invariants",
            ROOT / "scripts" / "stage3_inpaint_invariants.py",
        )

    def test_adaptive_dilation_clamps_with_confidence_and_domain_adjustments(self):
        base = self.module.compute_adaptive_dilation(
            polygon_area_px=2500,
            confidence=0.95,
            stroke_hint_defined=True,
            domain="UI",
        )
        self.assertEqual(base.dilation_px, 3)
        self.assertEqual(base.roi_outer_margin_px, 6)
        self.assertEqual(base.kernel, "MORPH_ELLIPSE")

        boosted = self.module.compute_adaptive_dilation(
            polygon_area_px=10000,
            confidence=0.40,
            stroke_hint_defined=False,
            domain="MANGA",
            text_block_count_on_page=12,
        )
        self.assertEqual(boosted.dilation_px, 8)
        self.assertIn("low_confidence_or_missing_stroke_hint", boosted.reasons)
        self.assertIn("manga_high_density_bonus", boosted.reasons)

    def test_measurement_ring_uses_same_ellipse_kernel_and_outer_minus_inner_shape(self):
        mask = {(4, 4)}

        ring = self.module.build_measurement_ring(
            mask,
            width=15,
            height=15,
            dilation_px=3,
        )

        self.assertEqual(ring.kernel, "MORPH_ELLIPSE")
        self.assertEqual(ring.roi_outer_margin_px, 6)
        self.assertEqual(ring.ring_pixels, ring.outer_mask - ring.inner_mask)
        self.assertTrue(ring.ring_pixels)
        self.assertFalse(ring.ring_pixels & ring.inner_mask)
        self.assertIn((10, 4), ring.ring_pixels)
        self.assertNotIn((7, 4), ring.ring_pixels)

    def test_complexity_score_normalizes_into_unit_interval(self):
        decision = self.module.score_background_complexity(
            edge_density=1.2,
            local_variance=-5,
            color_entropy=0.5,
            measurement_ring_pixel_count=20,
        )

        self.assertEqual(decision.edge_density, 1.0)
        self.assertEqual(decision.local_variance, 0.0)
        self.assertEqual(decision.color_entropy, 0.5)
        self.assertEqual(decision.complexity, 0.6)
        self.assertFalse(decision.threshold_boundary)
        self.assertEqual(decision.policy_version, "inpaint-stage3-v1")

    def test_threshold_boundary_routes_to_more_conservative_branch(self):
        near_low = self.module.select_inpaint_fallback(0.34)
        self.assertEqual(near_low.branch, "mid")
        self.assertEqual(
            near_low.methods,
            ("INPAINT_TELEA", "INPAINT_NS", "SOLID_PATCH"),
        )
        self.assertTrue(near_low.threshold_boundary)

        near_high = self.module.select_inpaint_fallback(0.64)
        self.assertEqual(near_high.branch, "high")
        self.assertEqual(near_high.methods, ("INPAINT_NS", "SOLID_PATCH"))
        self.assertTrue(near_high.threshold_boundary)

    def test_radius_map_is_bucketed_by_dilation(self):
        self.assertEqual(
            self.module.resolve_inpaint_radius("INPAINT_TELEA", dilation_px=3),
            2,
        )
        self.assertEqual(
            self.module.resolve_inpaint_radius("INPAINT_TELEA", dilation_px=5),
            3,
        )
        self.assertEqual(
            self.module.resolve_inpaint_radius("INPAINT_TELEA", dilation_px=8),
            4,
        )
        self.assertEqual(
            self.module.resolve_inpaint_radius("INPAINT_NS", dilation_px=5),
            2,
        )
        self.assertEqual(
            self.module.resolve_inpaint_radius("INPAINT_NS", dilation_px=6),
            3,
        )

    def test_measurement_ring_requires_positive_dilation_and_pixels(self):
        with self.assertRaisesRegex(
            self.module.Stage3InpaintInvariantError,
            "dilation_px must be >= 1",
        ):
            self.module.build_measurement_ring(set(), width=10, height=10, dilation_px=0)

        with self.assertRaisesRegex(
            self.module.Stage3InpaintInvariantError,
            "measurement_ring_pixel_count must be > 0",
        ):
            self.module.score_background_complexity(
                edge_density=0.1,
                local_variance=0.2,
                color_entropy=0.3,
                measurement_ring_pixel_count=0,
            )


if __name__ == "__main__":
    unittest.main()
