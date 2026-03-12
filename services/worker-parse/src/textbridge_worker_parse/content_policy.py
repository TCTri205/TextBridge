from __future__ import annotations

from dataclasses import dataclass


CONTENT_POLICY_VERSION = "content-policy-v1"
CONTENT_POLICY_ERROR_CODE = "ERROR_CONTENT_POLICY_VIOLATION"
CONTENT_POLICY_ERROR_MESSAGE = "Processing blocked by content policy"
PROHIBITED_CLASSES = (
    "BANK_STATEMENT",
    "DRIVING_LICENSE",
    "ID_DOCUMENT",
    "INVOICE",
    "LEGAL_DOCUMENT",
    "PASSPORT",
    "RECEIPT",
)
PROHIBITED_CLASS_ALIASES = {
    "BANK_STATEMENT": "BANK_STATEMENT",
    "BANK_STATEMENTS": "BANK_STATEMENT",
    "DRIVER_LICENSE": "DRIVING_LICENSE",
    "DRIVER_LICENCE": "DRIVING_LICENSE",
    "DRIVING_LICENSE": "DRIVING_LICENSE",
    "ID": "ID_DOCUMENT",
    "ID_CARD": "ID_DOCUMENT",
    "ID_DOCUMENT": "ID_DOCUMENT",
    "IDENTITY_DOCUMENT": "ID_DOCUMENT",
    "INVOICE": "INVOICE",
    "LEGAL_DOCUMENT": "LEGAL_DOCUMENT",
    "PASSPORT": "PASSPORT",
    "RECEIPT": "RECEIPT",
}
BLOCKED_PUBLIC_KEY_FRAGMENTS = (
    "provider",
    "runtime",
    "rawpayload",
    "rawtext",
    "source",
    "manifest",
    "policyversion",
    "internal",
)


class ContentPolicyInvariantError(ValueError):
    """Raised when content-policy inputs or outputs violate the runtime contract."""


@dataclass(frozen=True)
class PolicySignal:
    detected_class: str
    confidence: float
    source_ref: str = "policy-signal"

    def normalized_class(self) -> str:
        return _normalize_detected_class(self.detected_class)

    def normalized_confidence(self) -> float:
        return _require_probability(self.confidence, "confidence")

    def normalized_source_ref(self) -> str:
        return _require_non_empty(self.source_ref, "source_ref")


@dataclass(frozen=True)
class PolicyDecision:
    action: str
    status_code: int
    reason: str
    error_code: str | None = None
    violating_class: str | None = None
    confidence: float | None = None
    policy_version: str = CONTENT_POLICY_VERSION

    def to_payload(self) -> dict[str, object]:
        payload: dict[str, object] = {
            "action": self.action,
            "statusCode": self.status_code,
            "reason": self.reason,
            "policyVersion": self.policy_version,
        }
        if self.error_code is not None:
            payload["errorCode"] = self.error_code
        if self.violating_class is not None:
            payload["violatingClass"] = self.violating_class
        if self.confidence is not None:
            payload["confidence"] = self.confidence
        return payload


class ContentPolicyVerifier:
    def evaluate(
        self,
        signals: list[PolicySignal],
        *,
        policy_version: str = CONTENT_POLICY_VERSION,
    ) -> PolicyDecision:
        return evaluate_content_policy(signals, policy_version=policy_version)

    def build_public_error(
        self,
        decision: PolicyDecision,
        *,
        request_id: str,
    ) -> dict[str, object]:
        return build_content_policy_error_envelope(decision, request_id=request_id)


def create_content_policy_verifier() -> ContentPolicyVerifier:
    return ContentPolicyVerifier()


def _require_non_empty(value: object, field_name: str) -> str:
    if not isinstance(value, str):
        raise ContentPolicyInvariantError(f"{field_name} must be a string")
    normalized = value.strip()
    if not normalized:
        raise ContentPolicyInvariantError(f"{field_name} must be non-empty")
    return normalized


def _require_probability(value: object, field_name: str) -> float:
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        raise ContentPolicyInvariantError(f"{field_name} must be numeric")
    probability = round(float(value), 6)
    if probability < 0.0 or probability > 1.0:
        raise ContentPolicyInvariantError(f"{field_name} must be within [0, 1]")
    return probability


def _normalize_detected_class(value: object) -> str:
    normalized = _require_non_empty(value, "detected_class").upper().replace("-", "_")
    normalized = normalized.replace(" ", "_")
    return PROHIBITED_CLASS_ALIASES.get(normalized, normalized)


def _sorted_signals(signals: list[PolicySignal]) -> list[PolicySignal]:
    normalized: list[tuple[str, float, str, PolicySignal]] = []
    for signal in signals:
        normalized.append(
            (
                signal.normalized_class(),
                signal.normalized_confidence(),
                signal.normalized_source_ref(),
                signal,
            )
        )
    normalized.sort(key=lambda item: (-item[1], item[0], item[2]))
    return [item[3] for item in normalized]


def evaluate_content_policy(
    signals: list[PolicySignal],
    *,
    policy_version: str = CONTENT_POLICY_VERSION,
) -> PolicyDecision:
    policy_version = _require_non_empty(policy_version, "policy_version")
    for signal in _sorted_signals(signals):
        detected_class = signal.normalized_class()
        confidence = signal.normalized_confidence()
        signal.normalized_source_ref()
        if detected_class in PROHIBITED_CLASSES:
            return PolicyDecision(
                action="reject",
                status_code=403,
                reason="content_policy_violation",
                error_code=CONTENT_POLICY_ERROR_CODE,
                violating_class=detected_class,
                confidence=confidence,
                policy_version=policy_version,
            )

    return PolicyDecision(
        action="allow",
        status_code=202,
        reason="content_policy_clear",
        policy_version=policy_version,
    )


def build_content_policy_error_envelope(
    decision: PolicyDecision,
    *,
    request_id: str,
) -> dict[str, object]:
    request_id = _require_non_empty(request_id, "request_id")
    if decision.action != "reject" or decision.error_code != CONTENT_POLICY_ERROR_CODE:
        raise ContentPolicyInvariantError(
            "content policy error envelope requires a rejecting policy decision"
        )
    if decision.violating_class is None or decision.confidence is None:
        raise ContentPolicyInvariantError(
            "rejecting policy decision must include violating_class and confidence"
        )

    envelope = {
        "error": {
            "code": CONTENT_POLICY_ERROR_CODE,
            "message": CONTENT_POLICY_ERROR_MESSAGE,
            "details": {
                "requestId": request_id,
                "detectedClass": decision.violating_class,
                "confidence": decision.confidence,
            },
        }
    }
    assert_public_policy_error_safe(envelope)
    return envelope


def assert_public_policy_error_safe(payload: dict[str, object]) -> None:
    if not isinstance(payload, dict):
        raise ContentPolicyInvariantError("payload must be a dict")
    _walk_public_payload(payload, path="payload")


def _walk_public_payload(value: object, *, path: str) -> None:
    if isinstance(value, dict):
        for key, nested in value.items():
            if not isinstance(key, str):
                raise ContentPolicyInvariantError(f"{path} keys must be strings")
            normalized = key.replace("_", "").replace("-", "").lower()
            if any(fragment in normalized for fragment in BLOCKED_PUBLIC_KEY_FRAGMENTS):
                raise ContentPolicyInvariantError(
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
    raise ContentPolicyInvariantError(
        f"{path} contains unsupported value type {type(value).__name__}"
    )
