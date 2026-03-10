from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True)
class RenderJob:
    job_id: str
    profile: str
    source_uri: str


def bootstrap_render_worker() -> RenderJob:
    return RenderJob(
        job_id="bootstrap-render",
        profile="local-8gb",
        source_uri="workspace://bootstrap/output",
    )


def main() -> int:
    bootstrap_render_worker()
    return 0
