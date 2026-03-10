#!/usr/bin/env python3
"""Deterministic cache policy helpers for E5-S5.

This repo-local slice models the story boundary for:
- canonical artifact-cache key construction,
- workspace-scoped lookup/admission and stale-cache bypass,
- TTL floors for preview/export artifacts,
- deterministic workspace-quota eviction decisions.
"""

from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime, timedelta, timezone


PREVIEW_TTL_HOURS = 24
EXPORT_TTL_HOURS = 72
PREVIEW_ARTIFACT_TYPES = frozenset({"preview", "stage3-mask", "stage4-preview"})
EXPORT_ARTIFACT_TYPES = frozenset({"export", "stage4-render"})


class CachePolicyInvariantError(ValueError):
    """Raised when cache-policy inputs violate the story contract."""


@dataclass(frozen=True)
class CacheEntry:
    workspace_id: str
    snapshot_id: str
    block_id: str
    render_mode: str
    quality_mode: str
    artifact_type: str
    algo_version: str
    layout_policy_version: str
    inpaint_policy_version: str
    artifact_bytes: int
    created_at: datetime
    expires_at: datetime
    last_accessed_at: datetime

    @property
    def cache_key(self) -> str:
        return build_canonical_cache_key(
            snapshot_id=self.snapshot_id,
            block_id=self.block_id,
            render_mode=self.render_mode,
            quality_mode=self.quality_mode,
            artifact_type=self.artifact_type,
            algo_version=self.algo_version,
        )

    @property
    def qualified_cache_key(self) -> str:
        return qualify_workspace_cache_key(self.workspace_id, self.cache_key)


@dataclass(frozen=True)
class CacheLookupDecision:
    status: str
    qualified_cache_key: str
    bypass_reason: str | None


@dataclass(frozen=True)
class CacheWriteDecision:
    status: str
    qualified_cache_key: str
    expires_at: datetime
    evicted_cache_keys: tuple[str, ...]
    eviction_count: int
    workspace_usage_bytes: int
    bypass_reason: str | None = None

    def to_payload(self) -> dict[str, object]:
        return {
            "status": self.status,
            "qualifiedCacheKey": self.qualified_cache_key,
            "expiresAt": self.expires_at.isoformat(),
            "evictedCacheKeys": list(self.evicted_cache_keys),
            "cacheEvictionCount": self.eviction_count,
            "workspaceUsageBytes": self.workspace_usage_bytes,
            "bypassReason": self.bypass_reason,
        }


def _require_non_empty(value: object, field_name: str) -> str:
    if not isinstance(value, str):
        raise CachePolicyInvariantError(f"{field_name} must be a string")
    normalized = value.strip()
    if not normalized:
        raise CachePolicyInvariantError(f"{field_name} must be non-empty")
    return normalized


def _require_positive_int(value: object, field_name: str) -> int:
    if isinstance(value, bool) or not isinstance(value, int):
        raise CachePolicyInvariantError(f"{field_name} must be an int")
    if value <= 0:
        raise CachePolicyInvariantError(f"{field_name} must be > 0")
    return value


def _require_datetime(value: object, field_name: str) -> datetime:
    if not isinstance(value, datetime):
        raise CachePolicyInvariantError(f"{field_name} must be a datetime")
    if value.tzinfo is None:
        raise CachePolicyInvariantError(f"{field_name} must be timezone-aware")
    return value.astimezone(timezone.utc)


def build_canonical_cache_key(
    *,
    snapshot_id: object,
    block_id: object,
    render_mode: object,
    quality_mode: object,
    artifact_type: object,
    algo_version: object,
) -> str:
    return ":".join(
        (
            _require_non_empty(snapshot_id, "snapshot_id"),
            _require_non_empty(block_id, "block_id"),
            _require_non_empty(render_mode, "render_mode"),
            _require_non_empty(quality_mode, "quality_mode"),
            _require_non_empty(artifact_type, "artifact_type"),
            _require_non_empty(algo_version, "algo_version"),
        )
    )


def qualify_workspace_cache_key(workspace_id: object, cache_key: object) -> str:
    return (
        f"{_require_non_empty(workspace_id, 'workspace_id')}:"
        f"{_require_non_empty(cache_key, 'cache_key')}"
    )


def minimum_ttl_hours(*, artifact_type: object) -> int:
    normalized_type = _require_non_empty(artifact_type, "artifact_type")
    if normalized_type in PREVIEW_ARTIFACT_TYPES:
        return PREVIEW_TTL_HOURS
    if normalized_type in EXPORT_ARTIFACT_TYPES:
        return EXPORT_TTL_HOURS
    raise CachePolicyInvariantError(
        "artifact_type must map to preview or export cache policy"
    )


def compute_expiry(
    *,
    artifact_type: object,
    now: object,
    requested_ttl_hours: object | None = None,
) -> datetime:
    issued_at = _require_datetime(now, "now")
    ttl_floor_hours = minimum_ttl_hours(artifact_type=artifact_type)
    if requested_ttl_hours is None:
        ttl_hours = ttl_floor_hours
    else:
        ttl_hours = _require_positive_int(requested_ttl_hours, "requested_ttl_hours")
        ttl_hours = max(ttl_floor_hours, ttl_hours)
    return issued_at + timedelta(hours=ttl_hours)


def normalize_cache_entry(payload: object) -> CacheEntry:
    if not isinstance(payload, dict):
        raise CachePolicyInvariantError("cache entry must be a dict")
    return CacheEntry(
        workspace_id=_require_non_empty(payload.get("workspace_id"), "workspace_id"),
        snapshot_id=_require_non_empty(payload.get("snapshot_id"), "snapshot_id"),
        block_id=_require_non_empty(payload.get("block_id"), "block_id"),
        render_mode=_require_non_empty(payload.get("render_mode"), "render_mode"),
        quality_mode=_require_non_empty(payload.get("quality_mode"), "quality_mode"),
        artifact_type=_require_non_empty(payload.get("artifact_type"), "artifact_type"),
        algo_version=_require_non_empty(payload.get("algo_version"), "algo_version"),
        layout_policy_version=_require_non_empty(
            payload.get("layout_policy_version"),
            "layout_policy_version",
        ),
        inpaint_policy_version=_require_non_empty(
            payload.get("inpaint_policy_version"),
            "inpaint_policy_version",
        ),
        artifact_bytes=_require_positive_int(
            payload.get("artifact_bytes"),
            "artifact_bytes",
        ),
        created_at=_require_datetime(payload.get("created_at"), "created_at"),
        expires_at=_require_datetime(payload.get("expires_at"), "expires_at"),
        last_accessed_at=_require_datetime(
            payload.get("last_accessed_at"),
            "last_accessed_at",
        ),
    )


def evaluate_cache_lookup(
    candidate_entry: object | None,
    *,
    workspace_id: object,
    snapshot_id: object,
    block_id: object,
    render_mode: object,
    quality_mode: object,
    artifact_type: object,
    algo_version: object,
    layout_policy_version: object,
    inpaint_policy_version: object,
    now: object,
) -> CacheLookupDecision:
    canonical_key = build_canonical_cache_key(
        snapshot_id=snapshot_id,
        block_id=block_id,
        render_mode=render_mode,
        quality_mode=quality_mode,
        artifact_type=artifact_type,
        algo_version=algo_version,
    )
    qualified_key = qualify_workspace_cache_key(workspace_id, canonical_key)
    issued_at = _require_datetime(now, "now")
    required_layout = _require_non_empty(
        layout_policy_version,
        "layout_policy_version",
    )
    required_inpaint = _require_non_empty(
        inpaint_policy_version,
        "inpaint_policy_version",
    )

    if candidate_entry is None:
        return CacheLookupDecision(
            status="miss",
            qualified_cache_key=qualified_key,
            bypass_reason="CACHE_MISS",
        )

    normalized_entry = normalize_cache_entry(candidate_entry)
    if normalized_entry.qualified_cache_key != qualified_key:
        return CacheLookupDecision(
            status="bypass",
            qualified_cache_key=qualified_key,
            bypass_reason="WORKSPACE_ISOLATION_MISMATCH",
        )
    if normalized_entry.expires_at <= issued_at:
        return CacheLookupDecision(
            status="bypass",
            qualified_cache_key=qualified_key,
            bypass_reason="CACHE_EXPIRED",
        )
    if normalized_entry.layout_policy_version != required_layout:
        return CacheLookupDecision(
            status="bypass",
            qualified_cache_key=qualified_key,
            bypass_reason="LAYOUT_POLICY_VERSION_MISMATCH",
        )
    if normalized_entry.inpaint_policy_version != required_inpaint:
        return CacheLookupDecision(
            status="bypass",
            qualified_cache_key=qualified_key,
            bypass_reason="INPAINT_POLICY_VERSION_MISMATCH",
        )
    return CacheLookupDecision(
        status="hit",
        qualified_cache_key=qualified_key,
        bypass_reason=None,
    )


def _workspace_usage_bytes(entries: tuple[CacheEntry, ...], workspace_id: str) -> int:
    return sum(
        entry.artifact_bytes for entry in entries if entry.workspace_id == workspace_id
    )


def _deterministic_eviction_order(entries: tuple[CacheEntry, ...]) -> tuple[CacheEntry, ...]:
    return tuple(
        sorted(
            entries,
            key=lambda entry: (
                entry.expires_at,
                entry.last_accessed_at,
                entry.created_at,
                entry.cache_key,
            ),
        )
    )


def plan_cache_write(
    existing_entries: object,
    *,
    workspace_id: object,
    snapshot_id: object,
    block_id: object,
    render_mode: object,
    quality_mode: object,
    artifact_type: object,
    algo_version: object,
    layout_policy_version: object,
    inpaint_policy_version: object,
    artifact_bytes: object,
    workspace_quota_bytes: object,
    now: object,
    requested_ttl_hours: object | None = None,
) -> CacheWriteDecision:
    if not isinstance(existing_entries, list):
        raise CachePolicyInvariantError("existing_entries must be a list")

    normalized_workspace = _require_non_empty(workspace_id, "workspace_id")
    incoming_artifact_bytes = _require_positive_int(artifact_bytes, "artifact_bytes")
    quota_bytes = _require_positive_int(workspace_quota_bytes, "workspace_quota_bytes")
    if incoming_artifact_bytes > quota_bytes:
        raise CachePolicyInvariantError("artifact_bytes must fit within workspace quota")

    issued_at = _require_datetime(now, "now")
    normalized_entries = tuple(normalize_cache_entry(entry) for entry in existing_entries)
    current_usage = _workspace_usage_bytes(normalized_entries, normalized_workspace)
    expires_at = compute_expiry(
        artifact_type=artifact_type,
        now=issued_at,
        requested_ttl_hours=requested_ttl_hours,
    )
    canonical_key = build_canonical_cache_key(
        snapshot_id=snapshot_id,
        block_id=block_id,
        render_mode=render_mode,
        quality_mode=quality_mode,
        artifact_type=artifact_type,
        algo_version=algo_version,
    )
    qualified_key = qualify_workspace_cache_key(normalized_workspace, canonical_key)

    if current_usage + incoming_artifact_bytes <= quota_bytes:
        return CacheWriteDecision(
            status="admit",
            qualified_cache_key=qualified_key,
            expires_at=expires_at,
            evicted_cache_keys=(),
            eviction_count=0,
            workspace_usage_bytes=current_usage + incoming_artifact_bytes,
        )

    workspace_entries = tuple(
        entry for entry in normalized_entries if entry.workspace_id == normalized_workspace
    )
    evicted_keys: list[str] = []
    reclaimed_bytes = 0
    for entry in _deterministic_eviction_order(workspace_entries):
        evicted_keys.append(entry.qualified_cache_key)
        reclaimed_bytes += entry.artifact_bytes
        if current_usage - reclaimed_bytes + incoming_artifact_bytes <= quota_bytes:
            return CacheWriteDecision(
                status="admit_after_eviction",
                qualified_cache_key=qualified_key,
                expires_at=expires_at,
                evicted_cache_keys=tuple(evicted_keys),
                eviction_count=len(evicted_keys),
                workspace_usage_bytes=current_usage - reclaimed_bytes + incoming_artifact_bytes,
            )

    return CacheWriteDecision(
        status="reject_quota",
        qualified_cache_key=qualified_key,
        expires_at=expires_at,
        evicted_cache_keys=tuple(evicted_keys),
        eviction_count=len(evicted_keys),
        workspace_usage_bytes=max(0, current_usage - reclaimed_bytes),
        bypass_reason="WORKSPACE_QUOTA_EXCEEDED",
    )
