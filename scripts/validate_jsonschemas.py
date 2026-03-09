from __future__ import annotations

import json
import sys
from pathlib import Path

from jsonschema import Draft202012Validator, ValidationError  # type: ignore[import-untyped]
from referencing import Registry, Resource


ROOT = Path(__file__).resolve().parents[1]
SCHEMA_DIR = ROOT / "docs" / "04_API_Contracts" / "jsonschema"
EXAMPLES_DIR = SCHEMA_DIR / "examples"


def load_json(path: Path) -> dict:
    return json.loads(path.read_text(encoding="utf-8"))


def build_registry(schema_dir: Path) -> Registry:
    registry = Registry()
    for schema_path in schema_dir.glob("*.json"):
        schema = load_json(schema_path)
        resource = Resource.from_contents(schema)
        registry = registry.with_resource(schema_path.name, resource)
        schema_id = schema.get("$id")
        if isinstance(schema_id, str):
            registry = registry.with_resource(schema_id, resource)
    return registry


def validate_case(schema_file: str, payload_file: str, should_pass: bool, registry: Registry) -> tuple[bool, str]:
    schema_path = SCHEMA_DIR / schema_file
    payload_path = EXAMPLES_DIR / payload_file

    schema = load_json(schema_path)
    payload = load_json(payload_path)

    validator = Draft202012Validator(schema=schema, registry=registry)

    try:
        validator.validate(payload)
        if should_pass:
            return True, f"PASS: {payload_file} valid for {schema_file}"
        return False, f"FAIL: {payload_file} unexpectedly valid for {schema_file}"
    except ValidationError as err:
        if should_pass:
            return False, f"FAIL: {payload_file} invalid for {schema_file}: {err.message}"
        return True, f"PASS: {payload_file} rejected by {schema_file}"


def main() -> int:
    if not SCHEMA_DIR.exists() or not EXAMPLES_DIR.exists():
        print("Schema directory or examples directory not found.")
        return 2

    registry = build_registry(SCHEMA_DIR)

    matrix = [
        ("patch-layout-request.v2.schema.json", "valid_patch_layout.json", True),
        ("patch-layout-request.v2.schema.json", "invalid_patch_layout_missing_base.json", False),
        ("render-request.v2.schema.json", "valid_render_request.json", True),
        ("render-request.v2.schema.json", "invalid_render_request_missing_domain.json", False),
        ("upload-url-response.v2.schema.json", "valid_upload_url_response.json", True),
        ("upload-url-response.v2.schema.json", "invalid_upload_url_response_missing_headers.json", False),
        ("block.v2.schema.json", "valid_block.json", True),
        ("block.v2.schema.json", "invalid_block_unknown_type.json", False),
        ("layout-document.v2.schema.json", "valid_layout_document.json", True),
        ("layout-document.v2.schema.json", "invalid_layout_document_bad_status.json", False),
        ("render-job.v2.schema.json", "valid_render_job.json", True),
        ("render-job.v2.schema.json", "invalid_render_job_progress_over_100.json", False),
        ("document-list-data.v2.schema.json", "valid_document_list_data.json", True),
        ("document-list-data.v2.schema.json", "invalid_document_list_data_bad_status.json", False),
        ("document-history.v2.schema.json", "valid_document_history.json", True),
        ("document-history.v2.schema.json", "invalid_document_history_bad_snapshot_status.json", False),
        ("blocks-data.v2.schema.json", "valid_blocks_data.json", True),
        ("blocks-data.v2.schema.json", "valid_blocks_data_windowed.json", True),
        ("blocks-data.v2.schema.json", "invalid_blocks_data_missing_block_id.json", False),
        ("blocks-data.v2.schema.json", "invalid_blocks_data_with_editable_flag.json", False),
        ("error-response.v2.schema.json", "valid_error_snapshot_conflict.json", True),
        ("error-response.v2.schema.json", "invalid_error_unknown_code.json", False),
        ("api-audit-log-event.v2.schema.json", "valid_api_audit_log_event_allow.json", True),
        ("api-audit-log-event.v2.schema.json", "valid_api_audit_log_event_reject.json", True),
        ("api-audit-log-event.v2.schema.json", "invalid_api_audit_log_event_missing_result_code.json", False),
    ]

    all_passed = True
    for schema_file, payload_file, should_pass in matrix:
        ok, message = validate_case(schema_file, payload_file, should_pass, registry)
        print(message)
        if not ok:
            all_passed = False

    if all_passed:
        print("All JSON schema validation tests passed.")
        return 0

    print("JSON schema validation tests failed.")
    return 1


if __name__ == "__main__":
    sys.exit(main())
