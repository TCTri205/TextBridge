#!/usr/bin/env python3
"""Provider traceability helpers for E2-S9.

This module captures the persistence-side contract for provider ingestion
traceability:
- every ingestion stores pointer metadata plus `payload_hash`,
- duplicate ingestions are fenced by `(document_id, payload_hash, adapter_version)`,
- normalization failures retain an adapter event trail,
- plain-text/raw provider payloads are rejected from structured details and logs.
"""

from __future__ import annotations

from dataclasses import dataclass
from threading import Lock


NORMALIZATION_STATUSES = ("COMPLETED", "FAILED")

TRACEABILITY_MIGRATION_STATEMENTS = (
    """
CREATE TABLE IF NOT EXISTS extraction_ingestions (
  id uuid PRIMARY KEY,
  document_id uuid NOT NULL,
  provider text NOT NULL,
  provider_payload_version text NOT NULL,
  payload_url text NOT NULL,
  payload_hash text NOT NULL,
  adapter_version text NOT NULL,
  reprocess_reason text,
  normalization_status text NOT NULL,
  duration_ms integer,
  credit_usage integer,
  created_at timestamptz NOT NULL DEFAULT now()
);
""".strip(),
    """
ALTER TABLE extraction_ingestions
  ADD CONSTRAINT uq_extraction_ingestions_document_payload_adapter
  UNIQUE (document_id, payload_hash, adapter_version);
""".strip(),
    """
ALTER TABLE extraction_ingestions
  ADD CONSTRAINT fk_extraction_ingestions_document
  FOREIGN KEY (document_id) REFERENCES documents(id) ON DELETE RESTRICT;
""".strip(),
    """
CREATE TABLE IF NOT EXISTS adapter_events (
  id uuid PRIMARY KEY,
  ingestion_id uuid NOT NULL,
  event_type text NOT NULL,
  code text NOT NULL,
  details_json jsonb NOT NULL DEFAULT '{}'::jsonb,
  created_at timestamptz NOT NULL DEFAULT now()
);
""".strip(),
    """
ALTER TABLE adapter_events
  ADD CONSTRAINT fk_adapter_events_ingestion
  FOREIGN KEY (ingestion_id) REFERENCES extraction_ingestions(id) ON DELETE RESTRICT;
""".strip(),
)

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


class TraceabilityError(ValueError):
    """Raised when traceability inputs violate the contract."""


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


def _require_non_empty(value: str, field_name: str) -> str:
    if not isinstance(value, str):
        raise TraceabilityError(f"{field_name} must be a string")
    normalized = value.strip()
    if not normalized:
        raise TraceabilityError(f"{field_name} must be non-empty")
    return normalized


def _require_non_negative_int(value: int | None, field_name: str) -> int | None:
    if value is None:
        return None
    if not isinstance(value, int):
        raise TraceabilityError(f"{field_name} must be an integer when provided")
    if value < 0:
        raise TraceabilityError(f"{field_name} must be >= 0")
    return value


def _require_pointer_url(payload_url: str) -> str:
    payload_url = _require_non_empty(payload_url, "payload_url")
    if "://" not in payload_url and not payload_url.startswith("pointer:"):
        raise TraceabilityError(
            "payload_url must be an object pointer (for example s3://..., https://..., pointer:...)"
        )
    return payload_url


def _assert_pointer_only_policy(raw_payload_text: str | None) -> None:
    if raw_payload_text is None:
        return
    if not isinstance(raw_payload_text, str):
        raise TraceabilityError("raw_payload_text must be a string when provided")
    if raw_payload_text.strip():
        raise TraceabilityError(
            "raw_payload_text must not be persisted or logged; store pointers + payload_hash only"
        )


def _require_normalization_status(status: str) -> str:
    status = _require_non_empty(status, "normalization_status").upper()
    if status not in NORMALIZATION_STATUSES:
        raise TraceabilityError(
            f"normalization_status must be one of {list(NORMALIZATION_STATUSES)}"
        )
    return status


def build_traceability_migration_sql() -> str:
    return "\n\n".join(TRACEABILITY_MIGRATION_STATEMENTS)


def validate_traceability_migration(sql: str) -> None:
    if not isinstance(sql, str):
        raise TraceabilityError("sql must be a string")
    required_fragments = (
        "CREATE TABLE IF NOT EXISTS extraction_ingestions",
        "provider_payload_version text NOT NULL",
        "payload_url text NOT NULL",
        "payload_hash text NOT NULL",
        "adapter_version text NOT NULL",
        "UNIQUE (document_id, payload_hash, adapter_version)",
        "FOREIGN KEY (document_id) REFERENCES documents(id) ON DELETE RESTRICT",
        "CREATE TABLE IF NOT EXISTS adapter_events",
        "details_json jsonb NOT NULL DEFAULT '{}'::jsonb",
        "FOREIGN KEY (ingestion_id) REFERENCES extraction_ingestions(id) ON DELETE RESTRICT",
    )
    missing = [fragment for fragment in required_fragments if fragment not in sql]
    if missing:
        raise TraceabilityError(
            "traceability migration is missing required fragments: "
            f"{missing}"
        )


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
    payload_pointer = ProviderPayloadPointer(
        payload_url=_require_pointer_url(payload_url),
        payload_hash=_require_non_empty(payload_hash, "payload_hash"),
    )
    return ExtractionIngestionRecord(
        ingestion_id=_require_non_empty(ingestion_id, "ingestion_id"),
        document_id=_require_non_empty(document_id, "document_id"),
        provider=_require_non_empty(provider, "provider"),
        provider_payload_version=_require_non_empty(
            provider_payload_version, "provider_payload_version"
        ),
        payload_pointer=payload_pointer,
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
        raise TraceabilityError("details_json must be a dict")
    return _sanitize_node(details, path="details_json")


def _sanitize_node(value: object, *, path: str) -> object:
    if isinstance(value, dict):
        cleaned: dict[str, object] = {}
        for key, nested_value in value.items():
            if not isinstance(key, str):
                raise TraceabilityError(f"{path} keys must be strings")
            normalized_key = key.strip().lower()
            if (
                normalized_key in BLOCKED_DETAIL_KEYS
                or any(fragment in normalized_key for fragment in BLOCKED_DETAIL_KEY_FRAGMENTS)
            ):
                raise TraceabilityError(
                    f"{path}.{key} is not allowed in adapter event details"
                )
            if normalized_key == "payload_url":
                cleaned[key] = _require_pointer_url(str(nested_value))
                continue
            if normalized_key == "payload_hash":
                cleaned[key] = _require_non_empty(str(nested_value), f"{path}.{key}")
                continue
            cleaned[key] = _sanitize_node(nested_value, path=f"{path}.{key}")
        return cleaned
    if isinstance(value, list):
        return [_sanitize_node(item, path=f"{path}[]") for item in value]
    if isinstance(value, (str, int, float, bool)) or value is None:
        return value
    raise TraceabilityError(f"{path} contains unsupported value type {type(value).__name__}")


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
    if ingestion.normalization_status != "FAILED":
        return
    if not events:
        raise TraceabilityError(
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
    """Small stateful harness for dedupe + event-trail checks."""

    def __init__(self) -> None:
        self._lock = Lock()
        self._next_ingestion = 1
        self._next_event = 1
        self._ingestions: dict[str, ExtractionIngestionRecord] = {}
        self._events_by_ingestion: dict[str, list[AdapterEventRecord]] = {}
        self._dedupe_keys: set[tuple[str, str, str]] = set()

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
                raise TraceabilityError(
                    "duplicate ingestion detected for (document_id, payload_hash, adapter_version)"
                )

            ingestion = create_extraction_ingestion(
                ingestion_id=f"ing_{self._next_ingestion:03d}",
                document_id=dedupe_key[0],
                provider=provider,
                provider_payload_version=provider_payload_version,
                payload_url=payload_url,
                payload_hash=dedupe_key[1],
                adapter_version=dedupe_key[2],
                normalization_status=normalization_status,
                reprocess_reason=reprocess_reason,
                duration_ms=duration_ms,
                credit_usage=credit_usage,
                raw_payload_text=raw_payload_text,
            )
            self._next_ingestion += 1
            self._dedupe_keys.add(dedupe_key)
            self._ingestions[ingestion.ingestion_id] = ingestion
            self._events_by_ingestion[ingestion.ingestion_id] = []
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
            ingestion = self.get_ingestion(ingestion_id)
            event = create_adapter_event(
                event_id=f"evt_{self._next_event:03d}",
                ingestion_id=ingestion.ingestion_id,
                event_type=event_type,
                code=code,
                details_json=details_json,
            )
            self._next_event += 1
            self._events_by_ingestion[ingestion_id].append(event)
            return event

    def get_ingestion(self, ingestion_id: str) -> ExtractionIngestionRecord:
        try:
            return self._ingestions[ingestion_id]
        except KeyError as exc:
            raise TraceabilityError(f"Unknown ingestion id '{ingestion_id}'") from exc

    def get_events(self, ingestion_id: str) -> list[AdapterEventRecord]:
        try:
            return list(self._events_by_ingestion[ingestion_id])
        except KeyError as exc:
            raise TraceabilityError(f"Unknown ingestion id '{ingestion_id}'") from exc

