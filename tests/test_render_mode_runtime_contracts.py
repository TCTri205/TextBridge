import importlib.util
import pathlib
import sys
import unittest


ROOT = pathlib.Path(__file__).resolve().parents[1]
MODULE_PATH = ROOT / "services" / "worker-render" / "src" / "textbridge_worker_render" / "main.py"


def load_module(module_name: str, file_path: pathlib.Path):
    spec = importlib.util.spec_from_file_location(module_name, file_path)
    if spec is None or spec.loader is None:
        raise RuntimeError(f"Unable to load module from {file_path}")
    module = importlib.util.module_from_spec(spec)
    sys.modules[module_name] = module
    spec.loader.exec_module(module)
    return module


class RenderModeRuntimeContractTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.module = load_module("worker_render_main", MODULE_PATH)

    def test_preview_and_export_profiles_are_canonical(self):
        preview = self.module.resolve_render_execution_profile("preview")
        export = self.module.resolve_render_execution_profile("export")

        self.assertEqual(preview.delivery_mode, "preview")
        self.assertEqual(preview.quality_mode, "balanced")
        self.assertEqual(preview.artifact_type, "stage4-preview")
        self.assertEqual(preview.optimization_goal, "latency_first")
        self.assertTrue(preview.allow_budget_pressure_degrade)

        self.assertEqual(export.delivery_mode, "export")
        self.assertEqual(export.quality_mode, "high")
        self.assertEqual(export.artifact_type, "stage4-render")
        self.assertEqual(export.optimization_goal, "quality_first")
        self.assertFalse(export.allow_budget_pressure_degrade)

    def test_semantic_parity_normalizes_warning_order(self):
        preview = self.module.build_render_semantic_contract(
            mapping_digest="map-v1",
            fallback_decision="solid_patch",
            warning_codes=("WARN_COMPLEX_BG", "WARN_OVERFLOW_UNRESOLVED"),
            error_code=None,
            manifest_fingerprint="manifest-v3",
        )
        export = self.module.build_render_semantic_contract(
            mapping_digest="map-v1",
            fallback_decision="solid_patch",
            warning_codes=("WARN_OVERFLOW_UNRESOLVED", "WARN_COMPLEX_BG"),
            error_code=None,
            manifest_fingerprint="manifest-v3",
        )

        parity = self.module.compare_render_semantic_contracts(preview, export)

        self.assertEqual(parity.status, "match")
        self.assertEqual(parity.mismatch_fields, ())
        self.module.assert_render_semantic_parity(preview, export)


if __name__ == "__main__":
    unittest.main()
