#!/usr/bin/env python3
"""Check contract enum drift across OpenAPI, JSON Schema, and FE contracts."""

from __future__ import annotations

import json
import re
import sys
from dataclasses import dataclass
from datetime import datetime, timezone
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
OPENAPI_PATH = ROOT / "docs" / "04_API_Contracts" / "openapi.v2.1.full.yaml"
SCHEMA_COMMON_PATH = ROOT / "docs" / "04_API_Contracts" / "jsonschema" / "common.v2.schema.json"
FE_CONTRACT_PATH = ROOT / "docs" / "06_Frontend_Design" / "Frontend_Interface_Contracts_V21.md"
REPORT_DIR = ROOT / "docs" / "00_Documentation_Standards"
REPORT_MD_PATH = REPORT_DIR / "Contract_Drift_Report.md"
REPORT_JSON_PATH = REPORT_DIR / "Contract_Drift_Report.json"

ENUM_NAMES = [
    "DocumentStatusV2",
    "SnapshotStatusV2",
    "RenderJobStatusV2",
    "BlockTypeV2",
    "RenderModeV2",
    "QualityModeV2",
    "DomainProfileV2",
    "WarningCodeV2",
    "ErrorCodeV2",
]


@dataclass
class DriftResult:
    enum_name: str
    passed: bool
    openapi: list[str]
    jsonschema: list[str]
    frontend: list[str]
    message: str


def parse_inline_enum(values: str) -> list[str]:
    return [item.strip() for item in values.split(",") if item.strip()]


def parse_openapi_enums(openapi_text: str) -> dict[str, list[str]]:
    lines = openapi_text.splitlines()
    enums: dict[str, list[str]] = {}

    i = 0
    while i < len(lines):
        line = lines[i]
        match_key = re.match(r"^\s{4}([A-Za-z0-9_]+):\s*$", line)
        if not match_key:
            i += 1
            continue

        key = match_key.group(1)
        if key not in ENUM_NAMES:
            i += 1
            continue

        values: list[str] = []
        j = i + 1
        while j < len(lines):
            current = lines[j]
            if re.match(r"^\s{4}[A-Za-z0-9_]+:\s*$", current):
                break

            inline_match = re.match(r"^\s{6}enum:\s*\[(.*)\]\s*$", current)
            if inline_match:
                values = parse_inline_enum(inline_match.group(1))
                j += 1
                break

            if re.match(r"^\s{6}enum:\s*$", current):
                j += 1
                while j < len(lines):
                    item_line = lines[j]
                    item_match = re.match(r"^\s{8}-\s+(.+?)\s*$", item_line)
                    if not item_match:
                        break
                    values.append(item_match.group(1).strip())
                    j += 1
                break

            j += 1

        enums[key] = values
        i = j

    return enums


def parse_jsonschema_enums(schema_path: Path) -> dict[str, list[str]]:
    data = json.loads(schema_path.read_text(encoding="utf-8"))
    defs = data.get("$defs", {})
    result: dict[str, list[str]] = {}
    for name in ENUM_NAMES:
        enum_values = defs.get(name, {}).get("enum", [])
        if isinstance(enum_values, list):
            result[name] = [str(v) for v in enum_values]
        else:
            result[name] = []
    return result


def parse_frontend_enums(fe_text: str) -> dict[str, list[str]]:
    result: dict[str, list[str]] = {}
    for name in ENUM_NAMES:
        pattern = rf"export type {name}\s*=\s*(.*?);"
        match = re.search(pattern, fe_text, flags=re.DOTALL)
        if not match:
            result[name] = []
            continue
        values = re.findall(r"'([^']+)'", match.group(1))
        result[name] = values
    return result


def compare_enums(
    openapi_enums: dict[str, list[str]],
    jsonschema_enums: dict[str, list[str]],
    frontend_enums: dict[str, list[str]],
) -> list[DriftResult]:
    results: list[DriftResult] = []
    for name in ENUM_NAMES:
        oa = openapi_enums.get(name, [])
        js = jsonschema_enums.get(name, [])
        fe = frontend_enums.get(name, [])

        if not oa or not js or not fe:
            missing = []
            if not oa:
                missing.append("openapi")
            if not js:
                missing.append("jsonschema")
            if not fe:
                missing.append("frontend")
            results.append(
                DriftResult(
                    enum_name=name,
                    passed=False,
                    openapi=oa,
                    jsonschema=js,
                    frontend=fe,
                    message=f"missing enum definition in: {', '.join(missing)}",
                )
            )
            continue

        if oa == js == fe:
            results.append(
                DriftResult(
                    enum_name=name,
                    passed=True,
                    openapi=oa,
                    jsonschema=js,
                    frontend=fe,
                    message="aligned",
                )
            )
            continue

        results.append(
            DriftResult(
                enum_name=name,
                passed=False,
                openapi=oa,
                jsonschema=js,
                frontend=fe,
                message="value/order mismatch across sources",
            )
        )
    return results


def build_markdown_report(results: list[DriftResult], drift_count: int) -> str:
    lines = [
        "# Contract Drift Report",
        "",
        f"- Generated at: {datetime.now(timezone.utc).isoformat()}",
        "- Scope: `openapi.v2.1.full.yaml` + `jsonschema/common.v2.schema.json` + `Frontend_Interface_Contracts_V21.md`",
        f"- Result: {'PASS' if drift_count == 0 else 'FAIL'} (drift_count={drift_count})",
        "",
        "| Enum | Status | Notes |",
        "| :-- | :--: | :-- |",
    ]

    for row in results:
        lines.append(f"| `{row.enum_name}` | {'PASS' if row.passed else 'FAIL'} | {row.message} |")

    lines.append("")
    lines.append("## Drift Details")
    if drift_count == 0:
        lines.append("- None")
    else:
        for row in results:
            if row.passed:
                continue
            lines.append(f"- `{row.enum_name}`")
            lines.append(f"  - openapi: {row.openapi}")
            lines.append(f"  - jsonschema: {row.jsonschema}")
            lines.append(f"  - frontend: {row.frontend}")

    lines.append("")
    return "\n".join(lines)


def write_reports(results: list[DriftResult], drift_count: int) -> None:
    REPORT_DIR.mkdir(parents=True, exist_ok=True)

    payload = {
        "generated_at": datetime.now(timezone.utc).isoformat(),
        "drift_count": drift_count,
        "result": "pass" if drift_count == 0 else "fail",
        "sources": {
            "openapi": OPENAPI_PATH.relative_to(ROOT).as_posix(),
            "jsonschema": SCHEMA_COMMON_PATH.relative_to(ROOT).as_posix(),
            "frontend": FE_CONTRACT_PATH.relative_to(ROOT).as_posix(),
        },
        "checks": [
            {
                "enum": row.enum_name,
                "status": "pass" if row.passed else "fail",
                "message": row.message,
                "openapi": row.openapi,
                "jsonschema": row.jsonschema,
                "frontend": row.frontend,
            }
            for row in results
        ],
    }

    REPORT_JSON_PATH.write_text(json.dumps(payload, ensure_ascii=True, indent=2) + "\n", encoding="utf-8")
    REPORT_MD_PATH.write_text(build_markdown_report(results, drift_count), encoding="utf-8")


def main() -> int:
    for path in [OPENAPI_PATH, SCHEMA_COMMON_PATH, FE_CONTRACT_PATH]:
        if not path.is_file():
            print(f"FAIL: missing required input file: {path.relative_to(ROOT).as_posix()}")
            return 2

    openapi_enums = parse_openapi_enums(OPENAPI_PATH.read_text(encoding="utf-8"))
    jsonschema_enums = parse_jsonschema_enums(SCHEMA_COMMON_PATH)
    frontend_enums = parse_frontend_enums(FE_CONTRACT_PATH.read_text(encoding="utf-8"))

    results = compare_enums(openapi_enums, jsonschema_enums, frontend_enums)
    drift_count = sum(1 for row in results if not row.passed)

    write_reports(results, drift_count)

    print(f"Contract drift check completed: drift_count={drift_count}")
    print(f"Report: {REPORT_MD_PATH.relative_to(ROOT).as_posix()}")
    print(f"Report JSON: {REPORT_JSON_PATH.relative_to(ROOT).as_posix()}")

    return 0 if drift_count == 0 else 1


if __name__ == "__main__":
    sys.exit(main())
