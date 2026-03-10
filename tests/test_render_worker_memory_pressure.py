import importlib.util
import pathlib
import sys
import unittest


ROOT = pathlib.Path(__file__).resolve().parents[1]
RENDER_MAIN_PATH = (
    ROOT
    / "services"
    / "worker-render"
    / "src"
    / "textbridge_worker_render"
    / "main.py"
)


def load_module(path: pathlib.Path, module_name: str):
    spec = importlib.util.spec_from_file_location(module_name, path)
    module = importlib.util.module_from_spec(spec)
    assert spec.loader is not None
    sys.modules[module_name] = module
    spec.loader.exec_module(module)
    return module


class RenderWorkerMemoryPressureTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.module = load_module(RENDER_MAIN_PATH, "test_render_worker_memory_pressure")

    def test_near_oom_retries_once_then_dead_letters_internally(self):
        worker = self.module.bootstrap_render_worker()
        context = self.module.RenderExecutionContext(
            memory_pressure_fraction=0.9,
            budget_pressure=False,
            high_density_fixture=True,
            active_job_id="job-1",
        )

        first = self.module.evaluate_retry_decision(
            worker=worker,
            context=context,
            error_code="ERROR_NEAR_OOM",
            attempt_count=1,
        )
        second = self.module.evaluate_retry_decision(
            worker=worker,
            context=context,
            error_code="ERROR_OOM",
            attempt_count=2,
        )

        self.assertEqual(first.action, "retry")
        self.assertEqual(first.next_delay_ms, 1000)
        self.assertEqual(first.degrade_mode, "conservative")
        self.assertTrue(first.pause_new_intake)
        self.assertTrue(first.graceful_recycle_after_active_job)
        self.assertFalse(first.dead_letter_internal)
        self.assertEqual(first.public_lifecycle_state, "RUNNING")

        self.assertEqual(second.action, "fail")
        self.assertIsNone(second.next_delay_ms)
        self.assertTrue(second.dead_letter_internal)
        self.assertEqual(second.job_terminal_status, "FAILED")
        self.assertEqual(second.public_lifecycle_state, "FAILED")

    def test_validation_errors_do_not_retry_even_under_pressure(self):
        worker = self.module.bootstrap_render_worker()
        context = self.module.RenderExecutionContext(
            memory_pressure_fraction=0.92,
            budget_pressure=True,
            high_density_fixture=True,
            active_job_id="job-2",
        )

        decision = self.module.evaluate_retry_decision(
            worker=worker,
            context=context,
            error_code="ERROR_MAPPING_FAILED",
            attempt_count=1,
        )

        self.assertEqual(decision.failure_kind, "validation_error")
        self.assertEqual(decision.action, "fail")
        self.assertIsNone(decision.next_delay_ms)
        self.assertFalse(decision.dead_letter_internal)
        self.assertEqual(decision.degrade_mode, "conservative")

    def test_timeout_guard_stops_retry_without_expanding_public_state(self):
        worker = self.module.bootstrap_render_worker()
        context = self.module.RenderExecutionContext(
            memory_pressure_fraction=0.4,
            budget_pressure=False,
            high_density_fixture=False,
            active_job_id="job-3",
        )

        decision = self.module.evaluate_retry_decision(
            worker=worker,
            context=context,
            error_code="ERROR_ADAPTER_NORMALIZATION_FAILED",
            attempt_count=1,
            p99_guard_exceeded=True,
        )

        self.assertEqual(decision.action, "fail")
        self.assertEqual(decision.job_terminal_status, "FAILED")
        self.assertEqual(decision.public_lifecycle_state, "FAILED")
        self.assertEqual(decision.telemetry["decision"], "timeout_guard_stop")

    def test_degrade_mode_is_deterministic_for_same_pressure_inputs(self):
        first_context = self.module.RenderExecutionContext(
            memory_pressure_fraction=0.86,
            budget_pressure=False,
            high_density_fixture=False,
        )
        second_context = self.module.RenderExecutionContext(
            memory_pressure_fraction=0.86,
            budget_pressure=False,
            high_density_fixture=False,
        )

        self.assertEqual(
            self.module.determine_degrade_mode(first_context),
            self.module.determine_degrade_mode(second_context),
        )
        self.assertEqual(
            self.module.determine_degrade_mode(first_context),
            "conservative",
        )


if __name__ == "__main__":
    unittest.main()
