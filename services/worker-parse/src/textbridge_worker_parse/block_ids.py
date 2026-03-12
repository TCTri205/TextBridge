from __future__ import annotations

from dataclasses import dataclass
import hashlib
import json
import re


IDENTITY_HASH_LENGTH = 12
BLOCK_TYPES = ("TEXT", "FIGURE", "TABLE", "DECORATIVE")
DOMAIN_PROFILES = ("UI", "MANGA")


class DeterministicBlockIdError(ValueError):
    """Raised when canonical block identity generation cannot stay deterministic."""


@dataclass(frozen=True)
class DeterministicManifest:
    provider: str
    provider_model_version: str
    provider_payload_version: str
    adapter_version: str
    layout_policy_version: str
    inpaint_policy_version: str
    render_policy_version: str
    algo_version: str
    domain_profile: str
    runtime_fingerprint: str

    def identity_payload(self) -> dict[str, str]:
        domain_profile = _require_non_empty(
            self.domain_profile,
            "domain_profile",
        ).upper()
        if domain_profile not in DOMAIN_PROFILES:
            raise DeterministicBlockIdError(
                f"domain_profile must be one of {DOMAIN_PROFILES}"
            )
        return {
            "adapterVersion": _require_non_empty(
                self.adapter_version,
                "adapter_version",
            ),
            "algoVersion": _require_non_empty(self.algo_version, "algo_version"),
            "domainProfile": domain_profile,
            "inpaintPolicyVersion": _require_non_empty(
                self.inpaint_policy_version,
                "inpaint_policy_version",
            ),
            "layoutPolicyVersion": _require_non_empty(
                self.layout_policy_version,
                "layout_policy_version",
            ),
            "provider": _require_non_empty(self.provider, "provider"),
            "providerModelVersion": _require_non_empty(
                self.provider_model_version,
                "provider_model_version",
            ),
            "providerPayloadVersion": _require_non_empty(
                self.provider_payload_version,
                "provider_payload_version",
            ),
            "renderPolicyVersion": _require_non_empty(
                self.render_policy_version,
                "render_policy_version",
            ),
            "runtimeFingerprint": _require_non_empty(
                self.runtime_fingerprint,
                "runtime_fingerprint",
            ),
        }


@dataclass(frozen=True)
class NormalizedBlockCandidate:
    page: int
    block_type: str
    normalized_box: dict[str, float]
    text: str | None = None
    source_ref: str | None = None

    def canonical_payload(self) -> dict[str, object]:
        payload: dict[str, object] = {
            "blockType": _normalize_block_type(self.block_type),
            "normalizedBox": _normalize_box(self.normalized_box),
            "page": _require_non_negative_int(self.page, "page"),
        }
        canonical_text = _normalize_text(self.text)
        if canonical_text is not None:
            payload["text"] = canonical_text
        return payload


@dataclass(frozen=True)
class CanonicalBlockIdentity:
    block_id: str
    page: int
    block_type: str
    normalized_box: dict[str, float]
    text: str | None = None
    source_ref: str | None = None

    def to_payload(self) -> dict[str, object]:
        payload: dict[str, object] = {
            "blockId": self.block_id,
            "page": self.page,
            "blockType": self.block_type,
            "normalizedBox": self.normalized_box,
        }
        if self.text is not None:
            payload["text"] = self.text
        if self.source_ref is not None:
            payload["sourceRef"] = self.source_ref
        return payload


@dataclass(frozen=True)
class _PreparedCandidate:
    candidate: NormalizedBlockCandidate
    canonical_payload: dict[str, object]
    canonical_json: str
    identity_hash: str


def _require_non_empty(value: object, field_name: str) -> str:
    if not isinstance(value, str):
        raise DeterministicBlockIdError(f"{field_name} must be a string")
    normalized = value.strip()
    if not normalized:
        raise DeterministicBlockIdError(f"{field_name} must be non-empty")
    return normalized


def _require_non_negative_int(value: object, field_name: str) -> int:
    if isinstance(value, bool) or not isinstance(value, int):
        raise DeterministicBlockIdError(f"{field_name} must be an integer")
    if value < 0:
        raise DeterministicBlockIdError(f"{field_name} must be >= 0")
    return value


def _require_coordinate(value: object, field_name: str) -> float:
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        raise DeterministicBlockIdError(f"{field_name} must be numeric")
    coordinate = round(float(value), 6)
    if coordinate < 0.0 or coordinate > 1.0:
        raise DeterministicBlockIdError(f"{field_name} must be within [0, 1]")
    return coordinate


def _normalize_box(box: object) -> dict[str, float]:
    if not isinstance(box, dict):
        raise DeterministicBlockIdError("normalized_box must be a dict")
    left = _require_coordinate(box.get("left"), "normalized_box.left")
    top = _require_coordinate(box.get("top"), "normalized_box.top")
    right = _require_coordinate(box.get("right"), "normalized_box.right")
    bottom = _require_coordinate(box.get("bottom"), "normalized_box.bottom")
    if left >= right:
        raise DeterministicBlockIdError(
            "normalized_box.left must be < normalized_box.right"
        )
    if top >= bottom:
        raise DeterministicBlockIdError(
            "normalized_box.top must be < normalized_box.bottom"
        )
    return {
        "left": left,
        "top": top,
        "right": right,
        "bottom": bottom,
    }


def _normalize_block_type(value: object) -> str:
    block_type = _require_non_empty(value, "block_type").upper()
    if block_type not in BLOCK_TYPES:
        raise DeterministicBlockIdError(
            f"Unknown block_type '{block_type}'. Allowed: {list(BLOCK_TYPES)}"
        )
    return block_type


def _normalize_text(value: object) -> str | None:
    if value is None:
        return None
    if not isinstance(value, str):
        raise DeterministicBlockIdError("text must be a string when provided")
    normalized = re.sub(r"\s+", " ", value).strip()
    return normalized or None


def _canonical_json(payload: dict[str, object]) -> str:
    return json.dumps(payload, sort_keys=True, separators=(",", ":"), ensure_ascii=True)


def _hash_identity(
    manifest: DeterministicManifest,
    candidate_payload: dict[str, object],
) -> str:
    seed = {
        "candidate": candidate_payload,
        "manifest": manifest.identity_payload(),
    }
    digest = hashlib.sha256(_canonical_json(seed).encode("utf-8")).hexdigest()
    return digest[:IDENTITY_HASH_LENGTH]


def _sanitize_version(value: str) -> str:
    return re.sub(r"[^a-z0-9]+", "-", value.lower()).strip("-")


def _prepare_candidates(
    candidates: list[NormalizedBlockCandidate],
    manifest: DeterministicManifest,
) -> list[_PreparedCandidate]:
    prepared: list[_PreparedCandidate] = []
    collisions: dict[str, int] = {}
    for candidate in candidates:
        payload = candidate.canonical_payload()
        canonical_json = _canonical_json(payload)
        collisions[canonical_json] = collisions.get(canonical_json, 0) + 1
        prepared.append(
            _PreparedCandidate(
                candidate=candidate,
                canonical_payload=payload,
                canonical_json=canonical_json,
                identity_hash=_hash_identity(manifest, payload),
            )
        )

    duplicate_identities = [
        canonical_json for canonical_json, count in collisions.items() if count > 1
    ]
    if duplicate_identities:
        raise DeterministicBlockIdError(
            "normalized block identity collision detected; deterministic block_id "
            "generation requires unique canonical inputs per block"
        )
    return prepared


def generate_block_identities(
    candidates: list[NormalizedBlockCandidate],
    *,
    manifest: DeterministicManifest,
) -> tuple[CanonicalBlockIdentity, ...]:
    prepared = _prepare_candidates(candidates, manifest)
    prepared.sort(
        key=lambda item: (
            item.canonical_payload["page"],
            item.canonical_payload["normalizedBox"]["top"],
            item.canonical_payload["normalizedBox"]["left"],
            item.canonical_payload["normalizedBox"]["bottom"],
            item.canonical_payload["normalizedBox"]["right"],
            item.canonical_payload.get("text") or "",
            item.canonical_payload["blockType"],
            item.identity_hash,
        )
    )

    version_token = _sanitize_version(manifest.algo_version)
    identities: list[CanonicalBlockIdentity] = []
    for ordinal, item in enumerate(prepared):
        canonical_payload = item.canonical_payload
        block_id = (
            f"block-{version_token}-p{canonical_payload['page']:04d}-"
            f"{ordinal:04d}-{item.identity_hash}"
        )
        identities.append(
            CanonicalBlockIdentity(
                block_id=block_id,
                page=canonical_payload["page"],
                block_type=canonical_payload["blockType"],
                normalized_box=canonical_payload["normalizedBox"],
                text=canonical_payload.get("text"),
                source_ref=item.candidate.source_ref,
            )
        )
    return tuple(identities)
