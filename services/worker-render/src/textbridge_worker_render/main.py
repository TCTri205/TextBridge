from __future__ import annotations

from dataclasses import dataclass
import json
from pathlib import Path
from typing import Literal


CANONICAL_RUNTIME_PROFILE_PATH = (
    Path(__file__).resolve().parents[4]
    / "packages"
    / "config"
    / "src"
    / "canonical-runtime-profile.json"
)
OBSERVABILITY_PACK_PATH = (
    Path(__file__).resolve().parents[4]
    / "packages"
    / "config"
    / "src"
    / "observability-pack.json"
)


def load_canonical_runtime_profile() -> dict[str, object]:
    return json.loads(CANONICAL_RUNTIME_PROFILE_PATH.read_text(encoding="utf-8"))


def load_observability_pack() -> dict[str, object]:
    return json.loads(OBSERVABILITY_PACK_PATH.read_text(encoding="utf-8"))


@dataclass(frozen=True)
class RenderJob:
    job_id: str
    profile: str
    source_uri: str
    worker_concurrency: int
    queue_prefetch: int
    thread_caps: dict[str, str]
    retry_policies: dict[str, dict[str, object]]
    soft_circuit_breaker: dict[str, object]
    observability_pack: dict[str, object]


FailureKind = Literal["validation_error", "transient_failure", "adapter_failure", "near_oom"]


@dataclass(frozen=True)
class RenderExecutionContext:
    memory_pressure_fraction: float
    budget_pressure: bool
    high_density_fixture: bool
    active_job_id: str | None = None


@dataclass(frozen=True)
class RetryDecision:
    action: Literal["retry", "fail"]
    failure_kind: FailureKind
    attempt_count: int
    max_attempts: int
    next_delay_ms: int | None
    degrade_mode: Literal["standard", "conservative"]
    pause_new_intake: bool
    graceful_recycle_after_active_job: bool
    job_terminal_status: Literal["RUNNING", "FAILED"]
    dead_letter_internal: bool
    public_lifecycle_state: Literal["PENDING", "RUNNING", "FAILED"]
    telemetry: dict[str, object]


def bootstrap_render_worker() -> RenderJob:
    runtime_profile = load_canonical_runtime_profile()
    observability_pack = load_observability_pack()
    worker = runtime_profile["worker"]
    return RenderJob(
        job_id="bootstrap-render",
        profile=str(runtime_profile["profileName"]),
        source_uri="workspace://bootstrap/output",
        worker_concurrency=int(worker["concurrency"]),
        queue_prefetch=int(worker["queuePrefetch"]),
        thread_caps=dict(worker["threadCaps"]),
        retry_policies=dict(runtime_profile["retryPolicies"]),
        soft_circuit_breaker=dict(worker["softCircuitBreaker"]),
        observability_pack={
            "story_ref": observability_pack["storyRef"],
            "allowed_label_keys": list(observability_pack["lowCardinalityPolicy"]["allowedLabelKeys"]),
            "signals": [
                signal
                for signal in observability_pack["signals"]
                if "worker-render" in signal["services"]
            ],
            "alerts": [
                alert
                for alert in observability_pack["alerts"]
                if alert["metricFamily"] in {"queue", "throughput", "memory", "latency", "error"}
            ],
        },
    )


def determine_degrade_mode(
    context: RenderExecutionContext,
) -> Literal["standard", "conservative"]:
    if (
        context.memory_pressure_fraction >= 0.85
        or context.budget_pressure
        or context.high_density_fixture
    ):
        return "conservative"
    return "standard"


def classify_failure_kind(error_code: str) -> FailureKind:
    normalized = error_code.strip().upper()
    if normalized in {
        "ERROR_MAPPING_FAILED",
        "ERROR_PROVIDER_PAYLOAD_INVALID",
        "ERROR_PROVIDER_GROUNDING_INVALID",
        "ERROR_ANCHOR_NORMALIZATION_FAILED",
    }:
        return "validation_error"
    if normalized == "ERROR_ADAPTER_NORMALIZATION_FAILED":
        return "adapter_failure"
    if normalized in {"ERROR_NEAR_OOM", "ERROR_OOM"}:
        return "near_oom"
    return "transient_failure"


def _policy_key_for_failure(failure_kind: FailureKind) -> str:
    return {
        "validation_error": "validationError",
        "adapter_failure": "adapterFailure",
        "transient_failure": "transientFailure",
        "near_oom": "nearOom",
    }[failure_kind]


def evaluate_retry_decision(
    *,
    worker: RenderJob,
    context: RenderExecutionContext,
    error_code: str,
    attempt_count: int,
    p99_guard_exceeded: bool = False,
) -> RetryDecision:
    failure_kind = classify_failure_kind(error_code)
    degrade_mode = determine_degrade_mode(context)
    breaker = worker.soft_circuit_breaker

    if p99_guard_exceeded:
        timeout_policy = worker.retry_policies["timeoutP99Guard"]
        return RetryDecision(
            action="fail",
            failure_kind=failure_kind,
            attempt_count=attempt_count,
            max_attempts=int(timeout_policy["maxAttempts"]),
            next_delay_ms=None,
            degrade_mode=degrade_mode,
            pause_new_intake=bool(context.active_job_id and breaker["pauseConsume"]),
            graceful_recycle_after_active_job=bool(
                context.active_job_id and breaker["gracefulRecycleAfterActiveJob"]
            ),
            job_terminal_status="FAILED",
            dead_letter_internal=(failure_kind == "near_oom"),
            public_lifecycle_state="FAILED",
            telemetry={
                "decision": "timeout_guard_stop",
                "memory_pressure": context.memory_pressure_fraction >= 0.85,
                "budget_pressure": context.budget_pressure,
                "degrade_mode": degrade_mode,
                "dead_letter_internal": failure_kind == "near_oom",
            },
        )

    policy = worker.retry_policies[_policy_key_for_failure(failure_kind)]
    max_attempts = int(policy["maxAttempts"])
    should_retry = attempt_count < max_attempts
    next_delay_ms = int(policy["baseDelayMs"]) if should_retry and "baseDelayMs" in policy else None
    pause_new_intake = bool(
        failure_kind == "near_oom" and context.active_job_id and breaker["pauseConsume"]
    )
    graceful_recycle = bool(
        failure_kind == "near_oom"
        and context.active_job_id
        and breaker["gracefulRecycleAfterActiveJob"]
    )

    return RetryDecision(
        action="retry" if should_retry else "fail",
        failure_kind=failure_kind,
        attempt_count=attempt_count,
        max_attempts=max_attempts,
        next_delay_ms=next_delay_ms,
        degrade_mode=degrade_mode,
        pause_new_intake=pause_new_intake,
        graceful_recycle_after_active_job=graceful_recycle,
        job_terminal_status="RUNNING" if should_retry else "FAILED",
        dead_letter_internal=bool(failure_kind == "near_oom" and not should_retry),
        public_lifecycle_state="RUNNING" if should_retry else "FAILED",
        telemetry={
            "decision": "retry" if should_retry else "terminal_fail",
            "memory_pressure": context.memory_pressure_fraction >= 0.85,
            "budget_pressure": context.budget_pressure,
            "degrade_mode": degrade_mode,
            "high_density_fixture": context.high_density_fixture,
            "pause_new_intake": pause_new_intake,
            "graceful_recycle_after_active_job": graceful_recycle,
            "dead_letter_internal": bool(failure_kind == "near_oom" and not should_retry),
        },
    )


def main() -> int:
    bootstrap_render_worker()
    return 0
