#!/usr/bin/env python3
"""Parse endpoint orchestration helpers for E3-S1.

This module encodes the business-level rules for `POST /v2/documents/parse`:
- only authenticated callers inside the owning workspace/actor scope may start parse,
- parse start transitions a document from `UPLOADED` to `PARSING`,
- the public 202 envelope stays public-safe and never leaks provider/runtime internals.
"""

from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime, timezone
from threading import Lock


DOCUMENT_STATUSES = (
    "UPLOADED",
    "PARSING",
    "LAYOUT_READY",
    "HAS_ACTIVE_RENDER_JOB",
    "COMPLETED",
    "FAILED",
)

PARSE_STARTABLE_STATUSES = {"UPLOADED"}

BLOCKED_PUBLIC_KEY_FRAGMENTS = (
    "providerpayload",
    "providerpayloadhash",
    "providerpayloadref",
    "providerpayloadurl",
    "rawpayload",
    "rawtext",
    "rawresponse",
    "leasetoken",
    "workerlease",
    "dispatchpayload",
    "internal",
)

GUARDRAIL_ERROR_MESSAGES = {
    "ERROR_PAYLOAD_TOO_LARGE": "Request payload exceeds the configured size limit",
    "ERROR_PAGE_COUNT_LIMIT_EXCEEDED": "Document page count exceeds the configured page limit",
    "ERROR_REQUEST_TIMEOUT": "Request exceeded the configured timeout budget",
    "ERROR_RATE_LIMIT_EXCEEDED": "Rate limit exceeded for this endpoint",
    "ERROR_QUOTA_EXCEEDED": "Workspace quota exceeded for this endpoint",
}

PARSE_ENDPOINT = "/v2/documents/parse"


class ParseDocumentInvariantError(ValueError):
    """Raised when parse endpoint inputs violate the contract."""


@dataclass(frozen=True)
class ParseDocumentRecord:
    document_id: str
    workspace_id: str
    actor_id: str
    file_url: str
    status: str = "UPLOADED"
    provider_payload_ref: str | None = None
    provider_payload_hash: str | None = None


@dataclass(frozen=True)
class ParseStartDecision:
    action: str
    status_code: int
    reason: str
    document: ParseDocumentRecord | None = None
    error_code: str | None = None
    audit_event: dict[str, object] | None = None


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
        raise ParseDocumentInvariantError(f"{field_name} must be a string")
    normalized = value.strip()
    if not normalized:
        raise ParseDocumentInvariantError(f"{field_name} must be non-empty")
    return normalized


def _require_document_status(status: str) -> str:
    status = _require_non_empty(status, "status").upper()
    if status not in DOCUMENT_STATUSES:
        raise ParseDocumentInvariantError(
            f"Unknown document status '{status}'. Allowed: {list(DOCUMENT_STATUSES)}"
        )
    return status


def _require_file_url(file_url: str) -> str:
    file_url = _require_non_empty(file_url, "file_url")
    if not (file_url.startswith("https://") or file_url.startswith("http://")):
        raise ParseDocumentInvariantError("file_url must be an http(s) URL")
    return file_url


def _normalize_optional_string(value: str | None, field_name: str) -> str | None:
    if value is None:
        return None
    return _require_non_empty(value, field_name)


def _normalize_optional_non_negative_int(
    value: int | None, field_name: str
) -> int | None:
    if value is None:
        return None
    if not isinstance(value, int):
        raise ParseDocumentInvariantError(f"{field_name} must be an integer")
    if value < 0:
        raise ParseDocumentInvariantError(f"{field_name} must be >= 0")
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


def evaluate_parse_guardrail(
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
                endpoint=PARSE_ENDPOINT,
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
                endpoint=PARSE_ENDPOINT,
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
                endpoint=PARSE_ENDPOINT,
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
                endpoint=PARSE_ENDPOINT,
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
                endpoint=PARSE_ENDPOINT,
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
            endpoint=PARSE_ENDPOINT,
            result_code=202,
            decision="allow",
            reason="guard_pass",
        ),
    )


def build_parse_accepted_envelope(
    document: ParseDocumentRecord,
    *,
    request_id: str,
    timestamp: str | None = None,
) -> dict[str, object]:
    request_id = _require_non_empty(request_id, "request_id")
    timestamp = (
        _require_non_empty(timestamp, "timestamp")
        if timestamp is not None
        else datetime.now(timezone.utc).isoformat()
    )
    if document.status != "PARSING":
        raise ParseDocumentInvariantError(
            "parse accepted envelope requires document status 'PARSING'"
        )

    envelope = {
        "data": {
            "documentId": document.document_id,
            "status": document.status,
        },
        "meta": {
            "requestId": request_id,
            "timestamp": timestamp,
        },
    }
    assert_public_parse_response_safe(envelope)
    return envelope


def build_guardrail_error_envelope(
    decision: GuardrailDecision,
    *,
    request_id: str,
) -> dict[str, object]:
    request_id = _require_non_empty(request_id, "request_id")
    if decision.action != "reject" or decision.error_code is None:
        raise ParseDocumentInvariantError(
            "guardrail error envelope requires a rejecting guardrail decision"
        )

    details: dict[str, object] = {"requestId": request_id}
    if decision.retry_after_seconds is not None:
        details["retryAfterSeconds"] = decision.retry_after_seconds
    if decision.details is not None:
        details.update(decision.details)

    envelope = {
        "error": {
            "code": decision.error_code,
            "message": GUARDRAIL_ERROR_MESSAGES[decision.error_code],
            "details": details,
        }
    }
    assert_public_parse_response_safe(envelope)
    return envelope


def assert_public_parse_response_safe(payload: dict[str, object]) -> None:
    if not isinstance(payload, dict):
        raise ParseDocumentInvariantError("payload must be a dict")
    _walk_public_payload(payload, path="payload")


def _walk_public_payload(value: object, *, path: str) -> None:
    if isinstance(value, dict):
        for key, nested in value.items():
            if not isinstance(key, str):
                raise ParseDocumentInvariantError(f"{path} keys must be strings")
            normalized = key.replace("_", "").replace("-", "").lower()
            if any(fragment in normalized for fragment in BLOCKED_PUBLIC_KEY_FRAGMENTS):
                raise ParseDocumentInvariantError(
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
    raise ParseDocumentInvariantError(
        f"{path} contains unsupported value type {type(value).__name__}"
    )


def assert_parse_start_allowed(status: str) -> None:
    status = _require_document_status(status)
    if status not in PARSE_STARTABLE_STATUSES:
        raise ParseDocumentInvariantError(
            "Parse start rejected: document is not in a parse-startable state "
            f"(status='{status}')"
        )


def evaluate_parse_start(
    document: ParseDocumentRecord | None,
    *,
    workspace_id: str,
    actor_id: str,
    authenticated: bool,
) -> ParseStartDecision:
    workspace_id = _require_non_empty(workspace_id, "workspace_id")
    actor_id = _require_non_empty(actor_id, "actor_id")

    if not authenticated:
        return ParseStartDecision(
            action="reject",
            status_code=401,
            reason="unauthenticated",
            document=document,
        )

    if document is None:
        return ParseStartDecision(
            action="reject",
            status_code=400,
            reason="unknown_file_url",
            document=None,
        )

    if document.workspace_id != workspace_id or document.actor_id != actor_id:
        return ParseStartDecision(
            action="reject",
            status_code=403,
            reason="forbidden_scope",
            document=document,
        )

    try:
        assert_parse_start_allowed(document.status)
    except ParseDocumentInvariantError:
        return ParseStartDecision(
            action="reject",
            status_code=400,
            reason="invalid_document_state",
            document=document,
        )

    return ParseStartDecision(
        action="accept",
        status_code=202,
        reason="parse_accepted",
        document=document,
    )


class InMemoryParseDocumentStore:
    """Small stateful harness for parse contract tests."""

    def __init__(self) -> None:
        self._lock = Lock()
        self._documents: dict[str, ParseDocumentRecord] = {}
        self._dispatches: list[dict[str, object]] = []
        self._guardrail_audit_events: list[dict[str, object]] = []
        self._counter = 0

    def register_uploaded_document(
        self,
        *,
        workspace_id: str,
        actor_id: str,
        file_url: str,
        provider_payload_ref: str | None = None,
        provider_payload_hash: str | None = None,
    ) -> ParseDocumentRecord:
        with self._lock:
            normalized_file_url = _require_file_url(file_url)
            if normalized_file_url in self._documents:
                raise ParseDocumentInvariantError(
                    f"file_url already registered '{normalized_file_url}'"
                )
            self._counter += 1
            document = ParseDocumentRecord(
                document_id=f"doc-{self._counter}",
                workspace_id=_require_non_empty(workspace_id, "workspace_id"),
                actor_id=_require_non_empty(actor_id, "actor_id"),
                file_url=normalized_file_url,
                status="UPLOADED",
                provider_payload_ref=_normalize_optional_string(
                    provider_payload_ref, "provider_payload_ref"
                ),
                provider_payload_hash=_normalize_optional_string(
                    provider_payload_hash, "provider_payload_hash"
                ),
            )
            self._documents[normalized_file_url] = document
            return document

    def get_document(self, file_url: str) -> ParseDocumentRecord:
        file_url = _require_file_url(file_url)
        try:
            return self._documents[file_url]
        except KeyError as exc:
            raise ParseDocumentInvariantError(f"Unknown file_url '{file_url}'") from exc

    def last_dispatch_payload(self) -> dict[str, object] | None:
        with self._lock:
            return dict(self._dispatches[-1]) if self._dispatches else None

    def last_guardrail_audit_event(self) -> dict[str, object] | None:
        with self._lock:
            if not self._guardrail_audit_events:
                return None
            return dict(self._guardrail_audit_events[-1])

    def start_parse(
        self,
        *,
        workspace_id: str,
        actor_id: str,
        file_url: str,
        authenticated: bool,
        request_id: str,
        force_ocr: bool = False,
        provider_hint: str | None = None,
        payload_size_bytes: int | None = None,
        payload_size_limit_bytes: int | None = None,
        page_count: int | None = None,
        max_page_count: int | None = None,
        elapsed_seconds: int | None = None,
        timeout_budget_seconds: int | None = None,
        rate_limit_remaining: int | None = None,
        quota_remaining: int | None = None,
        retry_after_seconds: int | None = None,
    ) -> ParseStartDecision:
        file_url = _require_file_url(file_url)
        request_id = _require_non_empty(request_id, "request_id")
        provider_hint = _normalize_optional_string(provider_hint, "provider_hint")

        with self._lock:
            document = self._documents.get(file_url)
            decision = evaluate_parse_start(
                document,
                workspace_id=workspace_id,
                actor_id=actor_id,
                authenticated=authenticated,
            )
            if decision.action != "accept" or decision.document is None:
                return decision

            guardrail = evaluate_parse_guardrail(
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
                return ParseStartDecision(
                    action="reject",
                    status_code=guardrail.status_code,
                    reason=guardrail.reason,
                    document=decision.document,
                    error_code=guardrail.error_code,
                    audit_event=guardrail.audit_event,
                )

            updated_document = ParseDocumentRecord(
                document_id=decision.document.document_id,
                workspace_id=decision.document.workspace_id,
                actor_id=decision.document.actor_id,
                file_url=decision.document.file_url,
                status="PARSING",
                provider_payload_ref=decision.document.provider_payload_ref,
                provider_payload_hash=decision.document.provider_payload_hash,
            )
            self._documents[file_url] = updated_document
            self._dispatches.append(
                {
                    "document_id": updated_document.document_id,
                    "workspace_id": updated_document.workspace_id,
                    "actor_id": updated_document.actor_id,
                    "file_url": updated_document.file_url,
                    "force_ocr": force_ocr,
                    "provider_hint": provider_hint,
                    "provider_payload_ref": updated_document.provider_payload_ref,
                    "provider_payload_hash": updated_document.provider_payload_hash,
                }
            )

            build_parse_accepted_envelope(updated_document, request_id=request_id)
            return ParseStartDecision(
                action="accept",
                status_code=202,
                reason="parse_accepted",
                document=updated_document,
            )
