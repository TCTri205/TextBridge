#!/usr/bin/env python3
"""Repo-local perf smoke harness for E6-S7 large-document virtualization."""

from __future__ import annotations

import argparse
import importlib.util
import json
import pathlib
import statistics
import sys
import time
from dataclasses import asdict, dataclass


ROOT = pathlib.Path(__file__).resolve().parents[1]
MODULE_PATH = ROOT / "scripts" / "large_document_virtualization_invariants.py"


def load_module(module_name: str, file_path: pathlib.Path):
    spec = importlib.util.spec_from_file_location(module_name, file_path)
    if spec is None or spec.loader is None:
        raise RuntimeError(f"Unable to load module from {file_path}")
    module = importlib.util.module_from_spec(spec)
    sys.modules[module_name] = module
    spec.loader.exec_module(module)
    return module


@dataclass(frozen=True)
class Scenario:
    name: str
    current_page: int
    total_pages: int
    text_block_count: int
    is_background: bool


def percentile(sorted_values: list[int], ratio: float) -> int:
    if not sorted_values:
        raise ValueError("percentile requires at least one value")
    index = max(0, min(len(sorted_values) - 1, round((len(sorted_values) - 1) * ratio)))
    return sorted_values[index]


def run_scenario(module, scenario: Scenario, iterations: int) -> dict[str, object]:
    samples_ns: list[int] = []
    first_observation: dict[str, object] | None = None

    for _ in range(iterations):
        started = time.perf_counter_ns()
        mode = module.derive_large_document_mode(text_block_count=scenario.text_block_count)
        prefetch_radius = 0 if mode == "degraded" or scenario.is_background else module.LARGE_DOCUMENT_PREFETCH_RADIUS
        window = module.derive_blocks_window_request(
            current_page=scenario.current_page,
            total_pages=scenario.total_pages,
            prefetch_radius=prefetch_radius,
        )
        loaded_page_range = module.derive_loaded_page_range(
            current_page=scenario.current_page,
            total_pages=scenario.total_pages,
            prefetch_radius=prefetch_radius,
        )
        prefetch_behavior = module.derive_prefetch_behavior(
            mode=mode,
            is_background=scenario.is_background,
        )
        elapsed = time.perf_counter_ns() - started
        samples_ns.append(elapsed)

        if first_observation is None:
            first_observation = {
                "mode": mode,
                "prefetch_radius": prefetch_radius,
                "window": asdict(window),
                "loaded_page_range": loaded_page_range,
                "prefetch_behavior": prefetch_behavior,
            }

    sorted_samples = sorted(samples_ns)
    return {
        "scenario": scenario.name,
        "iterations": iterations,
        "observation": first_observation,
        "metrics_us": {
            "min": round(sorted_samples[0] / 1000, 3),
            "median": round(statistics.median(sorted_samples) / 1000, 3),
            "p95": round(percentile(sorted_samples, 0.95) / 1000, 3),
            "max": round(sorted_samples[-1] / 1000, 3),
        },
    }


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser()
    parser.add_argument("--iterations", type=int, default=20000)
    return parser


def main() -> int:
    args = build_parser().parse_args()
    if args.iterations <= 0:
        raise SystemExit("--iterations must be positive")

    module = load_module("large_document_virtualization_invariants", MODULE_PATH)
    scenarios = [
        Scenario(
            name="standard_neighbor_prefetch",
            current_page=8,
            total_pages=24,
            text_block_count=1800,
            is_background=False,
        ),
        Scenario(
            name="degraded_viewport_only",
            current_page=8,
            total_pages=24,
            text_block_count=3600,
            is_background=False,
        ),
        Scenario(
            name="background_tab_viewport_only",
            current_page=8,
            total_pages=24,
            text_block_count=1800,
            is_background=True,
        ),
        Scenario(
            name="edge_clamp",
            current_page=0,
            total_pages=2,
            text_block_count=1800,
            is_background=False,
        ),
    ]

    results = [run_scenario(module, scenario, args.iterations) for scenario in scenarios]
    payload = {
        "story": "E6-S7",
        "issue": "TextBridge-urf.7.7.3",
        "iterations": args.iterations,
        "results": results,
    }
    json.dump(payload, sys.stdout, indent=2)
    sys.stdout.write("\n")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
