#!/usr/bin/env python3
"""Render job concurrency/idempotency invariant helpers for E2-S3.

This module encodes business-level rules for `POST /v2/render` orchestration:
- at most one active render job (`PENDING` or `RUNNING`) per document,
- idempotent replay returns an existing job for the same scope/hash,
- conflicting idempotency key usage is rejected.
"""

from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime, timezone
from threading import Lock


ACTIVE_JOB_STATUSES = {"PENDING", "RUNNING"}
TERMINAL_JOB_STATUSES = {"COMPLETED", "FAILED"}
ALL_JOB_STATUSES = ACTIVE_JOB_STATUSES | TERMINAL_JOB_STATUSES
RENDER_ENDPOINT = "/v2/render"
DELIVERY_MODES = {"preview", "export"}
SEMANTIC_DIFF_FIELDS = (
    "mapping_digest",
    "fallback_decision",
    "warning_codes",
    "error_code",
    "manifest_fingerprint",
)
GUARDRAIL_ERROR_MESSAGES = {
    "ERROR_PAYLOAD_TOO_LARGE": "Request payload exceeds the configured size limit",
    "ERROR_PAGE_COUNT_LIMIT_EXCEEDED": "Document page count exceeds the configured page limit",
    "ERROR_REQUEST_TIMEOUT": "Request exceeded the configured timeout budget",
    "ERROR_RATE_LIMIT_EXCEEDED": "Rate limit exceeded for this endpoint",
    "ERROR_QUOTA_EXCEEDED": "Workspace quota exceeded for this endpoint",
}


class RenderJobInvariantError(ValueError):
    """Raised when render-job lifecycle/idempotency invariants are violated."""


@dataclass(frozen=True)
class RenderExecutionProfile:
    delivery_mode: str
    quality_mode: str
    artifact_type: str
    optimization_goal: str
    allow_budget_pressure_degrade: bool


@dataclass(frozen=True)
class RenderSemanticContract:
    mapping_digest: str
    fallback_decision: str
    warning_codes: tuple[str, ...]
    error_code: str | None
    manifest_fingerprint: str


@dataclass(frozen=True)
class SemanticParityDecision:
    status: str
    mismatch_fields: tuple[str, ...]


@dataclass(frozen=True)
class RenderJob:
    job_id: str
    workspace_id: str
    document_id: str
    endpoint: str
    actor_id: str
    idempotency_key_hash: str
    request_hash: str
    status: str = "PENDING"
    delivery_mode: str = "preview"


@dataclass(frozen=True)
class RenderSubmitDecision:
    action: str
    job: RenderJob | None
    error_code: str | None = None
    status_code: int = 202
    reason: str | None = None
    audit_event: dict[str, object] | None = None
    execution_profile: RenderExecutionProfile | None = None


@dataclass(frozen=True)
class GuardrailDecision:
    action: str
    status_code: int
    reason: str
    error_code: str | None = None
    details: dict[str, object] | None = None
    retry_after_seconds: int | None = None
    audit_event: dict[str, object] | None = None


def _require_non_empty(value: str, field_name: str) -> str:
    if not isinstance(value, str):
        raise RenderJobInvariantError(f"{field_name} must be a string")
    normalized = value.strip()
    if not normalized:
        raise RenderJobInvariantError(f"{field_name} must be non-empty")
    return normalized


def _assert_valid_status(status: str) -> None:
    if status not in ALL_JOB_STATUSES:
        allowed = sorted(ALL_JOB_STATUSES)
        raise RenderJobInvariantError(
            f"Unknown render job status '{status}'. Allowed: {allowed}"
        )


def _normalize_delivery_mode(delivery_mode: str) -> str:
    normalized = _require_non_empty(delivery_mode, "delivery_mode").lower()
    if normalized not in DELIVERY_MODES:
        allowed = sorted(DELIVERY_MODES)
        raise RenderJobInvariantError(
            f"Unknown delivery mode '{delivery_mode}'. Allowed: {allowed}"
        )
    return normalized


def resolve_render_execution_profile(
    *,
    delivery_mode: str,
    quality_mode: str | None = None,
    artifact_type: str | None = None,
) -> RenderExecutionProfile:
    normalized_mode = _normalize_delivery_mode(delivery_mode)
    default_quality = "balanced" if normalized_mode == "preview" else "high"
    default_artifact = (
        "stage4-preview" if normalized_mode == "preview" else "stage4-render"
    )

    normalized_quality = default_quality
    if quality_mode is not None:
        normalized_quality = _require_non_empty(quality_mode, "quality_mode").lower()
        if normalized_quality != default_quality:
            raise RenderJobInvariantError(
                "quality_mode override must match the canonical delivery-mode profile"
            )

    normalized_artifact = default_artifact
    if artifact_type is not None:
        normalized_artifact = _require_non_empty(
            artifact_type,
            "artifact_type",
        ).lower()
        if normalized_artifact != default_artifact:
            raise RenderJobInvariantError(
                "artifact_type override must match the canonical delivery-mode profile"
            )

    return RenderExecutionProfile(
        delivery_mode=normalized_mode,
        quality_mode=normalized_quality,
        artifact_type=normalized_artifact,
        optimization_goal=(
            "latency_first" if normalized_mode == "preview" else "quality_first"
        ),
        allow_budget_pressure_degrade=(normalized_mode == "preview"),
    )


def build_semantic_contract(
    *,
    mapping_digest: str,
    fallback_decision: str,
    warning_codes: tuple[str, ...] | list[str],
    error_code: str | None,
    manifest_fingerprint: str,
) -> RenderSemanticContract:
    if not isinstance(warning_codes, (list, tuple)):
        raise RenderJobInvariantError("warning_codes must be a list or tuple")
    normalized_warning_codes = tuple(
        sorted(_require_non_empty(code, "warning_code") for code in warning_codes)
    )
    normalized_error = None
    if error_code is not None:
        normalized_error = _require_non_empty(error_code, "error_code")
    return RenderSemanticContract(
        mapping_digest=_require_non_empty(mapping_digest, "mapping_digest"),
        fallback_decision=_require_non_empty(
            fallback_decision,
            "fallback_decision",
        ),
        warning_codes=normalized_warning_codes,
        error_code=normalized_error,
        manifest_fingerprint=_require_non_empty(
            manifest_fingerprint,
            "manifest_fingerprint",
        ),
    )


def compare_semantic_contracts(
    preview_contract: RenderSemanticContract,
    export_contract: RenderSemanticContract,
) -> SemanticParityDecision:
    mismatch_fields = tuple(
        field_name
        for field_name in SEMANTIC_DIFF_FIELDS
        if getattr(preview_contract, field_name) != getattr(export_contract, field_name)
    )
    return SemanticParityDecision(
        status="match" if not mismatch_fields else "mismatch",
        mismatch_fields=mismatch_fields,
    )


def assert_semantic_parity(
    preview_contract: RenderSemanticContract,
    export_contract: RenderSemanticContract,
) -> None:
    parity = compare_semantic_contracts(preview_contract, export_contract)
    if parity.status != "match":
        raise RenderJobInvariantError(
            "Preview/export semantic parity violated: "
            f"{', '.join(parity.mismatch_fields)}"
        )


def _normalize_optional_non_negative_int(
    value: int | None, field_name: str
) -> int | None:
    if value is None:
        return None
    if not isinstance(value, int):
        raise RenderJobInvariantError(f"{field_name} must be an integer")
    if value < 0:
        raise RenderJobInvariantError(f"{field_name} must be >= 0")
    return value


def _build_guardrail_audit_event(
    *,
    request_id: str,
    workspace_id: str,
    actor_id: str,
    endpoint: str,
    result_code: int,
    decision: str,
    reason: str,
    error_code: str | None = None,
    retry_after_seconds: int | None = None,
    limit_name: str | None = None,
    observed_value: int | None = None,
    limit_value: int | None = None,
) -> dict[str, object]:
    audit_event = {
        "request_id": request_id,
        "workspace_id": workspace_id,
        "actor_id": actor_id,
        "endpoint": endpoint,
        "result_code": result_code,
        "decision": decision,
        "reason": reason,
        "error_code": error_code,
        "retry_after_seconds": retry_after_seconds,
        "timestamp": datetime.now(timezone.utc).isoformat(),
    }
    if limit_name is not None:
        audit_event["limit_name"] = limit_name
    if observed_value is not None:
        audit_event["observed_value"] = observed_value
    if limit_value is not None:
        audit_event["limit_value"] = limit_value
    return audit_event


def evaluate_render_guardrail(
    *,
    request_id: str,
    workspace_id: str,
    actor_id: str,
    payload_size_bytes: int | None = None,
    payload_size_limit_bytes: int | None = None,
    page_count: int | None = None,
    max_page_count: int | None = None,
    elapsed_seconds: int | None = None,
    timeout_budget_seconds: int | None = None,
    rate_limit_remaining: int | None = None,
    quota_remaining: int | None = None,
    retry_after_seconds: int | None = None,
) -> GuardrailDecision:
    request_id = _require_non_empty(request_id, "request_id")
    workspace_id = _require_non_empty(workspace_id, "workspace_id")
    actor_id = _require_non_empty(actor_id, "actor_id")
    payload_size_bytes = _normalize_optional_non_negative_int(
        payload_size_bytes, "payload_size_bytes"
    )
    payload_size_limit_bytes = _normalize_optional_non_negative_int(
        payload_size_limit_bytes, "payload_size_limit_bytes"
    )
    page_count = _normalize_optional_non_negative_int(page_count, "page_count")
    max_page_count = _normalize_optional_non_negative_int(
        max_page_count, "max_page_count"
    )
    elapsed_seconds = _normalize_optional_non_negative_int(
        elapsed_seconds, "elapsed_seconds"
    )
    timeout_budget_seconds = _normalize_optional_non_negative_int(
        timeout_budget_seconds, "timeout_budget_seconds"
    )
    rate_limit_remaining = _normalize_optional_non_negative_int(
        rate_limit_remaining, "rate_limit_remaining"
    )
    quota_remaining = _normalize_optional_non_negative_int(
        quota_remaining, "quota_remaining"
    )
    retry_after_seconds = _normalize_optional_non_negative_int(
        retry_after_seconds, "retry_after_seconds"
    )

    if (
        payload_size_bytes is not None
        and payload_size_limit_bytes is not None
        and payload_size_bytes > payload_size_limit_bytes
    ):
        return GuardrailDecision(
            action="reject",
            status_code=413,
            reason="payload_size_exceeded",
            error_code="ERROR_PAYLOAD_TOO_LARGE",
            details={
                "payloadSizeBytes": payload_size_bytes,
                "maxPayloadSizeBytes": payload_size_limit_bytes,
            },
            audit_event=_build_guardrail_audit_event(
                request_id=request_id,
                workspace_id=workspace_id,
                actor_id=actor_id,
                endpoint=RENDER_ENDPOINT,
                result_code=413,
                decision="reject",
                reason="payload_size_exceeded",
                error_code="ERROR_PAYLOAD_TOO_LARGE",
                limit_name="payload_size_bytes",
                observed_value=payload_size_bytes,
                limit_value=payload_size_limit_bytes,
            ),
        )

    if (
        page_count is not None
        and max_page_count is not None
        and page_count > max_page_count
    ):
        return GuardrailDecision(
            action="reject",
            status_code=422,
            reason="page_count_exceeded",
            error_code="ERROR_PAGE_COUNT_LIMIT_EXCEEDED",
            details={
                "pageCount": page_count,
                "maxPageCount": max_page_count,
            },
            audit_event=_build_guardrail_audit_event(
                request_id=request_id,
                workspace_id=workspace_id,
                actor_id=actor_id,
                endpoint=RENDER_ENDPOINT,
                result_code=422,
                decision="reject",
                reason="page_count_exceeded",
                error_code="ERROR_PAGE_COUNT_LIMIT_EXCEEDED",
                limit_name="page_count",
                observed_value=page_count,
                limit_value=max_page_count,
            ),
        )

    if (
        elapsed_seconds is not None
        and timeout_budget_seconds is not None
        and elapsed_seconds > timeout_budget_seconds
    ):
        return GuardrailDecision(
            action="reject",
            status_code=408,
            reason="timeout_exceeded",
            error_code="ERROR_REQUEST_TIMEOUT",
            details={
                "elapsedSeconds": elapsed_seconds,
                "timeoutBudgetSeconds": timeout_budget_seconds,
            },
            audit_event=_build_guardrail_audit_event(
                request_id=request_id,
                workspace_id=workspace_id,
                actor_id=actor_id,
                endpoint=RENDER_ENDPOINT,
                result_code=408,
                decision="reject",
                reason="timeout_exceeded",
                error_code="ERROR_REQUEST_TIMEOUT",
                limit_name="timeout_seconds",
                observed_value=elapsed_seconds,
                limit_value=timeout_budget_seconds,
            ),
        )

    if rate_limit_remaining == 0:
        return GuardrailDecision(
            action="reject",
            status_code=429,
            reason="rate_limit_exceeded",
            error_code="ERROR_RATE_LIMIT_EXCEEDED",
            retry_after_seconds=retry_after_seconds,
            audit_event=_build_guardrail_audit_event(
                request_id=request_id,
                workspace_id=workspace_id,
                actor_id=actor_id,
                endpoint=RENDER_ENDPOINT,
                result_code=429,
                decision="reject",
                reason="rate_limit_exceeded",
                error_code="ERROR_RATE_LIMIT_EXCEEDED",
                retry_after_seconds=retry_after_seconds,
            ),
        )

    if quota_remaining == 0:
        return GuardrailDecision(
            action="reject",
            status_code=429,
            reason="quota_exceeded",
            error_code="ERROR_QUOTA_EXCEEDED",
            audit_event=_build_guardrail_audit_event(
                request_id=request_id,
                workspace_id=workspace_id,
                actor_id=actor_id,
                endpoint=RENDER_ENDPOINT,
                result_code=429,
                decision="reject",
                reason="quota_exceeded",
                error_code="ERROR_QUOTA_EXCEEDED",
            ),
        )

    return GuardrailDecision(
        action="allow",
        status_code=202,
        reason="guard_pass",
        audit_event=_build_guardrail_audit_event(
            request_id=request_id,
            workspace_id=workspace_id,
            actor_id=actor_id,
            endpoint=RENDER_ENDPOINT,
            result_code=202,
            decision="allow",
            reason="guard_pass",
        ),
    )


def build_guardrail_error_envelope(
    decision: GuardrailDecision,
    *,
    request_id: str,
) -> dict[str, object]:
    request_id = _require_non_empty(request_id, "request_id")
    if decision.action != "reject" or decision.error_code is None:
        raise RenderJobInvariantError(
            "guardrail error envelope requires a rejecting guardrail decision"
        )
    details: dict[str, object] = {"requestId": request_id}
    if decision.retry_after_seconds is not None:
        details["retryAfterSeconds"] = decision.retry_after_seconds
    if decision.details is not None:
        details.update(decision.details)
    return {
        "error": {
            "code": decision.error_code,
            "message": GUARDRAIL_ERROR_MESSAGES[decision.error_code],
            "details": details,
        }
    }


def is_active_status(status: str) -> bool:
    _assert_valid_status(status)
    return status in ACTIVE_JOB_STATUSES


def count_active_jobs_by_document(jobs: list[RenderJob]) -> dict[str, int]:
    counts: dict[str, int] = {}
    for job in jobs:
        if is_active_status(job.status):
            counts[job.document_id] = counts.get(job.document_id, 0) + 1
    return counts


def assert_single_active_job_per_document(jobs: list[RenderJob]) -> None:
    counts = count_active_jobs_by_document(jobs)
    violations = {doc_id: count for doc_id, count in counts.items() if count > 1}
    if violations:
        raise RenderJobInvariantError(
            "Single-active-job invariant violated: "
            f"duplicate active jobs detected {violations}"
        )


def evaluate_render_submit(
    jobs: list[RenderJob],
    *,
    workspace_id: str,
    document_id: str,
    endpoint: str,
    actor_id: str,
    idempotency_key_hash: str,
    request_hash: str,
    delivery_mode: str = "preview",
) -> RenderSubmitDecision:
    """Compute canonical submit behavior for a render request.

    Decision order:
    1. If there is any existing job with same idempotency key scope:
       - same request hash -> idempotent replay (reuse existing job_id)
       - different request hash -> ERROR_IDEMPOTENCY_CONFLICT
    2. Else if there is any active job on the document -> ERROR_RENDER_ALREADY_IN_PROGRESS
    3. Else -> create new job.
    """
    workspace_id = _require_non_empty(workspace_id, "workspace_id")
    document_id = _require_non_empty(document_id, "document_id")
    endpoint = _require_non_empty(endpoint, "endpoint")
    actor_id = _require_non_empty(actor_id, "actor_id")
    idempotency_key_hash = _require_non_empty(
        idempotency_key_hash, "idempotency_key_hash"
    )
    request_hash = _require_non_empty(request_hash, "request_hash")
    execution_profile = resolve_render_execution_profile(delivery_mode=delivery_mode)

    assert_single_active_job_per_document(jobs)

    scoped_jobs = [
        job
        for job in jobs
        if job.workspace_id == workspace_id
        and job.endpoint == endpoint
        and job.actor_id == actor_id
        and job.idempotency_key_hash == idempotency_key_hash
        and job.delivery_mode == execution_profile.delivery_mode
    ]

    if scoped_jobs:
        job = scoped_jobs[0]
        if job.request_hash == request_hash:
            return RenderSubmitDecision(
                action="reuse",
                job=job,
                execution_profile=execution_profile,
            )
        return RenderSubmitDecision(
            action="reject",
            job=job,
            error_code="ERROR_IDEMPOTENCY_CONFLICT",
            execution_profile=execution_profile,
        )

    active_same_doc = [
        job
        for job in jobs
        if job.document_id == document_id and is_active_status(job.status)
    ]

    if active_same_doc:
        return RenderSubmitDecision(
            action="reject",
            job=active_same_doc[0],
            error_code="ERROR_RENDER_ALREADY_IN_PROGRESS",
            execution_profile=execution_profile,
        )

    return RenderSubmitDecision(
        action="create",
        job=None,
        execution_profile=execution_profile,
    )


class InMemoryRenderJobStore:
    """Small concurrency-safe harness for contention tests."""

    def __init__(self) -> None:
        self._lock = Lock()
        self._jobs: list[RenderJob] = []
        self._guardrail_audit_events: list[dict[str, object]] = []
        self._counter = 0

    def list_jobs(self) -> list[RenderJob]:
        with self._lock:
            return list(self._jobs)

    def last_guardrail_audit_event(self) -> dict[str, object] | None:
        with self._lock:
            if not self._guardrail_audit_events:
                return None
            return dict(self._guardrail_audit_events[-1])

    def submit(
        self,
        *,
        workspace_id: str,
        document_id: str,
        endpoint: str,
        actor_id: str,
        idempotency_key_hash: str,
        request_hash: str,
        request_id: str = "req-unknown",
        payload_size_bytes: int | None = None,
        payload_size_limit_bytes: int | None = None,
        page_count: int | None = None,
        max_page_count: int | None = None,
        elapsed_seconds: int | None = None,
        timeout_budget_seconds: int | None = None,
        rate_limit_remaining: int | None = None,
        quota_remaining: int | None = None,
        retry_after_seconds: int | None = None,
        delivery_mode: str = "preview",
    ) -> RenderSubmitDecision:
        workspace_id = _require_non_empty(workspace_id, "workspace_id")
        document_id = _require_non_empty(document_id, "document_id")
        endpoint = _require_non_empty(endpoint, "endpoint")
        actor_id = _require_non_empty(actor_id, "actor_id")
        idempotency_key_hash = _require_non_empty(
            idempotency_key_hash, "idempotency_key_hash"
        )
        request_hash = _require_non_empty(request_hash, "request_hash")
        request_id = _require_non_empty(request_id, "request_id")
        execution_profile = resolve_render_execution_profile(delivery_mode=delivery_mode)

        with self._lock:
            guardrail = evaluate_render_guardrail(
                request_id=request_id,
                workspace_id=workspace_id,
                actor_id=actor_id,
                payload_size_bytes=payload_size_bytes,
                payload_size_limit_bytes=payload_size_limit_bytes,
                page_count=page_count,
                max_page_count=max_page_count,
                elapsed_seconds=elapsed_seconds,
                timeout_budget_seconds=timeout_budget_seconds,
                rate_limit_remaining=rate_limit_remaining,
                quota_remaining=quota_remaining,
                retry_after_seconds=retry_after_seconds,
            )
            if guardrail.audit_event is not None:
                self._guardrail_audit_events.append(guardrail.audit_event)
            if guardrail.action != "allow":
                build_guardrail_error_envelope(guardrail, request_id=request_id)
                return RenderSubmitDecision(
                    action="reject",
                    job=None,
                    error_code=guardrail.error_code,
                    status_code=guardrail.status_code,
                    reason=guardrail.reason,
                    audit_event=guardrail.audit_event,
                    execution_profile=execution_profile,
                )

            decision = evaluate_render_submit(
                self._jobs,
                workspace_id=workspace_id,
                document_id=document_id,
                endpoint=endpoint,
                actor_id=actor_id,
                idempotency_key_hash=idempotency_key_hash,
                request_hash=request_hash,
                delivery_mode=delivery_mode,
            )

            if decision.action == "create":
                self._counter += 1
                job = RenderJob(
                    job_id=f"job-{self._counter}",
                    workspace_id=workspace_id,
                    document_id=document_id,
                    endpoint=endpoint,
                    actor_id=actor_id,
                    idempotency_key_hash=idempotency_key_hash,
                    request_hash=request_hash,
                    status="PENDING",
                    delivery_mode=execution_profile.delivery_mode,
                )
                self._jobs.append(job)
                return RenderSubmitDecision(
                    action="create",
                    job=job,
                    status_code=202,
                    reason="render_accepted",
                    audit_event=guardrail.audit_event,
                    execution_profile=execution_profile,
                )

            return decision

    def set_status(self, job_id: str, status: str) -> None:
        _assert_valid_status(status)
        with self._lock:
            updated: list[RenderJob] = []
            found = False
            for job in self._jobs:
                if job.job_id == job_id:
                    updated.append(
                        RenderJob(
                            job_id=job.job_id,
                            workspace_id=job.workspace_id,
                            document_id=job.document_id,
                            endpoint=job.endpoint,
                            actor_id=job.actor_id,
                            idempotency_key_hash=job.idempotency_key_hash,
                            request_hash=job.request_hash,
                            status=status,
                        )
                    )
                    found = True
                else:
                    updated.append(job)
            if not found:
                raise RenderJobInvariantError(f"Unknown job id '{job_id}'")
            self._jobs = updated
            assert_single_active_job_per_document(self._jobs)
