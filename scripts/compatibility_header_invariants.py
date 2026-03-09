#!/usr/bin/env python3
"""Compatibility and deprecation header helpers for E3-S13.

This module encodes the contract-evolution policy for `/v2` responses:
- every public `/v2` response emits an informational backward-safety header,
- deprecated `/v2` routes emit standard `Deprecation` and `Sunset` signals,
- success and error flows must stay deterministic under the same route policy.
"""

from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime, timezone
from email.utils import format_datetime
from threading import Lock


COMPATIBILITY_HEADER_NAME = "X-TextBridge-Compatibility"
COMPATIBILITY_POLICY_BACKWARD_SAFE = "backward-safe"
DEPRECATION_HEADER_NAME = "Deprecation"
SUNSET_HEADER_NAME = "Sunset"
LINK_HEADER_NAME = "Link"


class CompatibilityHeaderError(ValueError):
    """Raised when compatibility/deprecation header inputs are invalid."""


@dataclass(frozen=True)
class DeprecationPlan:
    deprecation_at: datetime
    sunset_at: datetime
    documentation_url: str


@dataclass(frozen=True)
class HeaderResponse:
    endpoint: str
    status_code: int
    payload: dict[str, object]
    headers: dict[str, str]


def _require_non_empty(value: str, field_name: str) -> str:
    if not isinstance(value, str):
        raise CompatibilityHeaderError(f"{field_name} must be a string")
    normalized = value.strip()
    if not normalized:
        raise CompatibilityHeaderError(f"{field_name} must be non-empty")
    return normalized


def _require_v2_endpoint(endpoint: str) -> str:
    endpoint = _require_non_empty(endpoint, "endpoint")
    if not endpoint.startswith("/v2/"):
        raise CompatibilityHeaderError(
            "compatibility header policy applies only to public `/v2/` endpoints"
        )
    return endpoint


def _require_status_code(status_code: int) -> int:
    if not isinstance(status_code, int):
        raise CompatibilityHeaderError("status_code must be an integer")
    if status_code < 100 or status_code > 599:
        raise CompatibilityHeaderError("status_code must be between 100 and 599")
    return status_code


def _normalize_datetime(value: datetime, field_name: str) -> datetime:
    if not isinstance(value, datetime):
        raise CompatibilityHeaderError(f"{field_name} must be a datetime")
    if value.tzinfo is None:
        raise CompatibilityHeaderError(f"{field_name} must be timezone-aware")
    return value.astimezone(timezone.utc)


def _require_documentation_url(documentation_url: str) -> str:
    documentation_url = _require_non_empty(documentation_url, "documentation_url")
    allowed_prefixes = ("https://", "http://", "/")
    if not documentation_url.startswith(allowed_prefixes):
        raise CompatibilityHeaderError(
            "documentation_url must be an absolute http(s) URL or a root-relative path"
        )
    return documentation_url


def format_deprecation_header(deprecation_at: datetime) -> str:
    deprecation_at = _normalize_datetime(deprecation_at, "deprecation_at")
    return f"@{int(deprecation_at.timestamp())}"


def format_sunset_header(sunset_at: datetime) -> str:
    sunset_at = _normalize_datetime(sunset_at, "sunset_at")
    return format_datetime(sunset_at, usegmt=True)


def build_deprecation_link(documentation_url: str) -> str:
    documentation_url = _require_documentation_url(documentation_url)
    return f'<{documentation_url}>; rel="deprecation"; type="text/markdown"'


def validate_deprecation_plan(plan: DeprecationPlan) -> DeprecationPlan:
    if not isinstance(plan, DeprecationPlan):
        raise CompatibilityHeaderError("plan must be a DeprecationPlan")
    deprecation_at = _normalize_datetime(plan.deprecation_at, "deprecation_at")
    sunset_at = _normalize_datetime(plan.sunset_at, "sunset_at")
    documentation_url = _require_documentation_url(plan.documentation_url)
    if sunset_at <= deprecation_at:
        raise CompatibilityHeaderError(
            "sunset_at must be later than deprecation_at to preserve a warning window"
        )
    return DeprecationPlan(
        deprecation_at=deprecation_at,
        sunset_at=sunset_at,
        documentation_url=documentation_url,
    )


def build_v2_compatibility_headers(
    *,
    endpoint: str,
    status_code: int,
    compatibility_policy: str = COMPATIBILITY_POLICY_BACKWARD_SAFE,
    deprecation_plan: DeprecationPlan | None = None,
) -> dict[str, str]:
    _require_v2_endpoint(endpoint)
    _require_status_code(status_code)
    compatibility_policy = _require_non_empty(
        compatibility_policy, "compatibility_policy"
    )

    headers = {COMPATIBILITY_HEADER_NAME: compatibility_policy}
    if deprecation_plan is None:
        return headers

    normalized_plan = validate_deprecation_plan(deprecation_plan)
    headers[DEPRECATION_HEADER_NAME] = format_deprecation_header(
        normalized_plan.deprecation_at
    )
    headers[SUNSET_HEADER_NAME] = format_sunset_header(normalized_plan.sunset_at)
    headers[LINK_HEADER_NAME] = build_deprecation_link(
        normalized_plan.documentation_url
    )
    return headers


class InMemoryCompatibilityGateway:
    """Small stateful harness for compatibility header integration tests."""

    def __init__(self) -> None:
        self._lock = Lock()
        self._deprecation_plans: dict[str, DeprecationPlan] = {}

    def set_deprecation_plan(
        self,
        endpoint: str,
        *,
        deprecation_at: datetime,
        sunset_at: datetime,
        documentation_url: str,
    ) -> DeprecationPlan:
        endpoint = _require_v2_endpoint(endpoint)
        plan = validate_deprecation_plan(
            DeprecationPlan(
                deprecation_at=deprecation_at,
                sunset_at=sunset_at,
                documentation_url=documentation_url,
            )
        )
        with self._lock:
            self._deprecation_plans[endpoint] = plan
            return plan

    def build_response(
        self,
        *,
        endpoint: str,
        status_code: int,
        payload: dict[str, object] | None = None,
    ) -> HeaderResponse:
        endpoint = _require_v2_endpoint(endpoint)
        status_code = _require_status_code(status_code)
        if payload is None:
            payload = {}
        if not isinstance(payload, dict):
            raise CompatibilityHeaderError("payload must be a dict when provided")

        with self._lock:
            plan = self._deprecation_plans.get(endpoint)
            headers = build_v2_compatibility_headers(
                endpoint=endpoint,
                status_code=status_code,
                deprecation_plan=plan,
            )
        return HeaderResponse(
            endpoint=endpoint,
            status_code=status_code,
            payload=dict(payload),
            headers=headers,
        )
