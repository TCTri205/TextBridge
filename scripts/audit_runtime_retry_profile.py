from __future__ import annotations

import argparse
import importlib.util
import json
from pathlib import Path
import sys
from typing import Any


ROOT = Path(__file__).resolve().parents[1]
CANONICAL_PROFILE_PATH = ROOT / "packages" / "config" / "src" / "canonical-runtime-profile.json"
COMPOSE_PATH = ROOT / "infra" / "docker" / "compose.local-8gb.yml"
PARSE_MAIN_PATH = ROOT / "services" / "worker-parse" / "src" / "textbridge_worker_parse" / "main.py"
RENDER_MAIN_PATH = ROOT / "services" / "worker-render" / "src" / "textbridge_worker_render" / "main.py"


def load_json(path: Path) -> dict[str, Any]:
    return json.loads(path.read_text(encoding="utf-8"))


def load_module(path: Path, module_name: str):
    spec = importlib.util.spec_from_file_location(module_name, path)
    if spec is None or spec.loader is None:
        raise RuntimeError(f"Cannot load module from {path}")
    module = importlib.util.module_from_spec(spec)
    sys.modules[module_name] = module
    spec.loader.exec_module(module)
    return module


def collect_audit() -> dict[str, Any]:
    canonical = load_json(CANONICAL_PROFILE_PATH)
    compose_text = COMPOSE_PATH.read_text(encoding="utf-8")
    parse_module = load_module(PARSE_MAIN_PATH, "textbridge_worker_parse_main")
    render_module = load_module(RENDER_MAIN_PATH, "textbridge_worker_render_main")
    parse_job = parse_module.bootstrap_parse_worker()
    render_job = render_module.bootstrap_render_worker()

    thread_caps = canonical["worker"]["threadCaps"]
    compose_checks = {
        "profile": "TEXTBRIDGE_PROFILE: local-8gb" in compose_text,
        "worker_concurrency": 'TEXTBRIDGE_WORKER_CONCURRENCY: "1"' in compose_text,
        "queue_prefetch": 'TEXTBRIDGE_QUEUE_PREFETCH: "1"' in compose_text,
        "thread_caps": all(f'{key}: "{value}"' in compose_text for key, value in thread_caps.items()),
    }
    worker_checks = {
        "parse_profile": parse_job.profile == canonical["profileName"],
        "render_profile": render_job.profile == canonical["profileName"],
        "parse_concurrency": parse_job.worker_concurrency == canonical["worker"]["concurrency"],
        "render_concurrency": render_job.worker_concurrency == canonical["worker"]["concurrency"],
        "parse_prefetch": parse_job.queue_prefetch == canonical["worker"]["queuePrefetch"],
        "render_prefetch": render_job.queue_prefetch == canonical["worker"]["queuePrefetch"],
        "validation_no_retry": parse_job.retry_policies["validationError"]["maxAttempts"] == 0
        and render_job.retry_policies["validationError"]["maxAttempts"] == 0,
        "timeout_guard_stops_retry": bool(parse_job.retry_policies["timeoutP99Guard"]["stopRetry"])
        and bool(render_job.retry_policies["timeoutP99Guard"]["stopRetry"]),
        "near_oom_retry_capped": parse_job.retry_policies["nearOom"]["maxAttempts"] == 2
        and render_job.retry_policies["nearOom"]["maxAttempts"] == 2,
    }

    checks = {**compose_checks, **worker_checks}
    return {
        "canonical_profile": canonical["profileName"],
        "checks": checks,
        "pass": all(checks.values()),
        "canonical_paths": {
            "profile": str(CANONICAL_PROFILE_PATH.relative_to(ROOT)),
            "compose": str(COMPOSE_PATH.relative_to(ROOT)),
            "parse_worker": str(PARSE_MAIN_PATH.relative_to(ROOT)),
            "render_worker": str(RENDER_MAIN_PATH.relative_to(ROOT)),
        },
        "sequencing_checkpoint": "E7-S2 config lock publish truoc memory/OOM suite E5-S7",
    }


def write_markdown(report: dict[str, Any], path: Path) -> None:
    lines = [
        "# E7-S2 Config Audit",
        "",
        f"- canonical_profile: `{report['canonical_profile']}`",
        f"- pass: `{str(report['pass']).lower()}`",
        f"- sequencing_checkpoint: `{report['sequencing_checkpoint']}`",
        "",
        "## Checks",
        "",
    ]
    for name, value in report["checks"].items():
        lines.append(f"- `{name}`: `{'pass' if value else 'fail'}`")
    lines.extend(
        [
            "",
            "## Canonical Paths",
            "",
        ]
    )
    for name, value in report["canonical_paths"].items():
        lines.append(f"- `{name}`: `{value}`")
    path.write_text("\n".join(lines) + "\n", encoding="utf-8")


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--output-json", type=Path)
    parser.add_argument("--output-md", type=Path)
    args = parser.parse_args()

    report = collect_audit()

    if args.output_json:
        args.output_json.parent.mkdir(parents=True, exist_ok=True)
        args.output_json.write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
    if args.output_md:
        args.output_md.parent.mkdir(parents=True, exist_ok=True)
        write_markdown(report, args.output_md)

    print(json.dumps(report, indent=2))
    return 0 if report["pass"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
