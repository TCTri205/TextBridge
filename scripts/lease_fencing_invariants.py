#!/usr/bin/env python3
"""Lease/reaper fencing helpers for E2-S5.

This module captures the persistence-side invariants for render job ownership:
- lease/reaper migration fields and indexes,
- monotonic claim_version updates on claim/reclaim,
- heartbeat and terminal writes gated by the latest lease token/version,
- stale worker completion rejection after lease reclaim.
"""

from __future__ import annotations

from dataclasses import dataclass, replace
from threading import Lock


RENDER_JOB_STATUSES = ("PENDING", "RUNNING", "COMPLETED", "FAILED")
TERMINAL_JOB_STATUSES = {"COMPLETED", "FAILED"}

RENDER_JOB_LEASE_MIGRATION_STATEMENTS = (
    """
ALTER TABLE render_jobs
  ADD COLUMN IF NOT EXISTS lease_expires_at timestamptz,
  ADD COLUMN IF NOT EXISTS last_heartbeat_at timestamptz,
  ADD COLUMN IF NOT EXISTS worker_lease_token text,
  ADD COLUMN IF NOT EXISTS claim_version bigint NOT NULL DEFAULT 0,
  ADD COLUMN IF NOT EXISTS terminal_written_at timestamptz,
  ADD COLUMN IF NOT EXISTS last_claimed_at timestamptz;
""".strip(),
    """
CREATE INDEX IF NOT EXISTS idx_render_jobs_status_lease
ON render_jobs(status, lease_expires_at);
""".strip(),
    """
CREATE INDEX IF NOT EXISTS idx_render_jobs_fencing
ON render_jobs(id, claim_version, worker_lease_token);
""".strip(),
)


class LeaseFencingError(ValueError):
    """Raised when lease fencing inputs are malformed."""


@dataclass(frozen=True)
class LeaseConflictDetails:
    expected_claim_version: int
    provided_claim_version: int
    expected_worker_lease_token: str | None
    provided_worker_lease_token: str | None


@dataclass(frozen=True)
class LeaseTrackedJob:
    job_id: str
    status: str = "PENDING"
    lease_expires_at: int | None = None
    last_heartbeat_at: int | None = None
    worker_lease_token: str | None = None
    claim_version: int = 0
    attempt_count: int = 0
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
class LeaseWriteDecision:
    action: str
    job: LeaseTrackedJob
    accepted: bool
    reason_code: str | None = None
    conflict: LeaseConflictDetails | None = None


def _require_non_empty(value: str, field_name: str) -> str:
    if not isinstance(value, str):
        raise LeaseFencingError(f"{field_name} must be a string")
    normalized = value.strip()
    if not normalized:
        raise LeaseFencingError(f"{field_name} must be non-empty")
    return normalized


def _require_non_negative_int(value: int, field_name: str) -> int:
    if not isinstance(value, int):
        raise LeaseFencingError(f"{field_name} must be an integer")
    if value < 0:
        raise LeaseFencingError(f"{field_name} must be >= 0")
    return value


def _require_positive_int(value: int, field_name: str) -> int:
    value = _require_non_negative_int(value, field_name)
    if value <= 0:
        raise LeaseFencingError(f"{field_name} must be > 0")
    return value


def _assert_valid_status(status: str) -> None:
    if status not in RENDER_JOB_STATUSES:
        raise LeaseFencingError(
            f"Unknown render job status '{status}'. Allowed: {list(RENDER_JOB_STATUSES)}"
        )


def build_render_job_lease_migration_sql() -> str:
    return "\n\n".join(RENDER_JOB_LEASE_MIGRATION_STATEMENTS)


def validate_render_job_lease_migration(sql: str) -> None:
    if not isinstance(sql, str):
        raise LeaseFencingError("sql must be a string")
    required_fragments = (
        "lease_expires_at",
        "last_heartbeat_at",
        "worker_lease_token",
        "claim_version bigint NOT NULL DEFAULT 0",
        "idx_render_jobs_status_lease",
        "idx_render_jobs_fencing",
    )
    missing = [fragment for fragment in required_fragments if fragment not in sql]
    if missing:
        raise LeaseFencingError(
            "render_jobs lease migration is missing required fragments: "
            f"{missing}"
        )


def is_lease_expired(job: LeaseTrackedJob, *, now: int) -> bool:
    _assert_valid_status(job.status)
    now = _require_non_negative_int(now, "now")
    if job.lease_expires_at is None:
        return False
    return job.lease_expires_at <= now


def _make_conflict(
    job: LeaseTrackedJob,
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


def _reject(
    job: LeaseTrackedJob,
    *,
    reason_code: str,
    conflict: LeaseConflictDetails | None = None,
) -> LeaseWriteDecision:
    return LeaseWriteDecision(
        action="reject",
        job=job,
        accepted=False,
        reason_code=reason_code,
        conflict=conflict,
    )


def claim_pending_job(
    job: LeaseTrackedJob,
    *,
    worker_lease_token: str,
    now: int,
    lease_ttl_sec: int,
) -> LeaseWriteDecision:
    _assert_valid_status(job.status)
    worker_lease_token = _require_non_empty(
        worker_lease_token, "worker_lease_token"
    )
    now = _require_non_negative_int(now, "now")
    lease_ttl_sec = _require_positive_int(lease_ttl_sec, "lease_ttl_sec")

    if job.status != "PENDING":
        return _reject(job, reason_code="job_not_pending")

    claimed = replace(
        job,
        status="RUNNING",
        lease_expires_at=now + lease_ttl_sec,
        last_heartbeat_at=now,
        worker_lease_token=worker_lease_token,
        claim_version=job.claim_version + 1,
        last_claimed_at=now,
    )
    return LeaseWriteDecision(action="claim", job=claimed, accepted=True)


def reclaim_expired_job(
    job: LeaseTrackedJob,
    *,
    worker_lease_token: str,
    now: int,
    lease_ttl_sec: int,
) -> LeaseWriteDecision:
    _assert_valid_status(job.status)
    worker_lease_token = _require_non_empty(
        worker_lease_token, "worker_lease_token"
    )
    now = _require_non_negative_int(now, "now")
    lease_ttl_sec = _require_positive_int(lease_ttl_sec, "lease_ttl_sec")

    if job.status != "RUNNING":
        return _reject(job, reason_code="job_not_running")
    if job.terminal_written_at is not None:
        return _reject(job, reason_code="terminal_state_already_written")
    if not is_lease_expired(job, now=now):
        return _reject(job, reason_code="lease_not_expired")

    reclaimed = replace(
        job,
        lease_expires_at=now + lease_ttl_sec,
        last_heartbeat_at=now,
        worker_lease_token=worker_lease_token,
        claim_version=job.claim_version + 1,
        last_claimed_at=now,
    )
    return LeaseWriteDecision(action="reclaim", job=reclaimed, accepted=True)


def request_job_abort(
    job: LeaseTrackedJob,
    *,
    now: int,
    reason: str,
) -> LeaseWriteDecision:
    _assert_valid_status(job.status)
    now = _require_non_negative_int(now, "now")
    reason = _require_non_empty(reason, "reason")

    if job.status in TERMINAL_JOB_STATUSES or job.terminal_written_at is not None:
        return _reject(job, reason_code="terminal_state_already_written")

    aborted = replace(
        job,
        abort_requested_at=now,
        abort_reason=reason,
    )
    return LeaseWriteDecision(action="request_abort", job=aborted, accepted=True)


def heartbeat_job(
    job: LeaseTrackedJob,
    *,
    worker_lease_token: str,
    claim_version: int,
    now: int,
    lease_ttl_sec: int,
) -> LeaseWriteDecision:
    _assert_valid_status(job.status)
    worker_lease_token = _require_non_empty(
        worker_lease_token, "worker_lease_token"
    )
    claim_version = _require_non_negative_int(claim_version, "claim_version")
    now = _require_non_negative_int(now, "now")
    lease_ttl_sec = _require_positive_int(lease_ttl_sec, "lease_ttl_sec")

    if job.status != "RUNNING":
        return _reject(job, reason_code="job_not_running")
    if job.terminal_written_at is not None:
        return _reject(job, reason_code="terminal_state_already_written")

    conflict = _make_conflict(
        job,
        worker_lease_token=worker_lease_token,
        claim_version=claim_version,
    )
    if conflict is not None:
        return _reject(
            job,
            reason_code="stale_owner_rejected",
            conflict=conflict,
        )

    refreshed = replace(
        job,
        last_heartbeat_at=now,
        lease_expires_at=now + lease_ttl_sec,
    )
    return LeaseWriteDecision(action="heartbeat", job=refreshed, accepted=True)


def write_terminal_state(
    job: LeaseTrackedJob,
    *,
    worker_lease_token: str,
    claim_version: int,
    terminal_status: str,
    now: int,
    result_url: str | None = None,
    error_code: str | None = None,
) -> LeaseWriteDecision:
    _assert_valid_status(job.status)
    worker_lease_token = _require_non_empty(
        worker_lease_token, "worker_lease_token"
    )
    claim_version = _require_non_negative_int(claim_version, "claim_version")
    now = _require_non_negative_int(now, "now")
    _assert_valid_status(terminal_status)
    if terminal_status not in TERMINAL_JOB_STATUSES:
        raise LeaseFencingError("terminal_status must be COMPLETED or FAILED")
    if result_url is not None:
        result_url = _require_non_empty(result_url, "result_url")
    if error_code is not None:
        error_code = _require_non_empty(error_code, "error_code")

    if job.status != "RUNNING":
        return _reject(job, reason_code="job_not_running")
    if job.terminal_written_at is not None or job.status in TERMINAL_JOB_STATUSES:
        return _reject(job, reason_code="terminal_state_already_written")

    conflict = _make_conflict(
        job,
        worker_lease_token=worker_lease_token,
        claim_version=claim_version,
    )
    if conflict is not None:
        return _reject(
            job,
            reason_code="stale_owner_rejected",
            conflict=conflict,
        )

    terminal = replace(
        job,
        status=terminal_status,
        terminal_written_at=now,
        last_heartbeat_at=now,
        result_url=result_url,
        error_code=error_code,
        lease_expires_at=None,
    )
    return LeaseWriteDecision(action="write_terminal", job=terminal, accepted=True)


def reconcile_recovery_failure(
    job: LeaseTrackedJob,
    *,
    worker_lease_token: str,
    claim_version: int,
    now: int,
    error_code: str | None = None,
) -> LeaseWriteDecision:
    """Converge abort/partial-failure paths to one canonical FAILED outcome.

    This keeps public job states unchanged while guaranteeing:
    - the latest owner performs the terminal write,
    - in-flight ownership is invalidated after reconciliation,
    - snapshot/document reconciliation checkpoints are marked complete.
    """

    _assert_valid_status(job.status)
    worker_lease_token = _require_non_empty(
        worker_lease_token, "worker_lease_token"
    )
    claim_version = _require_non_negative_int(claim_version, "claim_version")
    now = _require_non_negative_int(now, "now")
    normalized_error_code = (
        _require_non_empty(error_code, "error_code") if error_code is not None else None
    )

    if job.status != "RUNNING":
        return _reject(job, reason_code="job_not_running")
    if job.terminal_written_at is not None or job.status in TERMINAL_JOB_STATUSES:
        return _reject(job, reason_code="terminal_state_already_written")

    conflict = _make_conflict(
        job,
        worker_lease_token=worker_lease_token,
        claim_version=claim_version,
    )
    if conflict is not None:
        return _reject(
            job,
            reason_code="stale_owner_rejected",
            conflict=conflict,
        )

    reconciled = replace(
        job,
        status="FAILED",
        terminal_written_at=now,
        last_heartbeat_at=now,
        lease_expires_at=None,
        error_code=normalized_error_code
        or ("ERROR_RENDER_ABORTED" if job.abort_requested_at is not None else "ERROR_RENDER_RECOVERY_FAILED"),
        cleanup_released_at=now,
        snapshot_reconciled=True,
        document_reconciled=True,
    )
    return LeaseWriteDecision(action="recover_failure", job=reconciled, accepted=True)


class InMemoryLeaseJobStore:
    """Small stateful harness for lease/reaper contention checks."""

    def __init__(self) -> None:
        self._lock = Lock()
        self._jobs: dict[str, LeaseTrackedJob] = {}

    def create_job(self, job_id: str) -> LeaseTrackedJob:
        job_id = _require_non_empty(job_id, "job_id")
        with self._lock:
            if job_id in self._jobs:
                raise LeaseFencingError(f"Duplicate job id '{job_id}'")
            job = LeaseTrackedJob(job_id=job_id)
            self._jobs[job_id] = job
            return job

    def _get_job_unlocked(self, job_id: str) -> LeaseTrackedJob:
        try:
            return self._jobs[job_id]
        except KeyError as exc:
            raise LeaseFencingError(f"Unknown job id '{job_id}'") from exc

    def get_job(self, job_id: str) -> LeaseTrackedJob:
        with self._lock:
            return self._get_job_unlocked(job_id)

    def _apply(self, job_id: str, decision: LeaseWriteDecision) -> LeaseWriteDecision:
        if decision.accepted:
            self._jobs[job_id] = decision.job
        return decision

    def claim(
        self,
        job_id: str,
        *,
        worker_lease_token: str,
        now: int,
        lease_ttl_sec: int,
    ) -> LeaseWriteDecision:
        with self._lock:
            job = self._get_job_unlocked(job_id)
            decision = claim_pending_job(
                job,
                worker_lease_token=worker_lease_token,
                now=now,
                lease_ttl_sec=lease_ttl_sec,
            )
            return self._apply(job_id, decision)

    def reclaim(
        self,
        job_id: str,
        *,
        worker_lease_token: str,
        now: int,
        lease_ttl_sec: int,
    ) -> LeaseWriteDecision:
        with self._lock:
            job = self._get_job_unlocked(job_id)
            decision = reclaim_expired_job(
                job,
                worker_lease_token=worker_lease_token,
                now=now,
                lease_ttl_sec=lease_ttl_sec,
            )
            return self._apply(job_id, decision)

    def heartbeat(
        self,
        job_id: str,
        *,
        worker_lease_token: str,
        claim_version: int,
        now: int,
        lease_ttl_sec: int,
    ) -> LeaseWriteDecision:
        with self._lock:
            job = self._get_job_unlocked(job_id)
            decision = heartbeat_job(
                job,
                worker_lease_token=worker_lease_token,
                claim_version=claim_version,
                now=now,
                lease_ttl_sec=lease_ttl_sec,
            )
            return self._apply(job_id, decision)

    def abort(
        self,
        job_id: str,
        *,
        now: int,
        reason: str,
    ) -> LeaseWriteDecision:
        with self._lock:
            job = self._get_job_unlocked(job_id)
            decision = request_job_abort(
                job,
                now=now,
                reason=reason,
            )
            return self._apply(job_id, decision)

    def complete(
        self,
        job_id: str,
        *,
        worker_lease_token: str,
        claim_version: int,
        now: int,
        result_url: str,
    ) -> LeaseWriteDecision:
        with self._lock:
            job = self._get_job_unlocked(job_id)
            decision = write_terminal_state(
                job,
                worker_lease_token=worker_lease_token,
                claim_version=claim_version,
                terminal_status="COMPLETED",
                now=now,
                result_url=result_url,
            )
            return self._apply(job_id, decision)

    def fail(
        self,
        job_id: str,
        *,
        worker_lease_token: str,
        claim_version: int,
        now: int,
        error_code: str,
    ) -> LeaseWriteDecision:
        with self._lock:
            job = self._get_job_unlocked(job_id)
            decision = write_terminal_state(
                job,
                worker_lease_token=worker_lease_token,
                claim_version=claim_version,
                terminal_status="FAILED",
                now=now,
                error_code=error_code,
            )
            return self._apply(job_id, decision)

    def recover_failure(
        self,
        job_id: str,
        *,
        worker_lease_token: str,
        claim_version: int,
        now: int,
        error_code: str | None = None,
    ) -> LeaseWriteDecision:
        with self._lock:
            job = self._get_job_unlocked(job_id)
            decision = reconcile_recovery_failure(
                job,
                worker_lease_token=worker_lease_token,
                claim_version=claim_version,
                now=now,
                error_code=error_code,
            )
            return self._apply(job_id, decision)
