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


def load_canonical_runtime_profile() -> dict[str, object]:
    return json.loads(CANONICAL_RUNTIME_PROFILE_PATH.read_text(encoding="utf-8"))


@dataclass(frozen=True)
class RenderJob:
    job_id: str
    profile: str
    source_uri: str
    worker_concurrency: int
    queue_prefetch: int
    thread_caps: dict[str, str]
    retry_policies: dict[str, dict[str, object]]


def bootstrap_render_worker() -> RenderJob:
    runtime_profile = load_canonical_runtime_profile()
    worker = runtime_profile["worker"]
    return RenderJob(
        job_id="bootstrap-render",
        profile=str(runtime_profile["profileName"]),
        source_uri="workspace://bootstrap/output",
        worker_concurrency=int(worker["concurrency"]),
        queue_prefetch=int(worker["queuePrefetch"]),
        thread_caps=dict(worker["threadCaps"]),
        retry_policies=dict(runtime_profile["retryPolicies"]),
    )


def main() -> int:
    bootstrap_render_worker()
    return 0
