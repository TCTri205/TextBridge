import importlib.util
import json
import pathlib
import sys
import unittest


ROOT = pathlib.Path(__file__).resolve().parents[1]
CANONICAL_PROFILE_PATH = ROOT / "packages" / "config" / "src" / "canonical-runtime-profile.json"
COMPOSE_PATH = ROOT / "infra" / "docker" / "compose.local-8gb.yml"
PARSE_MAIN_PATH = ROOT / "services" / "worker-parse" / "src" / "textbridge_worker_parse" / "main.py"
RENDER_MAIN_PATH = ROOT / "services" / "worker-render" / "src" / "textbridge_worker_render" / "main.py"


def load_module(path: pathlib.Path, module_name: str):
    spec = importlib.util.spec_from_file_location(module_name, path)
    module = importlib.util.module_from_spec(spec)
    assert spec.loader is not None
    sys.modules[module_name] = module
    spec.loader.exec_module(module)
    return module


class RuntimeRetryProfileConfigTests(unittest.TestCase):
    def test_canonical_profile_locks_retry_policy_values(self):
        canonical = json.loads(CANONICAL_PROFILE_PATH.read_text(encoding="utf-8"))

        self.assertEqual(canonical["profileName"], "local-8gb")
        self.assertEqual(canonical["worker"]["concurrency"], 1)
        self.assertEqual(canonical["worker"]["queuePrefetch"], 1)
        self.assertEqual(canonical["retryPolicies"]["adapterFailure"]["maxAttempts"], 3)
        self.assertEqual(canonical["retryPolicies"]["adapterFailure"]["baseDelayMs"], 500)
        self.assertEqual(canonical["retryPolicies"]["transientFailure"]["maxAttempts"], 4)
        self.assertEqual(canonical["retryPolicies"]["transientFailure"]["baseDelayMs"], 300)
        self.assertEqual(canonical["retryPolicies"]["nearOom"]["maxAttempts"], 2)
        self.assertEqual(canonical["retryPolicies"]["nearOom"]["baseDelayMs"], 1000)
        self.assertTrue(canonical["retryPolicies"]["nearOom"]["requiresDegrade"])
        self.assertEqual(canonical["retryPolicies"]["validationError"]["maxAttempts"], 0)
        self.assertTrue(canonical["retryPolicies"]["timeoutP99Guard"]["stopRetry"])
        self.assertTrue(canonical["worker"]["softCircuitBreaker"]["pauseConsume"])
        self.assertTrue(
            canonical["worker"]["softCircuitBreaker"]["gracefulRecycleAfterActiveJob"]
        )

    def test_workers_consume_canonical_profile(self):
        canonical = json.loads(CANONICAL_PROFILE_PATH.read_text(encoding="utf-8"))
        parse_module = load_module(PARSE_MAIN_PATH, "test_parse_worker_main")
        render_module = load_module(RENDER_MAIN_PATH, "test_render_worker_main")

        parse_job = parse_module.bootstrap_parse_worker()
        render_job = render_module.bootstrap_render_worker()

        self.assertEqual(parse_job.profile, canonical["profileName"])
        self.assertEqual(render_job.profile, canonical["profileName"])
        self.assertEqual(parse_job.worker_concurrency, canonical["worker"]["concurrency"])
        self.assertEqual(render_job.worker_concurrency, canonical["worker"]["concurrency"])
        self.assertEqual(parse_job.queue_prefetch, canonical["worker"]["queuePrefetch"])
        self.assertEqual(render_job.queue_prefetch, canonical["worker"]["queuePrefetch"])
        self.assertEqual(parse_job.retry_policies["validationError"]["maxAttempts"], 0)
        self.assertEqual(render_job.retry_policies["nearOom"]["maxAttempts"], 2)
        self.assertEqual(
            render_job.soft_circuit_breaker["memoryPressureFraction"],
            canonical["worker"]["softCircuitBreaker"]["memoryPressureFraction"],
        )

    def test_local_compose_pins_worker_8gb_env(self):
        canonical = json.loads(CANONICAL_PROFILE_PATH.read_text(encoding="utf-8"))
        compose_text = COMPOSE_PATH.read_text(encoding="utf-8")

        self.assertIn("TEXTBRIDGE_PROFILE: local-8gb", compose_text)
        self.assertIn('TEXTBRIDGE_WORKER_CONCURRENCY: "1"', compose_text)
        self.assertIn('TEXTBRIDGE_QUEUE_PREFETCH: "1"', compose_text)
        for key, value in canonical["worker"]["threadCaps"].items():
            self.assertIn(f'{key}: "{value}"', compose_text)

    def test_config_package_exports_canonical_json(self):
        index_text = (ROOT / "packages" / "config" / "src" / "index.ts").read_text(encoding="utf-8")

        self.assertIn('import canonicalRuntimeProfile from "./canonical-runtime-profile.json";', index_text)
        self.assertIn("export const canonicalRetryPolicies = canonicalRuntimeProfile.retryPolicies;", index_text)


if __name__ == "__main__":
    unittest.main()
