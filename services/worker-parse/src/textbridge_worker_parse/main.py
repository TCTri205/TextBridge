from __future__ import annotations

from dataclasses import dataclass
import json
from pathlib import Path


CANONICAL_RUNTIME_PROFILE_PATH = (
    Path(__file__).resolve().parents[4]
    / "packages"
    / "config"
    / "src"
    / "canonical-runtime-profile.json"
)
OBSERVABILITY_PACK_PATH = (
    Path(__file__).resolve().parents[4]
    / "packages"
    / "config"
    / "src"
    / "observability-pack.json"
)


def load_canonical_runtime_profile() -> dict[str, object]:
    return json.loads(CANONICAL_RUNTIME_PROFILE_PATH.read_text(encoding="utf-8"))


def load_observability_pack() -> dict[str, object]:
    return json.loads(OBSERVABILITY_PACK_PATH.read_text(encoding="utf-8"))


@dataclass(frozen=True)
class ParseJob:
    job_id: str
    profile: str
    source_uri: str
    worker_concurrency: int
    queue_prefetch: int
    thread_caps: dict[str, str]
    retry_policies: dict[str, dict[str, object]]
    observability_pack: dict[str, object]


def bootstrap_parse_worker() -> ParseJob:
    runtime_profile = load_canonical_runtime_profile()
    observability_pack = load_observability_pack()
    worker = runtime_profile["worker"]
    return ParseJob(
        job_id="bootstrap-parse",
        profile=str(runtime_profile["profileName"]),
        source_uri="workspace://bootstrap/input",
        worker_concurrency=int(worker["concurrency"]),
        queue_prefetch=int(worker["queuePrefetch"]),
        thread_caps=dict(worker["threadCaps"]),
        retry_policies=dict(runtime_profile["retryPolicies"]),
        observability_pack={
            "story_ref": observability_pack["storyRef"],
            "allowed_label_keys": list(observability_pack["lowCardinalityPolicy"]["allowedLabelKeys"]),
            "signals": [
                signal
                for signal in observability_pack["signals"]
                if "worker-parse" in signal["services"]
            ],
        },
    )


def main() -> int:
    bootstrap_parse_worker()
    return 0
