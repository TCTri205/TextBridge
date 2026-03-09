#!/usr/bin/env python3
"""GET /jobs invariant helpers for E3-S5.

This module encodes the contract-level rules for `GET /v2/jobs/{jobId}`:
- only authenticated callers inside the owning workspace/actor scope may fetch status,
- the public response model exposes canonical safe fields only,
- retry pacing stays in the `Retry-After` header instead of leaking retry internals.
"""

from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime, timezone
from threading import Lock


JOB_STATUS_ENDPOINT = "/v2/jobs/{jobId}"
RENDER_JOB_STATUSES = ("PENDING", "RUNNING", "COMPLETED", "FAILED")
ACTIVE_JOB_STATUSES = {"PENDING", "RUNNING"}
TERMINAL_JOB_STATUSES = {"COMPLETED", "FAILED"}
BLOCKED_PUBLIC_KEY_FRAGMENTS = (
    "workerlease",
    "leasetoken",
    "retrytrace",
    "retryhistory",
    "retrydetails",
    "retryinternal",
    "attemptcount",
    "maxattempts",
    "nextretry",
    "budgetpressure",
    "memorypressure",
    "providertrace",
    "rawprovider",
    "rawresponse",
    "internal",
)


class JobStatusInvariantError(ValueError):
    """Raised when job-status inputs violate the public contract."""


@dataclass(frozen=True)
class RenderJobStatusRecord:
    job_id: str
    workspace_id: str
    actor_id: str
    status: str
    claim_version: int
    progress: int
    document_id: str | None = None
    snapshot_id: str | None = None
    result_url: str | None = None
    warnings: list[dict[str, object]] | None = None
    fallback_applied: bool | None = None
    fallback_reason: str | None = None
    deterministic_manifest: dict[str, object] | None = None
    operator_metadata: dict[str, object] | None = None
    error: dict[str, object] | None = None
    retry_after_seconds: int | None = None
    worker_lease_token: str | None = None
    retry_trace: list[dict[str, object]] | None = None
    budget_pressure: str | None = None
    memory_pressure: str | None = None


@dataclass(frozen=True)
class JobLookupDecision:
    action: str
    status_code: int
    reason: str
    job: RenderJobStatusRecord | None = None
    response: dict[str, object] | None = None


def _require_non_empty(value: str, field_name: str) -> str:
    if not isinstance(value, str):
        raise JobStatusInvariantError(f"{field_name} must be a string")
    normalized = value.strip()
    if not normalized:
        raise JobStatusInvariantError(f"{field_name} must be non-empty")
    return normalized


def _normalize_optional_string(value: str | None, field_name: str) -> str | None:
    if value is None:
        return None
    return _require_non_empty(value, field_name)


def _require_non_negative_int(value: int, field_name: str) -> int:
    if not isinstance(value, int):
        raise JobStatusInvariantError(f"{field_name} must be an integer")
    if value < 0:
        raise JobStatusInvariantError(f"{field_name} must be >= 0")
    return value


def _normalize_optional_positive_int(value: int | None, field_name: str) -> int | None:
    if value is None:
        return None
    value = _require_non_negative_int(value, field_name)
    if value <= 0:
        raise JobStatusInvariantError(f"{field_name} must be > 0")
    return value


def _require_render_job_status(status: str) -> str:
    status = _require_non_empty(status, "status").upper()
    if status not in RENDER_JOB_STATUSES:
        raise JobStatusInvariantError(
            f"Unknown render job status '{status}'. Allowed: {list(RENDER_JOB_STATUSES)}"
        )
    return status


def _normalize_optional_mapping(
    value: dict[str, object] | None,
    field_name: str,
) -> dict[str, object] | None:
    if value is None:
        return None
    if not isinstance(value, dict):
        raise JobStatusInvariantError(f"{field_name} must be a dict")
    return dict(value)


def _normalize_optional_object_list(
    value: list[dict[str, object]] | None,
    field_name: str,
) -> list[dict[str, object]] | None:
    if value is None:
        return None
    if not isinstance(value, list):
        raise JobStatusInvariantError(f"{field_name} must be a list")
    normalized: list[dict[str, object]] = []
    for index, item in enumerate(value):
        if not isinstance(item, dict):
            raise JobStatusInvariantError(f"{field_name}[{index}] must be an object")
        normalized.append(dict(item))
    return normalized


def build_job_status_envelope(
    job: RenderJobStatusRecord,
    *,
    request_id: str,
    timestamp: str | None = None,
    include_operator_metadata: bool = False,
) -> dict[str, object]:
    request_id = _require_non_empty(request_id, "request_id")
    timestamp = (
        _require_non_empty(timestamp, "timestamp")
        if timestamp is not None
        else datetime.now(timezone.utc).isoformat()
    )

    payload: dict[str, object] = {
        "jobId": _require_non_empty(job.job_id, "job_id"),
        "status": _require_render_job_status(job.status),
        "claimVersion": _require_non_negative_int(job.claim_version, "claim_version"),
        "progress": _require_non_negative_int(job.progress, "progress"),
    }
    if payload["progress"] > 100:
        raise JobStatusInvariantError("progress must be <= 100")
    if job.document_id is not None:
        payload["documentId"] = _require_non_empty(job.document_id, "document_id")
    if job.snapshot_id is not None:
        payload["snapshotId"] = _require_non_empty(job.snapshot_id, "snapshot_id")
    if job.result_url is not None:
        payload["resultUrl"] = _require_non_empty(job.result_url, "result_url")
    if job.warnings is not None:
        payload["warnings"] = _normalize_optional_object_list(job.warnings, "warnings")
    if job.fallback_applied is not None:
        if not isinstance(job.fallback_applied, bool):
            raise JobStatusInvariantError("fallback_applied must be a bool")
        payload["fallbackApplied"] = job.fallback_applied
    if job.fallback_reason is not None:
        payload["fallbackReason"] = _require_non_empty(
            job.fallback_reason, "fallback_reason"
        )
    if job.deterministic_manifest is not None:
        payload["deterministicManifest"] = _normalize_optional_mapping(
            job.deterministic_manifest,
            "deterministic_manifest",
        )
    if include_operator_metadata and job.operator_metadata is not None:
        payload["operatorMetadata"] = _normalize_optional_mapping(
            job.operator_metadata,
            "operator_metadata",
        )
    if job.error is not None:
        payload["error"] = _normalize_optional_mapping(job.error, "error")

    envelope = {
        "data": payload,
        "meta": {
            "requestId": request_id,
            "timestamp": timestamp,
        },
    }
    assert_public_job_status_response_safe(envelope)
    return envelope


def build_job_status_response(
    job: RenderJobStatusRecord,
    *,
    request_id: str,
    timestamp: str | None = None,
    include_operator_metadata: bool = False,
) -> dict[str, object]:
    status = _require_render_job_status(job.status)
    retry_after_seconds = _normalize_optional_positive_int(
        job.retry_after_seconds,
        "retry_after_seconds",
    )
    headers: dict[str, str] = {}
    if status in ACTIVE_JOB_STATUSES and retry_after_seconds is not None:
        headers["Retry-After"] = str(retry_after_seconds)

    body = build_job_status_envelope(
        job,
        request_id=request_id,
        timestamp=timestamp,
        include_operator_metadata=include_operator_metadata,
    )
    return {
        "status_code": 200,
        "headers": headers,
        "body": body,
    }


def assert_public_job_status_response_safe(payload: dict[str, object]) -> None:
    if not isinstance(payload, dict):
        raise JobStatusInvariantError("payload must be a dict")
    _walk_public_payload(payload, path="payload")


def _walk_public_payload(value: object, *, path: str) -> None:
    if isinstance(value, dict):
        for key, nested in value.items():
            if not isinstance(key, str):
                raise JobStatusInvariantError(f"{path} keys must be strings")
            normalized = key.replace("_", "").replace("-", "").lower()
            if any(fragment in normalized for fragment in BLOCKED_PUBLIC_KEY_FRAGMENTS):
                raise JobStatusInvariantError(
                    f"{path}.{key} is internal-only and must not be public"
                )
            _walk_public_payload(nested, path=f"{path}.{key}")
        return
    if isinstance(value, list):
        for index, item in enumerate(value):
            _walk_public_payload(item, path=f"{path}[{index}]")
        return
    if isinstance(value, (str, int, float, bool)) or value is None:
        return
    raise JobStatusInvariantError(
        f"{path} contains unsupported value type {type(value).__name__}"
    )


def evaluate_job_lookup(
    job: RenderJobStatusRecord | None,
    *,
    workspace_id: str,
    actor_id: str,
    authenticated: bool,
) -> JobLookupDecision:
    workspace_id = _require_non_empty(workspace_id, "workspace_id")
    actor_id = _require_non_empty(actor_id, "actor_id")

    if not authenticated:
        return JobLookupDecision(
            action="reject",
            status_code=401,
            reason="unauthenticated",
            job=job,
        )

    if job is None:
        return JobLookupDecision(
            action="reject",
            status_code=404,
            reason="job_not_found",
            job=None,
        )

    if job.workspace_id != workspace_id or job.actor_id != actor_id:
        return JobLookupDecision(
            action="reject",
            status_code=403,
            reason="forbidden_scope",
            job=job,
        )

    return JobLookupDecision(
        action="accept",
        status_code=200,
        reason="job_status_available",
        job=job,
    )


class InMemoryJobStatusStore:
    """Small stateful harness for job-status contract tests."""

    def __init__(self) -> None:
        self._lock = Lock()
        self._jobs: dict[str, RenderJobStatusRecord] = {}

    def register_job(
        self,
        *,
        job_id: str,
        workspace_id: str,
        actor_id: str,
        status: str,
        claim_version: int,
        progress: int,
        document_id: str | None = None,
        snapshot_id: str | None = None,
        result_url: str | None = None,
        warnings: list[dict[str, object]] | None = None,
        fallback_applied: bool | None = None,
        fallback_reason: str | None = None,
        deterministic_manifest: dict[str, object] | None = None,
        operator_metadata: dict[str, object] | None = None,
        error: dict[str, object] | None = None,
        retry_after_seconds: int | None = None,
        worker_lease_token: str | None = None,
        retry_trace: list[dict[str, object]] | None = None,
        budget_pressure: str | None = None,
        memory_pressure: str | None = None,
    ) -> RenderJobStatusRecord:
        job_id = _require_non_empty(job_id, "job_id")

        with self._lock:
            if job_id in self._jobs:
                raise JobStatusInvariantError(f"Duplicate job id '{job_id}'")
            job = RenderJobStatusRecord(
                job_id=job_id,
                workspace_id=_require_non_empty(workspace_id, "workspace_id"),
                actor_id=_require_non_empty(actor_id, "actor_id"),
                status=_require_render_job_status(status),
                claim_version=_require_non_negative_int(
                    claim_version,
                    "claim_version",
                ),
                progress=_require_non_negative_int(progress, "progress"),
                document_id=_normalize_optional_string(document_id, "document_id"),
                snapshot_id=_normalize_optional_string(snapshot_id, "snapshot_id"),
                result_url=_normalize_optional_string(result_url, "result_url"),
                warnings=_normalize_optional_object_list(warnings, "warnings"),
                fallback_applied=fallback_applied,
                fallback_reason=_normalize_optional_string(
                    fallback_reason,
                    "fallback_reason",
                ),
                deterministic_manifest=_normalize_optional_mapping(
                    deterministic_manifest,
                    "deterministic_manifest",
                ),
                operator_metadata=_normalize_optional_mapping(
                    operator_metadata,
                    "operator_metadata",
                ),
                error=_normalize_optional_mapping(error, "error"),
                retry_after_seconds=_normalize_optional_positive_int(
                    retry_after_seconds,
                    "retry_after_seconds",
                ),
                worker_lease_token=_normalize_optional_string(
                    worker_lease_token,
                    "worker_lease_token",
                ),
                retry_trace=_normalize_optional_object_list(
                    retry_trace,
                    "retry_trace",
                ),
                budget_pressure=_normalize_optional_string(
                    budget_pressure,
                    "budget_pressure",
                ),
                memory_pressure=_normalize_optional_string(
                    memory_pressure,
                    "memory_pressure",
                ),
            )
            if job.progress > 100:
                raise JobStatusInvariantError("progress must be <= 100")
            self._jobs[job_id] = job
            return job

    def get_job(self, job_id: str) -> RenderJobStatusRecord:
        job_id = _require_non_empty(job_id, "job_id")
        try:
            return self._jobs[job_id]
        except KeyError as exc:
            raise JobStatusInvariantError(f"Unknown job id '{job_id}'") from exc

    def fetch_status(
        self,
        *,
        job_id: str,
        workspace_id: str,
        actor_id: str,
        authenticated: bool,
        request_id: str,
        timestamp: str | None = None,
        include_operator_metadata: bool = False,
    ) -> JobLookupDecision:
        job_id = _require_non_empty(job_id, "job_id")
        request_id = _require_non_empty(request_id, "request_id")

        with self._lock:
            job = self._jobs.get(job_id)
            decision = evaluate_job_lookup(
                job,
                workspace_id=workspace_id,
                actor_id=actor_id,
                authenticated=authenticated,
            )
            if decision.action != "accept" or decision.job is None:
                return decision

            response = build_job_status_response(
                decision.job,
                request_id=request_id,
                timestamp=timestamp,
                include_operator_metadata=include_operator_metadata,
            )
            return JobLookupDecision(
                action="accept",
                status_code=200,
                reason="job_status_available",
                job=decision.job,
                response=response,
            )
