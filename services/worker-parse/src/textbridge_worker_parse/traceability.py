from __future__ import annotations

from dataclasses import dataclass
from threading import Lock


NORMALIZATION_STATUSES = ("COMPLETED", "FAILED")
BLOCKED_DETAIL_KEYS = {
    "body",
    "content",
    "payload",
    "plain_text",
    "provider_payload",
    "raw",
    "raw_payload",
    "raw_text",
    "request_body",
    "response_body",
}
BLOCKED_DETAIL_KEY_FRAGMENTS = (
    "payload_text",
    "raw_payload",
    "provider_payload",
    "request_body",
    "response_body",
)


class TraceabilityInvariantError(ValueError):
    """Raised when provider traceability inputs violate runtime invariants."""


@dataclass(frozen=True)
class ProviderPayloadPointer:
    payload_url: str
    payload_hash: str


@dataclass(frozen=True)
class ExtractionIngestionRecord:
    ingestion_id: str
    document_id: str
    provider: str
    provider_payload_version: str
    payload_pointer: ProviderPayloadPointer
    adapter_version: str
    normalization_status: str
    reprocess_reason: str | None = None
    duration_ms: int | None = None
    credit_usage: int | None = None


@dataclass(frozen=True)
class AdapterEventRecord:
    event_id: str
    ingestion_id: str
    event_type: str
    code: str
    details_json: dict[str, object]


def _require_non_empty(value: object, field_name: str) -> str:
    if not isinstance(value, str):
        raise TraceabilityInvariantError(f"{field_name} must be a string")
    normalized = value.strip()
    if not normalized:
        raise TraceabilityInvariantError(f"{field_name} must be non-empty")
    return normalized


def _require_non_negative_int(value: object, field_name: str) -> int | None:
    if value is None:
        return None
    if not isinstance(value, int):
        raise TraceabilityInvariantError(f"{field_name} must be an integer when provided")
    if value < 0:
        raise TraceabilityInvariantError(f"{field_name} must be >= 0")
    return value


def _require_pointer_url(payload_url: object) -> str:
    normalized = _require_non_empty(payload_url, "payload_url")
    if "://" not in normalized and not normalized.startswith("pointer:"):
        raise TraceabilityInvariantError(
            "payload_url must be an object pointer (for example s3://..., https://..., pointer:...)"
        )
    return normalized


def _assert_pointer_only_policy(raw_payload_text: object) -> None:
    if raw_payload_text is None:
        return
    if not isinstance(raw_payload_text, str):
        raise TraceabilityInvariantError("raw_payload_text must be a string when provided")
    if raw_payload_text.strip():
        raise TraceabilityInvariantError(
            "raw_payload_text must not be persisted or logged; store pointers + payload_hash only"
        )


def _require_normalization_status(status: object) -> str:
    normalized = _require_non_empty(status, "normalization_status").upper()
    if normalized not in NORMALIZATION_STATUSES:
        raise TraceabilityInvariantError(
            f"normalization_status must be one of {list(NORMALIZATION_STATUSES)}"
        )
    return normalized


def create_extraction_ingestion(
    *,
    ingestion_id: str,
    document_id: str,
    provider: str,
    provider_payload_version: str,
    payload_url: str,
    payload_hash: str,
    adapter_version: str,
    normalization_status: str,
    reprocess_reason: str | None = None,
    duration_ms: int | None = None,
    credit_usage: int | None = None,
    raw_payload_text: str | None = None,
) -> ExtractionIngestionRecord:
    _assert_pointer_only_policy(raw_payload_text)
    return ExtractionIngestionRecord(
        ingestion_id=_require_non_empty(ingestion_id, "ingestion_id"),
        document_id=_require_non_empty(document_id, "document_id"),
        provider=_require_non_empty(provider, "provider"),
        provider_payload_version=_require_non_empty(
            provider_payload_version, "provider_payload_version"
        ),
        payload_pointer=ProviderPayloadPointer(
            payload_url=_require_pointer_url(payload_url),
            payload_hash=_require_non_empty(payload_hash, "payload_hash"),
        ),
        adapter_version=_require_non_empty(adapter_version, "adapter_version"),
        normalization_status=_require_normalization_status(normalization_status),
        reprocess_reason=(
            _require_non_empty(reprocess_reason, "reprocess_reason")
            if reprocess_reason is not None
            else None
        ),
        duration_ms=_require_non_negative_int(duration_ms, "duration_ms"),
        credit_usage=_require_non_negative_int(credit_usage, "credit_usage"),
    )


def sanitize_event_details(details: dict[str, object]) -> dict[str, object]:
    if not isinstance(details, dict):
        raise TraceabilityInvariantError("details_json must be a dict")
    sanitized = _sanitize_node(details, path="details_json")
    assert isinstance(sanitized, dict)
    return sanitized


def _sanitize_node(value: object, *, path: str) -> object:
    if isinstance(value, dict):
        cleaned: dict[str, object] = {}
        for key, nested_value in value.items():
            if not isinstance(key, str):
                raise TraceabilityInvariantError(f"{path} keys must be strings")
            normalized_key = key.strip().lower()
            if (
                normalized_key in BLOCKED_DETAIL_KEYS
                or any(fragment in normalized_key for fragment in BLOCKED_DETAIL_KEY_FRAGMENTS)
            ):
                raise TraceabilityInvariantError(f"{path}.{key} is not allowed in adapter event details")
            if normalized_key == "payload_url":
                cleaned[key] = _require_pointer_url(nested_value)
                continue
            if normalized_key == "payload_hash":
                cleaned[key] = _require_non_empty(nested_value, f"{path}.{key}")
                continue
            cleaned[key] = _sanitize_node(nested_value, path=f"{path}.{key}")
        return cleaned
    if isinstance(value, list):
        return [_sanitize_node(item, path=f"{path}[]") for item in value]
    if isinstance(value, (str, int, float, bool)) or value is None:
        return value
    raise TraceabilityInvariantError(f"{path} contains unsupported value type {type(value).__name__}")


def create_adapter_event(
    *,
    event_id: str,
    ingestion_id: str,
    event_type: str,
    code: str,
    details_json: dict[str, object],
) -> AdapterEventRecord:
    return AdapterEventRecord(
        event_id=_require_non_empty(event_id, "event_id"),
        ingestion_id=_require_non_empty(ingestion_id, "ingestion_id"),
        event_type=_require_non_empty(event_type, "event_type"),
        code=_require_non_empty(code, "code"),
        details_json=sanitize_event_details(details_json),
    )


def assert_failure_has_event_trail(
    ingestion: ExtractionIngestionRecord,
    events: list[AdapterEventRecord],
) -> None:
    if ingestion.normalization_status == "FAILED" and not events:
        raise TraceabilityInvariantError(
            "FAILED ingestion must retain at least one adapter event for forensics"
        )


def build_trace_log_line(
    ingestion: ExtractionIngestionRecord,
    events: list[AdapterEventRecord],
) -> str:
    assert_failure_has_event_trail(ingestion, events)
    event_codes = ",".join(event.code for event in events) if events else "none"
    return (
        "traceability "
        f"ingestion_id={ingestion.ingestion_id} "
        f"document_id={ingestion.document_id} "
        f"provider={ingestion.provider} "
        f"provider_payload_version={ingestion.provider_payload_version} "
        f"adapter_version={ingestion.adapter_version} "
        f"normalization_status={ingestion.normalization_status} "
        f"payload_hash={ingestion.payload_pointer.payload_hash} "
        f"payload_url={ingestion.payload_pointer.payload_url} "
        f"event_count={len(events)} "
        f"event_codes={event_codes}"
    )


class InMemoryTraceabilityStore:
    """Small runtime-safe store for traceability invariants and event trails."""

    def __init__(self) -> None:
        self._lock = Lock()
        self._ingestions: dict[str, ExtractionIngestionRecord] = {}
        self._events: dict[str, list[AdapterEventRecord]] = {}
        self._dedupe_keys: set[tuple[str, str, str]] = set()
        self._next_ingestion_index = 1
        self._next_event_index = 1

    def register_ingestion(
        self,
        *,
        document_id: str,
        provider: str,
        provider_payload_version: str,
        payload_url: str,
        payload_hash: str,
        adapter_version: str,
        normalization_status: str,
        reprocess_reason: str | None = None,
        duration_ms: int | None = None,
        credit_usage: int | None = None,
        raw_payload_text: str | None = None,
    ) -> ExtractionIngestionRecord:
        with self._lock:
            dedupe_key = (
                _require_non_empty(document_id, "document_id"),
                _require_non_empty(payload_hash, "payload_hash"),
                _require_non_empty(adapter_version, "adapter_version"),
            )
            if dedupe_key in self._dedupe_keys:
                raise TraceabilityInvariantError(
                    "duplicate ingestion for (document_id, payload_hash, adapter_version)"
                )
            ingestion = create_extraction_ingestion(
                ingestion_id=f"ing-{self._next_ingestion_index}",
                document_id=document_id,
                provider=provider,
                provider_payload_version=provider_payload_version,
                payload_url=payload_url,
                payload_hash=payload_hash,
                adapter_version=adapter_version,
                normalization_status=normalization_status,
                reprocess_reason=reprocess_reason,
                duration_ms=duration_ms,
                credit_usage=credit_usage,
                raw_payload_text=raw_payload_text,
            )
            self._next_ingestion_index += 1
            self._dedupe_keys.add(dedupe_key)
            self._ingestions[ingestion.ingestion_id] = ingestion
            self._events.setdefault(ingestion.ingestion_id, [])
            return ingestion

    def append_adapter_event(
        self,
        ingestion_id: str,
        *,
        event_type: str,
        code: str,
        details_json: dict[str, object],
    ) -> AdapterEventRecord:
        with self._lock:
            normalized_ingestion_id = _require_non_empty(ingestion_id, "ingestion_id")
            if normalized_ingestion_id not in self._ingestions:
                raise TraceabilityInvariantError(
                    f"unknown ingestion_id {normalized_ingestion_id!r}"
                )
            event = create_adapter_event(
                event_id=f"evt-{self._next_event_index}",
                ingestion_id=normalized_ingestion_id,
                event_type=event_type,
                code=code,
                details_json=details_json,
            )
            self._next_event_index += 1
            self._events[normalized_ingestion_id].append(event)
            return event

    def get_events(self, ingestion_id: str) -> list[AdapterEventRecord]:
        normalized_ingestion_id = _require_non_empty(ingestion_id, "ingestion_id")
        return list(self._events.get(normalized_ingestion_id, ()))
