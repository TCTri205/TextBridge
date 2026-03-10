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


class Stage4FitPolicyInvariantTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.module = load_module(
            "stage4_fit_policy_invariants",
            ROOT / "scripts" / "stage4_fit_policy_invariants.py",
        )

    def make_manifest(self):
        return {
            "provider": "external-ocr",
            "providerModelVersion": "ocr-2026-03",
            "providerPayloadVersion": "2026-03-01",
            "adapterVersion": "adapter-v1",
            "layoutPolicyVersion": "layout-v2",
            "inpaintPolicyVersion": "inpaint-v1",
            "renderPolicyVersion": "render-stage4-v1",
            "algoVersion": "algo-stage4-fit-v1",
            "domainProfile": "UI",
            "runtimeFingerprint": "linux-x86_64:cpu-8gb:libhash-123",
        }

    def test_wrap_path_preserves_warning_error_split(self):
        decision = self.module.evaluate_fit_policy(
            text_length_chars=18,
            original_chars_per_line=6,
            wrapped_chars_per_line=10,
            max_lines=2,
        )

        self.assertEqual(decision.status, "completed")
        self.assertEqual(decision.selected_step, "wrap")
        self.assertIsNone(decision.warning_code)
        self.assertIsNone(decision.error_code)
        self.assertEqual(
            [attempt.step for attempt in decision.attempts],
            ["preserve", "wrap"],
        )

    def test_shrink_path_runs_after_wrap_within_policy_envelope(self):
        decision = self.module.evaluate_fit_policy(
            text_length_chars=28,
            original_chars_per_line=6,
            wrapped_chars_per_line=10,
            max_lines=2,
            min_font_scale=0.7,
            shrink_step=0.1,
        )

        self.assertEqual(decision.status, "completed")
        self.assertEqual(decision.selected_step, "shrink")
        self.assertEqual(decision.selected_font_scale, 0.7)
        self.assertEqual(
            [attempt.font_scale for attempt in decision.attempts if attempt.step == "shrink"],
            [0.9, 0.8, 0.7],
        )

    def test_unresolved_overflow_can_complete_with_warning(self):
        decision = self.module.evaluate_fit_policy(
            text_length_chars=40,
            original_chars_per_line=6,
            wrapped_chars_per_line=10,
            max_lines=2,
            min_font_scale=0.7,
            shrink_step=0.1,
            allow_completion_with_overflow=True,
        )

        self.assertEqual(decision.status, "completed_with_warning")
        self.assertEqual(decision.terminal_state, "COMPLETED")
        self.assertEqual(decision.warning_code, "WARN_OVERFLOW_UNRESOLVED")
        self.assertIsNone(decision.error_code)

    def test_hard_overflow_returns_terminal_error(self):
        decision = self.module.evaluate_fit_policy(
            text_length_chars=40,
            original_chars_per_line=6,
            wrapped_chars_per_line=10,
            max_lines=2,
            min_font_scale=0.7,
            shrink_step=0.1,
            allow_completion_with_overflow=False,
        )

        self.assertEqual(decision.status, "failed")
        self.assertEqual(decision.terminal_state, "FAILED")
        self.assertEqual(decision.error_code, "ERROR_RENDER_OVERFLOW")
        self.assertIsNone(decision.warning_code)

    def test_same_input_produces_stable_semantic_payload(self):
        kwargs = {
            "text_length_chars": 28,
            "original_chars_per_line": 6,
            "wrapped_chars_per_line": 10,
            "max_lines": 2,
            "min_font_scale": 0.7,
            "shrink_step": 0.1,
        }

        first = self.module.evaluate_fit_policy(**kwargs).to_payload()
        second = self.module.evaluate_fit_policy(**kwargs).to_payload()

        self.assertEqual(first, second)
        self.assertEqual(first["renderPolicyVersion"], "render-stage4-v1")
        self.assertEqual(first["algoVersion"], "algo-stage4-fit-v1")

    def test_manifest_audit_requires_all_fields(self):
        manifest = self.make_manifest()
        del manifest["runtimeFingerprint"]

        with self.assertRaisesRegex(
            self.module.Stage4FitPolicyInvariantError,
            "runtimeFingerprint must be a string",
        ):
            self.module.validate_deterministic_manifest(manifest)

    def test_manifest_audit_accepts_complete_payload(self):
        manifest = self.make_manifest()
        normalized = self.module.validate_deterministic_manifest(manifest)

        self.assertEqual(normalized["renderPolicyVersion"], "render-stage4-v1")
        self.assertEqual(normalized["algoVersion"], "algo-stage4-fit-v1")


if __name__ == "__main__":
    unittest.main()
