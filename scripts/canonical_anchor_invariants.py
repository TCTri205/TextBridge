#!/usr/bin/env python3
"""Canonical anchor helpers for E4-S5.

This module encodes the repo-local implementation slice for:
- deterministic canonical anchor emission using `[Text]{#block_id}`,
- bounded text normalization for Latin, Vietnamese diacritics, and basic CJK,
- stable 1:1 anchor validation reports ordered by `block_id`.
"""

from __future__ import annotations

from dataclasses import dataclass
from collections import Counter
import re
import unicodedata


ERROR_MAPPING_FAILED = "ERROR_MAPPING_FAILED"
ERROR_ANCHOR_NORMALIZATION_FAILED = "ERROR_ANCHOR_NORMALIZATION_FAILED"
ANCHOR_NORMALIZATION_POLICY_VERSION = "anchor-normalization-v1"
_ZERO_WIDTH_CHARACTERS = ("\u200b", "\u200c", "\u200d", "\ufeff", "\u2060")
_ANCHOR_PATTERN = re.compile(r"\[(?P<text>[^\[\]]+)\]\{#(?P<block_id>[A-Za-z0-9._:-]+)\}")


class CanonicalAnchorInvariantError(ValueError):
    """Raised when anchor normalization or mapping invariants are violated."""

    def __init__(self, code: str, message: str):
        super().__init__(message)
        self.code = code
        self.message = message

    def to_payload(self) -> dict[str, str]:
        return {"code": self.code, "message": self.message}


@dataclass(frozen=True)
class CanonicalTextBlock:
    block_id: str
    text: str


@dataclass(frozen=True)
class CanonicalAnchor:
    block_id: str
    text: str
    raw_anchor: str

    def to_payload(self) -> dict[str, str]:
        return {
            "blockId": self.block_id,
            "text": self.text,
            "rawAnchor": self.raw_anchor,
        }


@dataclass(frozen=True)
class AnchorValidationReport:
    ok: bool
    code: str | None
    normalization_policy_version: str
    anchors: tuple[CanonicalAnchor, ...]
    missing_anchors: tuple[str, ...]
    duplicate_anchors: tuple[str, ...]
    orphan_anchors: tuple[str, ...]

    def to_payload(self) -> dict[str, object]:
        return {
            "ok": self.ok,
            "code": self.code,
            "normalizationPolicyVersion": self.normalization_policy_version,
            "anchors": [anchor.to_payload() for anchor in self.anchors],
            "missingAnchors": list(self.missing_anchors),
            "duplicateAnchors": list(self.duplicate_anchors),
            "orphanAnchors": list(self.orphan_anchors),
        }


def _require_block_id(value: object) -> str:
    if not isinstance(value, str):
        raise CanonicalAnchorInvariantError(
            ERROR_ANCHOR_NORMALIZATION_FAILED,
            "block_id must be a string",
        )
    normalized = value.strip()
    if not normalized:
        raise CanonicalAnchorInvariantError(
            ERROR_ANCHOR_NORMALIZATION_FAILED,
            "block_id must be non-empty",
        )
    return normalized


def _decode_text(value: object) -> str:
    if isinstance(value, bytes):
        try:
            return value.decode("utf-8-sig")
        except UnicodeDecodeError as exc:
            raise CanonicalAnchorInvariantError(
                ERROR_ANCHOR_NORMALIZATION_FAILED,
                "text must decode as utf-8",
            ) from exc
    if not isinstance(value, str):
        raise CanonicalAnchorInvariantError(
            ERROR_ANCHOR_NORMALIZATION_FAILED,
            "text must be a string or utf-8 bytes",
        )
    return value


def normalize_anchor_text(value: object) -> str:
    text = _decode_text(value)
    for character in _ZERO_WIDTH_CHARACTERS:
        text = text.replace(character, "")

    normalized = unicodedata.normalize("NFC", text)
    normalized = normalized.replace("\r\n", "\n").replace("\r", "\n")
    normalized = re.sub(r"\s+", " ", normalized).strip()
    if not normalized:
        raise CanonicalAnchorInvariantError(
            ERROR_ANCHOR_NORMALIZATION_FAILED,
            "normalized text must be non-empty",
        )

    for character in normalized:
        category = unicodedata.category(character)
        if category in {"Cc", "Cs"}:
            raise CanonicalAnchorInvariantError(
                ERROR_ANCHOR_NORMALIZATION_FAILED,
                "normalized text contains unsupported control characters",
            )
    if "[" in normalized or "]" in normalized:
        raise CanonicalAnchorInvariantError(
            ERROR_ANCHOR_NORMALIZATION_FAILED,
            "normalized text cannot contain '[' or ']' in canonical anchors",
        )
    return normalized


def canonicalize_text_blocks(blocks: object) -> tuple[CanonicalTextBlock, ...]:
    if not isinstance(blocks, list):
        raise CanonicalAnchorInvariantError(
            ERROR_ANCHOR_NORMALIZATION_FAILED,
            "blocks must be a list",
        )

    canonical_blocks: list[CanonicalTextBlock] = []
    seen_ids: set[str] = set()
    for block in blocks:
        if not isinstance(block, dict):
            raise CanonicalAnchorInvariantError(
                ERROR_ANCHOR_NORMALIZATION_FAILED,
                "each block must be a dict",
            )
        if block.get("blockType") != "TEXT":
            continue

        block_id = _require_block_id(block.get("id"))
        if block_id in seen_ids:
            raise CanonicalAnchorInvariantError(
                ERROR_ANCHOR_NORMALIZATION_FAILED,
                f"duplicate TEXT block id '{block_id}'",
            )
        seen_ids.add(block_id)

        source_text = block.get("text", block.get("originalText"))
        canonical_blocks.append(
            CanonicalTextBlock(
                block_id=block_id,
                text=normalize_anchor_text(source_text),
            )
        )

    return tuple(sorted(canonical_blocks, key=lambda block: block.block_id))


def build_canonical_markdown(blocks: object) -> str:
    canonical_blocks = canonicalize_text_blocks(blocks)
    return "\n".join(
        f"[{block.text}]{{#{block.block_id}}}"
        for block in canonical_blocks
    )


def parse_canonical_anchors(markdown: object) -> tuple[CanonicalAnchor, ...]:
    normalized_markdown = _decode_text(markdown)
    anchors: list[CanonicalAnchor] = []
    consumed = [False] * len(normalized_markdown)

    for match in _ANCHOR_PATTERN.finditer(normalized_markdown):
        for index in range(match.start(), match.end()):
            consumed[index] = True
        block_id = _require_block_id(match.group("block_id"))
        text = normalize_anchor_text(match.group("text"))
        anchors.append(
            CanonicalAnchor(
                block_id=block_id,
                text=text,
                raw_anchor=match.group(0),
            )
        )

    for index, character in enumerate(normalized_markdown):
        if consumed[index]:
            continue
        if character in "[]{}#" and character.strip():
            raise CanonicalAnchorInvariantError(
                ERROR_ANCHOR_NORMALIZATION_FAILED,
                "markdown contains malformed canonical anchor syntax",
            )

    return tuple(anchors)


def validate_anchor_mapping(blocks: object, markdown: object) -> AnchorValidationReport:
    canonical_blocks = canonicalize_text_blocks(blocks)
    anchors = parse_canonical_anchors(markdown)

    expected_ids = tuple(block.block_id for block in canonical_blocks)
    expected_id_set = set(expected_ids)
    anchor_counts = Counter(anchor.block_id for anchor in anchors)

    missing_anchors = tuple(
        sorted(block_id for block_id in expected_ids if anchor_counts.get(block_id, 0) == 0)
    )
    duplicate_anchors = tuple(
        sorted(block_id for block_id, count in anchor_counts.items() if count > 1 and block_id in expected_id_set)
    )
    orphan_anchors = tuple(
        sorted(block_id for block_id in anchor_counts if block_id not in expected_id_set)
    )
    ok = not missing_anchors and not duplicate_anchors and not orphan_anchors
    return AnchorValidationReport(
        ok=ok,
        code=None if ok else ERROR_MAPPING_FAILED,
        normalization_policy_version=ANCHOR_NORMALIZATION_POLICY_VERSION,
        anchors=anchors,
        missing_anchors=missing_anchors,
        duplicate_anchors=duplicate_anchors,
        orphan_anchors=orphan_anchors,
    )
