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
RenderDeliveryMode = Literal["preview", "export"]
SEMANTIC_DIFF_FIELDS = (
    "mapping_digest",
    "fallback_decision",
    "warning_codes",
    "error_code",
    "manifest_fingerprint",
)


@dataclass(frozen=True)
class RenderExecutionProfile:
    delivery_mode: RenderDeliveryMode
    quality_mode: Literal["balanced", "high"]
    artifact_type: Literal["stage4-preview", "stage4-render"]
    optimization_goal: Literal["latency_first", "quality_first"]
    allow_budget_pressure_degrade: bool


@dataclass(frozen=True)
class RenderSemanticContract:
    mapping_digest: str
    fallback_decision: str
    warning_codes: tuple[str, ...]
    error_code: str | None
    manifest_fingerprint: str


@dataclass(frozen=True)
class RenderSemanticParityDecision:
    status: Literal["match", "mismatch"]
    mismatch_fields: tuple[str, ...]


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


RENDER_JOB_STATUSES = ("PENDING", "RUNNING", "COMPLETED", "FAILED")
TERMINAL_JOB_STATUSES = {"COMPLETED", "FAILED"}


@dataclass(frozen=True)
class LeaseConflictDetails:
    expected_claim_version: int
    provided_claim_version: int
    expected_worker_lease_token: str | None
    provided_worker_lease_token: str | None


@dataclass(frozen=True)
class RenderLeaseTrackedJob:
    job_id: str
    status: Literal["PENDING", "RUNNING", "COMPLETED", "FAILED"] = "PENDING"
    lease_expires_at: int | None = None
    last_heartbeat_at: int | None = None
    worker_lease_token: str | None = None
    claim_version: int = 0
    terminal_written_at: int | None = None
    last_claimed_at: int | None = None
    result_url: str | None = None
    error_code: str | None = None
    abort_requested_at: int | None = None
    abort_reason: str | None = None
    cleanup_released_at: int | None = None
    snapshot_reconciled: bool = False
    document_reconciled: bool = False


@dataclass(frozen=True)
class RenderLeaseDecision:
    action: str
    job: RenderLeaseTrackedJob
    accepted: bool
    reason_code: str | None = None
    conflict: LeaseConflictDetails | None = None


def _require_non_empty(value: str, field_name: str) -> str:
    if not isinstance(value, str):
        raise ValueError(f"{field_name} must be a string")
    normalized = value.strip()
    if not normalized:
        raise ValueError(f"{field_name} must be non-empty")
    return normalized


def _require_non_negative_int(value: int, field_name: str) -> int:
    if not isinstance(value, int):
        raise ValueError(f"{field_name} must be an integer")
    if value < 0:
        raise ValueError(f"{field_name} must be >= 0")
    return value


def _normalize_render_delivery_mode(delivery_mode: str | None) -> RenderDeliveryMode:
    normalized = "preview"
    if delivery_mode is not None:
        normalized = _require_non_empty(delivery_mode, "delivery_mode").lower()
    if normalized not in {"preview", "export"}:
        raise ValueError("delivery_mode must be one of ['preview', 'export']")
    return normalized  # type: ignore[return-value]


def resolve_render_execution_profile(
    delivery_mode: str | None = None,
) -> RenderExecutionProfile:
    normalized_mode = _normalize_render_delivery_mode(delivery_mode)
    if normalized_mode == "export":
        return RenderExecutionProfile(
            delivery_mode="export",
            quality_mode="high",
            artifact_type="stage4-render",
            optimization_goal="quality_first",
            allow_budget_pressure_degrade=False,
        )
    return RenderExecutionProfile(
        delivery_mode="preview",
        quality_mode="balanced",
        artifact_type="stage4-preview",
        optimization_goal="latency_first",
        allow_budget_pressure_degrade=True,
    )


def build_render_semantic_contract(
    *,
    mapping_digest: str,
    fallback_decision: str,
    warning_codes: tuple[str, ...] | list[str],
    error_code: str | None,
    manifest_fingerprint: str,
) -> RenderSemanticContract:
    if not isinstance(warning_codes, (list, tuple)):
        raise ValueError("warning_codes must be a list or tuple")
    normalized_warning_codes = tuple(
        sorted(
            {
                _require_non_empty(code, f"warning_codes[{index}]")
                for index, code in enumerate(warning_codes)
            }
        )
    )
    return RenderSemanticContract(
        mapping_digest=_require_non_empty(mapping_digest, "mapping_digest"),
        fallback_decision=_require_non_empty(fallback_decision, "fallback_decision"),
        warning_codes=normalized_warning_codes,
        error_code=(
            None if error_code is None else _require_non_empty(error_code, "error_code")
        ),
        manifest_fingerprint=_require_non_empty(
            manifest_fingerprint,
            "manifest_fingerprint",
        ),
    )


def compare_render_semantic_contracts(
    preview_contract: RenderSemanticContract,
    export_contract: RenderSemanticContract,
) -> RenderSemanticParityDecision:
    mismatch_fields = tuple(
        field_name
        for field_name in SEMANTIC_DIFF_FIELDS
        if getattr(preview_contract, field_name) != getattr(export_contract, field_name)
    )
    return RenderSemanticParityDecision(
        status="match" if not mismatch_fields else "mismatch",
        mismatch_fields=mismatch_fields,
    )


def assert_render_semantic_parity(
    preview_contract: RenderSemanticContract,
    export_contract: RenderSemanticContract,
) -> None:
    parity = compare_render_semantic_contracts(preview_contract, export_contract)
    if parity.status != "match":
        raise ValueError(
            "Preview/export semantic parity violated: "
            + ", ".join(parity.mismatch_fields)
        )


def _require_positive_int(value: int, field_name: str) -> int:
    normalized = _require_non_negative_int(value, field_name)
    if normalized <= 0:
        raise ValueError(f"{field_name} must be > 0")
    return normalized


def _assert_valid_render_job_status(status: str) -> None:
    if status not in RENDER_JOB_STATUSES:
        raise ValueError(f"Unknown render job status '{status}'")


def _reject_lease_decision(
    job: RenderLeaseTrackedJob,
    *,
    reason_code: str,
    conflict: LeaseConflictDetails | None = None,
) -> RenderLeaseDecision:
    return RenderLeaseDecision(
        action="reject",
        job=job,
        accepted=False,
        reason_code=reason_code,
        conflict=conflict,
    )


def _build_lease_conflict(
    job: RenderLeaseTrackedJob,
    *,
    worker_lease_token: str,
    claim_version: int,
) -> LeaseConflictDetails | None:
    if (
        job.worker_lease_token == worker_lease_token
        and job.claim_version == claim_version
    ):
        return None
    return LeaseConflictDetails(
        expected_claim_version=job.claim_version,
        provided_claim_version=claim_version,
        expected_worker_lease_token=job.worker_lease_token,
        provided_worker_lease_token=worker_lease_token,
    )


def claim_render_job(
    job: RenderLeaseTrackedJob,
    *,
    worker_lease_token: str,
    now: int,
    lease_ttl_sec: int,
) -> RenderLeaseDecision:
    _assert_valid_render_job_status(job.status)
    worker_lease_token = _require_non_empty(worker_lease_token, "worker_lease_token")
    now = _require_non_negative_int(now, "now")
    lease_ttl_sec = _require_positive_int(lease_ttl_sec, "lease_ttl_sec")

    if job.status != "PENDING":
        return _reject_lease_decision(job, reason_code="job_not_pending")

    claimed = RenderLeaseTrackedJob(
        job_id=job.job_id,
        status="RUNNING",
        lease_expires_at=now + lease_ttl_sec,
        last_heartbeat_at=now,
        worker_lease_token=worker_lease_token,
        claim_version=job.claim_version + 1,
        terminal_written_at=job.terminal_written_at,
        last_claimed_at=now,
        result_url=job.result_url,
        error_code=job.error_code,
        abort_requested_at=job.abort_requested_at,
        abort_reason=job.abort_reason,
        cleanup_released_at=job.cleanup_released_at,
        snapshot_reconciled=job.snapshot_reconciled,
        document_reconciled=job.document_reconciled,
    )
    return RenderLeaseDecision(action="claim", job=claimed, accepted=True)


def reclaim_render_job(
    job: RenderLeaseTrackedJob,
    *,
    worker_lease_token: str,
    now: int,
    lease_ttl_sec: int,
) -> RenderLeaseDecision:
    _assert_valid_render_job_status(job.status)
    worker_lease_token = _require_non_empty(worker_lease_token, "worker_lease_token")
    now = _require_non_negative_int(now, "now")
    lease_ttl_sec = _require_positive_int(lease_ttl_sec, "lease_ttl_sec")

    if job.status != "RUNNING":
        return _reject_lease_decision(job, reason_code="job_not_running")
    if job.terminal_written_at is not None:
        return _reject_lease_decision(job, reason_code="terminal_state_already_written")
    if job.lease_expires_at is None or job.lease_expires_at > now:
        return _reject_lease_decision(job, reason_code="lease_not_expired")

    reclaimed = RenderLeaseTrackedJob(
        job_id=job.job_id,
        status=job.status,
        lease_expires_at=now + lease_ttl_sec,
        last_heartbeat_at=now,
        worker_lease_token=worker_lease_token,
        claim_version=job.claim_version + 1,
        terminal_written_at=job.terminal_written_at,
        last_claimed_at=now,
        result_url=job.result_url,
        error_code=job.error_code,
        abort_requested_at=job.abort_requested_at,
        abort_reason=job.abort_reason,
        cleanup_released_at=job.cleanup_released_at,
        snapshot_reconciled=job.snapshot_reconciled,
        document_reconciled=job.document_reconciled,
    )
    return RenderLeaseDecision(action="reclaim", job=reclaimed, accepted=True)


def request_render_job_abort(
    job: RenderLeaseTrackedJob,
    *,
    now: int,
    reason: str,
) -> RenderLeaseDecision:
    _assert_valid_render_job_status(job.status)
    now = _require_non_negative_int(now, "now")
    reason = _require_non_empty(reason, "reason")

    if job.status in TERMINAL_JOB_STATUSES or job.terminal_written_at is not None:
        return _reject_lease_decision(job, reason_code="terminal_state_already_written")

    aborted = RenderLeaseTrackedJob(
        job_id=job.job_id,
        status=job.status,
        lease_expires_at=job.lease_expires_at,
        last_heartbeat_at=job.last_heartbeat_at,
        worker_lease_token=job.worker_lease_token,
        claim_version=job.claim_version,
        terminal_written_at=job.terminal_written_at,
        last_claimed_at=job.last_claimed_at,
        result_url=job.result_url,
        error_code=job.error_code,
        abort_requested_at=now,
        abort_reason=reason,
        cleanup_released_at=job.cleanup_released_at,
        snapshot_reconciled=job.snapshot_reconciled,
        document_reconciled=job.document_reconciled,
    )
    return RenderLeaseDecision(action="request_abort", job=aborted, accepted=True)


def write_render_terminal_state(
    job: RenderLeaseTrackedJob,
    *,
    worker_lease_token: str,
    claim_version: int,
    terminal_status: Literal["COMPLETED", "FAILED"],
    now: int,
    result_url: str | None = None,
    error_code: str | None = None,
) -> RenderLeaseDecision:
    _assert_valid_render_job_status(job.status)
    worker_lease_token = _require_non_empty(worker_lease_token, "worker_lease_token")
    claim_version = _require_non_negative_int(claim_version, "claim_version")
    now = _require_non_negative_int(now, "now")
    if result_url is not None:
        result_url = _require_non_empty(result_url, "result_url")
    if error_code is not None:
        error_code = _require_non_empty(error_code, "error_code")
    if job.status != "RUNNING":
        return _reject_lease_decision(job, reason_code="job_not_running")
    if job.terminal_written_at is not None or job.status in TERMINAL_JOB_STATUSES:
        return _reject_lease_decision(job, reason_code="terminal_state_already_written")
    conflict = _build_lease_conflict(
        job,
        worker_lease_token=worker_lease_token,
        claim_version=claim_version,
    )
    if conflict is not None:
        return _reject_lease_decision(
            job,
            reason_code="stale_owner_rejected",
            conflict=conflict,
        )
    terminal = RenderLeaseTrackedJob(
        job_id=job.job_id,
        status=terminal_status,
        lease_expires_at=None,
        last_heartbeat_at=now,
        worker_lease_token=job.worker_lease_token,
        claim_version=job.claim_version,
        terminal_written_at=now,
        last_claimed_at=job.last_claimed_at,
        result_url=result_url,
        error_code=error_code,
        abort_requested_at=job.abort_requested_at,
        abort_reason=job.abort_reason,
        cleanup_released_at=job.cleanup_released_at,
        snapshot_reconciled=job.snapshot_reconciled,
        document_reconciled=job.document_reconciled,
    )
    return RenderLeaseDecision(action="write_terminal", job=terminal, accepted=True)

def reconcile_render_recovery_failure(
    job: RenderLeaseTrackedJob,
    *,
    worker_lease_token: str,
    claim_version: int,
    now: int,
    error_code: str | None = None,
) -> RenderLeaseDecision:
    _assert_valid_render_job_status(job.status)
    worker_lease_token = _require_non_empty(worker_lease_token, "worker_lease_token")
    claim_version = _require_non_negative_int(claim_version, "claim_version")
    now = _require_non_negative_int(now, "now")
    normalized_error_code = (
        _require_non_empty(error_code, "error_code") if error_code is not None else None
    )

    if job.status != "RUNNING":
        return _reject_lease_decision(job, reason_code="job_not_running")
    if job.terminal_written_at is not None or job.status in TERMINAL_JOB_STATUSES:
        return _reject_lease_decision(job, reason_code="terminal_state_already_written")

    conflict = _build_lease_conflict(
        job,
        worker_lease_token=worker_lease_token,
        claim_version=claim_version,
    )
    if conflict is not None:
        return _reject_lease_decision(
            job,
            reason_code="stale_owner_rejected",
            conflict=conflict,
        )

    reconciled = RenderLeaseTrackedJob(
        job_id=job.job_id,
        status="FAILED",
        lease_expires_at=None,
        last_heartbeat_at=now,
        worker_lease_token=job.worker_lease_token,
        claim_version=job.claim_version,
        terminal_written_at=now,
        last_claimed_at=job.last_claimed_at,
        result_url=job.result_url,
        error_code=normalized_error_code
        or ("ERROR_RENDER_ABORTED" if job.abort_requested_at is not None else "ERROR_RENDER_RECOVERY_FAILED"),
        abort_requested_at=job.abort_requested_at,
        abort_reason=job.abort_reason,
        cleanup_released_at=now,
        snapshot_reconciled=True,
        document_reconciled=True,
    )
    return RenderLeaseDecision(action="recover_failure", job=reconciled, accepted=True)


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

