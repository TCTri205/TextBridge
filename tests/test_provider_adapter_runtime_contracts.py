import copy
import importlib.util
import pathlib
import sys
import unittest


ROOT = pathlib.Path(__file__).resolve().parents[1]
PROVIDER_ADAPTER_PATH = (
    ROOT
    / "services"
    / "worker-parse"
    / "src"
    / "textbridge_worker_parse"
    / "provider_adapter.py"
)


def load_module(path: pathlib.Path, module_name: str):
    spec = importlib.util.spec_from_file_location(module_name, path)
    module = importlib.util.module_from_spec(spec)
    assert spec.loader is not None
    sys.modules[module_name] = module
    spec.loader.exec_module(module)
    return module


class ProviderAdapterRuntimeContractTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.module = load_module(PROVIDER_ADAPTER_PATH, "test_provider_adapter_runtime")

    def make_valid_payload(self):
        return {
            "provider": "external-ocr",
            "providerPayloadVersion": "2026-01-01",
            "pages": [
                {
                    "page": 1,
                    "width": 1800,
                    "height": 2400,
                    "imageFormat": "png",
                    "rotationDegrees": 0,
                },
                {
                    "page": 0,
                    "width": 3200,
                    "height": 6000,
                    "imageFormat": "jpeg",
                    "rotationDegrees": 90,
                },
            ],
            "chunks": [
                {
                    "providerChunkId": "chunk-2",
                    "grounding": {
                        "page": 1,
                        "box": {
                            "left": 0.10,
                            "top": 0.10,
                            "right": 0.40,
                            "bottom": 0.30,
                        },
                    },
                    "text": "Second page",
                },
                {
                    "providerChunkId": "chunk-1",
                    "grounding": {
                        "page": 0,
                        "box": {
                            "left": 0.10,
                            "top": 0.20,
                            "right": 0.40,
                            "bottom": 0.50,
                        },
                    },
                    "text": "Hello world",
                },
            ],
        }

    def test_invalid_payload_maps_to_canonical_error(self):
        with self.assertRaises(self.module.ProviderAdapterInvariantError) as ctx:
            self.module.normalize_provider_adapter_payload(
                {
                    "provider": "external-ocr",
                    "providerPayloadVersion": "2026-01-01",
                    "pages": "not-a-list",
                }
            )

        self.assertEqual(ctx.exception.error_code, "ERROR_PROVIDER_PAYLOAD_INVALID")
        self.assertEqual(ctx.exception.status_code, 400)
        self.assertFalse(ctx.exception.retryable)

    def test_invalid_grounding_maps_to_canonical_error(self):
        payload = self.make_valid_payload()
        payload["chunks"][0]["grounding"]["box"]["right"] = 0.05

        with self.assertRaises(self.module.ProviderAdapterInvariantError) as ctx:
            self.module.normalize_provider_adapter_payload(payload)

        self.assertEqual(ctx.exception.error_code, "ERROR_PROVIDER_GROUNDING_INVALID")
        self.assertEqual(ctx.exception.status_code, 400)
        self.assertFalse(ctx.exception.retryable)

    def test_missing_page_dimensions_maps_to_canonical_error(self):
        payload = self.make_valid_payload()
        payload["pages"][0]["width"] = 0

        with self.assertRaises(self.module.ProviderAdapterInvariantError) as ctx:
            self.module.normalize_provider_adapter_payload(payload)

        self.assertEqual(
            ctx.exception.error_code, "ERROR_PROVIDER_PAGE_DIMENSIONS_MISSING"
        )
        self.assertEqual(ctx.exception.status_code, 422)
        self.assertFalse(ctx.exception.retryable)

    def test_normalization_corrects_orientation_and_downsamples_for_8gb_profile(self):
        normalized = self.module.normalize_provider_adapter_payload(
            self.make_valid_payload()
        )

        self.assertEqual(normalized.runtime_profile, "cpu-8gb")
        self.assertEqual([page.page for page in normalized.pages], [0, 1])
        page_zero = normalized.pages[0]
        self.assertEqual(page_zero.image_format, "JPEG")
        self.assertEqual(page_zero.source_rotation_degrees, 90)
        self.assertEqual(page_zero.corrected_width, 6000)
        self.assertEqual(page_zero.corrected_height, 3200)
        self.assertEqual(page_zero.normalized_width, 4096)
        self.assertEqual(page_zero.normalized_height, 2184)
        self.assertAlmostEqual(page_zero.downsample_scale, 0.682667, places=6)

        self.assertEqual(
            [chunk.provider_chunk_id for chunk in normalized.chunks],
            ["chunk-1", "chunk-2"],
        )
        first_chunk = normalized.chunks[0]
        self.assertEqual(first_chunk.page, 0)
        self.assertEqual(
            first_chunk.pixel_box,
            {"x": 409, "y": 436, "w": 1230, "h": 656},
        )

    def test_fail_fast_when_safe_normalization_exceeds_profile_ratio(self):
        payload = self.make_valid_payload()
        payload["pages"][0] = {
            "page": 0,
            "width": 50000,
            "height": 50000,
            "imageFormat": "png",
            "rotationDegrees": 0,
        }

        with self.assertRaises(self.module.ProviderAdapterInvariantError) as ctx:
            self.module.normalize_provider_adapter_payload(payload)

        self.assertEqual(
            ctx.exception.error_code, "ERROR_ADAPTER_NORMALIZATION_FAILED"
        )
        self.assertEqual(ctx.exception.status_code, 500)
        self.assertTrue(ctx.exception.retryable)

    def test_same_payload_and_profile_produce_identical_output(self):
        payload = self.make_valid_payload()

        first = self.module.normalize_provider_adapter_payload(copy.deepcopy(payload))
        second = self.module.normalize_provider_adapter_payload(copy.deepcopy(payload))

        self.assertEqual(first.to_payload(), second.to_payload())

    def test_unsupported_format_is_rejected_by_whitelist(self):
        payload = self.make_valid_payload()
        payload["pages"][0]["imageFormat"] = "bmp"

        with self.assertRaises(self.module.ProviderAdapterInvariantError) as ctx:
            self.module.normalize_provider_adapter_payload(payload)

        self.assertEqual(ctx.exception.error_code, "ERROR_PROVIDER_PAYLOAD_INVALID")
        self.assertEqual(ctx.exception.status_code, 400)


if __name__ == "__main__":
    unittest.main()
