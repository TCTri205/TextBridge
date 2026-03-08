#!/usr/bin/env python3
"""Render job concurrency/idempotency invariant helpers for E2-S3.

This module encodes business-level rules for `POST /v2/render` orchestration:
- at most one active render job (`PENDING` or `RUNNING`) per document,
- idempotent replay returns an existing job for the same scope/hash,
- conflicting idempotency key usage is rejected.
"""

from __future__ import annotations

from dataclasses import dataclass
from threading import Lock


ACTIVE_JOB_STATUSES = {"PENDING", "RUNNING"}
TERMINAL_JOB_STATUSES = {"COMPLETED", "FAILED"}
ALL_JOB_STATUSES = ACTIVE_JOB_STATUSES | TERMINAL_JOB_STATUSES


class RenderJobInvariantError(ValueError):
    """Raised when render-job lifecycle/idempotency invariants are violated."""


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


@dataclass(frozen=True)
class RenderSubmitDecision:
    action: str
    job: RenderJob | None
    error_code: str | None = None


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

    assert_single_active_job_per_document(jobs)

    scoped_jobs = [
        job
        for job in jobs
        if job.workspace_id == workspace_id
        and job.endpoint == endpoint
        and job.actor_id == actor_id
        and job.idempotency_key_hash == idempotency_key_hash
    ]

    if scoped_jobs:
        job = scoped_jobs[0]
        if job.request_hash == request_hash:
            return RenderSubmitDecision(action="reuse", job=job)
        return RenderSubmitDecision(
            action="reject",
            job=job,
            error_code="ERROR_IDEMPOTENCY_CONFLICT",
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
        )

    return RenderSubmitDecision(action="create", job=None)


class InMemoryRenderJobStore:
    """Small concurrency-safe harness for contention tests."""

    def __init__(self) -> None:
        self._lock = Lock()
        self._jobs: list[RenderJob] = []
        self._counter = 0

    def list_jobs(self) -> list[RenderJob]:
        with self._lock:
            return list(self._jobs)

    def submit(
        self,
        *,
        workspace_id: str,
        document_id: str,
        endpoint: str,
        actor_id: str,
        idempotency_key_hash: str,
        request_hash: str,
    ) -> RenderSubmitDecision:
        workspace_id = _require_non_empty(workspace_id, "workspace_id")
        document_id = _require_non_empty(document_id, "document_id")
        endpoint = _require_non_empty(endpoint, "endpoint")
        actor_id = _require_non_empty(actor_id, "actor_id")
        idempotency_key_hash = _require_non_empty(
            idempotency_key_hash, "idempotency_key_hash"
        )
        request_hash = _require_non_empty(request_hash, "request_hash")

        with self._lock:
            decision = evaluate_render_submit(
                self._jobs,
                workspace_id=workspace_id,
                document_id=document_id,
                endpoint=endpoint,
                actor_id=actor_id,
                idempotency_key_hash=idempotency_key_hash,
                request_hash=request_hash,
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
                )
                self._jobs.append(job)
                return RenderSubmitDecision(action="create", job=job)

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
