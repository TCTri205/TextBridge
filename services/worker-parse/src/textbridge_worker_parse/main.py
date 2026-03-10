from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True)
class ParseJob:
    job_id: str
    profile: str
    source_uri: str


def bootstrap_parse_worker() -> ParseJob:
    return ParseJob(
        job_id="bootstrap-parse",
        profile="local-8gb",
        source_uri="workspace://bootstrap/input",
    )


def main() -> int:
    bootstrap_parse_worker()
    return 0
