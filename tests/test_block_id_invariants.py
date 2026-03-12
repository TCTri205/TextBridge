import copy
import dataclasses
import importlib.util
import json
import pathlib
import random
import subprocess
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


class BlockIdInvariantTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.module = load_module(
            "block_id_invariants",
            ROOT / "services" / "worker-parse" / "src" / "textbridge_worker_parse" / "block_ids.py",
        )

    def run_node(self, script: str) -> dict[str, object]:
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

    def make_manifest(self, *, algo_version: str = "block-id-v1", domain_profile: str = "ui"):
        return self.module.DeterministicManifest(
            provider="external-ocr",
            provider_model_version="ocr-2026-03",
            provider_payload_version="2026-03-01",
            adapter_version="adapter-v1",
            layout_policy_version="layout-v2",
            inpaint_policy_version="inpaint-v1",
            render_policy_version="render-v1",
            algo_version=algo_version,
            domain_profile=domain_profile,
            runtime_fingerprint="linux-x86_64:cpu-8gb:libhash-123",
        )

    def make_candidates(self):
        Candidate = self.module.NormalizedBlockCandidate
        return [
            Candidate(
                page=0,
                block_type="TEXT",
                normalized_box={
                    "left": 0.35,
                    "top": 0.20,
                    "right": 0.55,
                    "bottom": 0.30,
                },
                text="Second block",
                source_ref="chunk-2",
            ),
            Candidate(
                page=0,
                block_type="TEXT",
                normalized_box={
                    "left": 0.10,
                    "top": 0.10,
                    "right": 0.25,
                    "bottom": 0.18,
                },
                text="First block",
                source_ref="chunk-1",
            ),
            Candidate(
                page=1,
                block_type="FIGURE",
                normalized_box={
                    "left": 0.05,
                    "top": 0.05,
                    "right": 0.25,
                    "bottom": 0.40,
                },
                text="Figure 1",
                source_ref="chunk-3",
            ),
        ]

    def test_same_normalized_input_produces_identical_ids_and_order(self):
        manifest = self.make_manifest()
        candidates = self.make_candidates()

        first = self.module.generate_block_identities(
            copy.deepcopy(candidates),
            manifest=manifest,
        )
        second = self.module.generate_block_identities(
            copy.deepcopy(candidates),
            manifest=manifest,
        )

        self.assertEqual(
            [item.to_payload() for item in first],
            [item.to_payload() for item in second],
        )

    def test_provider_runtime_order_does_not_affect_canonical_output(self):
        manifest = self.make_manifest()
        candidates = self.make_candidates()
        shuffled = copy.deepcopy(candidates)
        random.Random(7).shuffle(shuffled)

        ordered = self.module.generate_block_identities(
            copy.deepcopy(candidates),
            manifest=manifest,
        )
        shuffled_output = self.module.generate_block_identities(
            shuffled,
            manifest=manifest,
        )

        self.assertEqual(
            [item.to_payload() for item in ordered],
            [item.to_payload() for item in shuffled_output],
        )
        self.assertEqual(
            [item.source_ref for item in ordered],
            ["chunk-1", "chunk-2", "chunk-3"],
        )

    def test_manifest_version_bump_changes_block_ids(self):
        candidates = self.make_candidates()
        first = self.module.generate_block_identities(
            copy.deepcopy(candidates),
            manifest=self.make_manifest(algo_version="block-id-v1"),
        )
        second = self.module.generate_block_identities(
            copy.deepcopy(candidates),
            manifest=self.make_manifest(algo_version="block-id-v2"),
        )

        self.assertNotEqual(
            [item.block_id for item in first],
            [item.block_id for item in second],
        )

    def test_manifest_identity_payload_is_complete_and_rejects_missing_fields(self):
        manifest = self.make_manifest()

        self.assertEqual(
            manifest.identity_payload(),
            {
                "adapterVersion": "adapter-v1",
                "algoVersion": "block-id-v1",
                "domainProfile": "UI",
                "inpaintPolicyVersion": "inpaint-v1",
                "layoutPolicyVersion": "layout-v2",
                "provider": "external-ocr",
                "providerModelVersion": "ocr-2026-03",
                "providerPayloadVersion": "2026-03-01",
                "renderPolicyVersion": "render-v1",
                "runtimeFingerprint": "linux-x86_64:cpu-8gb:libhash-123",
            },
        )

        required_fields = (
            "provider",
            "provider_model_version",
            "provider_payload_version",
            "adapter_version",
            "layout_policy_version",
            "inpaint_policy_version",
            "render_policy_version",
            "algo_version",
            "domain_profile",
            "runtime_fingerprint",
        )
        for field_name in required_fields:
            with self.subTest(field_name=field_name):
                invalid_manifest = dataclasses.replace(manifest, **{field_name: "   "})
                with self.assertRaises(self.module.DeterministicBlockIdError):
                    invalid_manifest.identity_payload()

    def test_text_normalization_preserves_identity_for_semantic_equivalents(self):
        manifest = self.make_manifest()
        Candidate = self.module.NormalizedBlockCandidate

        first = self.module.generate_block_identities(
            [
                Candidate(
                    page=0,
                    block_type="TEXT",
                    normalized_box={
                        "left": 0.10,
                        "top": 0.10,
                        "right": 0.25,
                        "bottom": 0.18,
                    },
                    text="Hello   world",
                )
            ],
            manifest=manifest,
        )
        second = self.module.generate_block_identities(
            [
                Candidate(
                    page=0,
                    block_type="TEXT",
                    normalized_box={
                        "left": 0.10,
                        "top": 0.10,
                        "right": 0.25,
                        "bottom": 0.18,
                    },
                    text=" Hello\nworld ",
                )
            ],
            manifest=manifest,
        )

        self.assertEqual(first[0].block_id, second[0].block_id)
        self.assertEqual(first[0].text, "Hello world")
        self.assertEqual(second[0].text, "Hello world")

    def test_ambiguous_normalized_identity_collision_is_rejected(self):
        manifest = self.make_manifest()
        candidate = self.make_candidates()[0]
        duplicate = self.module.NormalizedBlockCandidate(
            page=candidate.page,
            block_type=candidate.block_type,
            normalized_box=copy.deepcopy(candidate.normalized_box),
            text=candidate.text,
            source_ref="chunk-duplicate",
        )

        with self.assertRaises(self.module.DeterministicBlockIdError):
            self.module.generate_block_identities(
                [candidate, duplicate],
                manifest=manifest,
            )

    def test_manifest_rejects_unknown_domain_profile(self):
        with self.assertRaises(self.module.DeterministicBlockIdError):
            self.make_manifest(domain_profile="comic").identity_payload()

    def test_contract_manifest_normalizes_whitespace_and_domain_profile(self):
        payload = self.run_node(
            """
import { createDeterministicManifest } from "./packages/contracts/src/index.ts";

const manifest = createDeterministicManifest({
  provider: " external-ocr ",
  providerModelVersion: " ocr-2026-03 ",
  providerPayloadVersion: " 2026-03-01 ",
  adapterVersion: " adapter-v1 ",
  layoutPolicyVersion: " layout-v2 ",
  inpaintPolicyVersion: " inpaint-v1 ",
  renderPolicyVersion: " render-v1 ",
  algoVersion: " block-id-v1 ",
  domainProfile: " ui ",
  runtimeFingerprint: " linux-x86_64:cpu-8gb:libhash-123 ",
});

console.log(JSON.stringify(manifest));
""".strip()
        )

        self.assertEqual(payload["provider"], "external-ocr")
        self.assertEqual(payload["domainProfile"], "UI")
        self.assertEqual(payload["algoVersion"], "block-id-v1")

    def test_contract_manifest_rejects_unknown_domain_profile(self):
        payload = self.run_node(
            """
import { createDeterministicManifest } from "./packages/contracts/src/index.ts";

try {
  createDeterministicManifest({
    provider: "external-ocr",
    providerModelVersion: "ocr-2026-03",
    providerPayloadVersion: "2026-03-01",
    adapterVersion: "adapter-v1",
    layoutPolicyVersion: "layout-v2",
    inpaintPolicyVersion: "inpaint-v1",
    renderPolicyVersion: "render-v1",
    algoVersion: "block-id-v1",
    domainProfile: "comic",
    runtimeFingerprint: "linux-x86_64:cpu-8gb:libhash-123",
  });
  console.log(JSON.stringify({ ok: true }));
} catch (error) {
  console.log(JSON.stringify({ ok: false, message: error instanceof Error ? error.message : String(error) }));
}
""".strip()
        )

        self.assertFalse(payload["ok"])
        self.assertIn("domainProfile", payload["message"])


if __name__ == "__main__":
    unittest.main()
