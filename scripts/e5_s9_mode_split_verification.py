#!/usr/bin/env python3
"""Focused verification harness for E5-S9 preview/export mode split."""

from __future__ import annotations

import argparse
import json
import math
import pathlib
import subprocess
import sys
import time


ROOT = pathlib.Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from scripts.render_job_invariants import (  # noqa: E402
    compare_semantic_contracts,
    build_semantic_contract,
    evaluate_render_submit,
)


def _git_short_sha() -> str:
    try:
        return (
            subprocess.check_output(
                ["git", "rev-parse", "--short", "HEAD"],
                cwd=ROOT,
                text=True,
            )
            .strip()
        )
    except Exception:
        return "unknown"


def _percentile(values: list[float], percentile: float) -> float:
    if not values:
        raise ValueError("values must be non-empty")
    if len(values) == 1:
        return values[0]
    rank = (len(values) - 1) * percentile
    lower = math.floor(rank)
    upper = math.ceil(rank)
    if lower == upper:
        return values[lower]
    fraction = rank - lower
    return values[lower] + (values[upper] - values[lower]) * fraction


def _benchmark_mode(mode: str, iterations: int, runs: int) -> dict[str, object]:
    run_summaries: list[dict[str, float]] = []
    per_run_p95: list[float] = []
    per_run_median: list[float] = []

    for _ in range(runs):
        samples_us: list[float] = []
        for _ in range(iterations):
            start = time.perf_counter_ns()
            evaluate_render_submit(
                [],
                workspace_id="ws-e5-s9",
                document_id="doc-e5-s9",
                endpoint="/v2/render",
                actor_id="actor-e5-s9",
                idempotency_key_hash="idem-e5-s9",
                request_hash="reqhash-e5-s9",
                delivery_mode=mode,
            )
            elapsed_us = (time.perf_counter_ns() - start) / 1000.0
            samples_us.append(elapsed_us)
        samples_us.sort()
        median_us = _percentile(samples_us, 0.50)
        p95_us = _percentile(samples_us, 0.95)
        run_summaries.append(
            {
                "median_us": round(median_us, 3),
                "p95_us": round(p95_us, 3),
                "min_us": round(samples_us[0], 3),
                "max_us": round(samples_us[-1], 3),
            }
        )
        per_run_median.append(median_us)
        per_run_p95.append(p95_us)

    return {
        "delivery_mode": mode,
        "iterations_per_run": iterations,
        "runs": runs,
        "run_summaries": run_summaries,
        "median_of_run_medians_us": round(sorted(per_run_median)[len(per_run_median) // 2], 3),
        "median_of_run_p95_us": round(sorted(per_run_p95)[len(per_run_p95) // 2], 3),
    }


def _build_semantic_report() -> dict[str, object]:
    preview_match = build_semantic_contract(
        mapping_digest="map-e5-s9-v1",
        fallback_decision="solid_patch",
        warning_codes=("WARN_COMPLEX_BG", "WARN_OVERFLOW_UNRESOLVED"),
        error_code=None,
        manifest_fingerprint="manifest-e5-s9-v1",
    )
    export_match = build_semantic_contract(
        mapping_digest="map-e5-s9-v1",
        fallback_decision="solid_patch",
        warning_codes=("WARN_OVERFLOW_UNRESOLVED", "WARN_COMPLEX_BG"),
        error_code=None,
        manifest_fingerprint="manifest-e5-s9-v1",
    )
    export_mismatch = build_semantic_contract(
        mapping_digest="map-e5-s9-v1",
        fallback_decision="inpaint_ns",
        warning_codes=("WARN_COMPLEX_BG", "WARN_OVERFLOW_UNRESOLVED"),
        error_code=None,
        manifest_fingerprint="manifest-e5-s9-v1",
    )

    match = compare_semantic_contracts(preview_match, export_match)
    mismatch = compare_semantic_contracts(preview_match, export_mismatch)
    return {
        "match_case": {
            "status": match.status,
            "mismatch_fields": list(match.mismatch_fields),
            "preview_contract": {
                "mapping_digest": preview_match.mapping_digest,
                "fallback_decision": preview_match.fallback_decision,
                "warning_codes": list(preview_match.warning_codes),
                "error_code": preview_match.error_code,
                "manifest_fingerprint": preview_match.manifest_fingerprint,
            },
            "export_contract": {
                "mapping_digest": export_match.mapping_digest,
                "fallback_decision": export_match.fallback_decision,
                "warning_codes": list(export_match.warning_codes),
                "error_code": export_match.error_code,
                "manifest_fingerprint": export_match.manifest_fingerprint,
            },
        },
        "mismatch_case": {
            "status": mismatch.status,
            "mismatch_fields": list(mismatch.mismatch_fields),
            "preview_contract": {
                "mapping_digest": preview_match.mapping_digest,
                "fallback_decision": preview_match.fallback_decision,
                "warning_codes": list(preview_match.warning_codes),
                "error_code": preview_match.error_code,
                "manifest_fingerprint": preview_match.manifest_fingerprint,
            },
            "export_contract": {
                "mapping_digest": export_mismatch.mapping_digest,
                "fallback_decision": export_mismatch.fallback_decision,
                "warning_codes": list(export_mismatch.warning_codes),
                "error_code": export_mismatch.error_code,
                "manifest_fingerprint": export_mismatch.manifest_fingerprint,
            },
        },
    }


def build_report(iterations: int, runs: int) -> dict[str, object]:
    preview = _benchmark_mode("preview", iterations, runs)
    export = _benchmark_mode("export", iterations, runs)
    preview_p95 = float(preview["median_of_run_p95_us"])
    export_p95 = float(export["median_of_run_p95_us"])
    delta_pct = round(((export_p95 - preview_p95) / preview_p95) * 100.0, 3)
    return {
        "issue_id": "TextBridge-urf.6.9.3",
        "story_ref": "E5-S9",
        "commit_sha": _git_short_sha(),
        "environment": "local-contract-validation",
        "benchmark": {
            "preview": preview,
            "export": export,
            "comparison": {
                "metric": "median_of_run_p95_us",
                "preview_us": round(preview_p95, 3),
                "export_us": round(export_p95, 3),
                "delta_us": round(export_p95 - preview_p95, 3),
                "delta_pct": delta_pct,
            },
        },
        "semantic_diff": _build_semantic_report(),
    }


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--iterations", type=int, default=2000)
    parser.add_argument("--runs", type=int, default=3)
    args = parser.parse_args()
    print(json.dumps(build_report(args.iterations, args.runs), indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
