# E5-S9-T3 Semantic Diff Report

- issue_id: `TextBridge-urf.6.9.3`
- story_ref: `E5-S9`
- release_tag: `_release_tag_`
- environment: `local-contract-validation`
- timestamp: `2026-03-10T13:15:15.1034676+07:00`
- operator: `Codex`
- commit_sha: `69410f1`

## Semantic Diff Targets

1. Match case: preview/export contracts differ only by warning-code ordering.
2. Mismatch case: preview/export contracts drift on `fallback_decision`.

## Observed Results

```json
{
  "match_case": {
    "status": "match",
    "mismatch_fields": [],
    "preview_contract": {
      "mapping_digest": "map-e5-s9-v1",
      "fallback_decision": "solid_patch",
      "warning_codes": [
        "WARN_COMPLEX_BG",
        "WARN_OVERFLOW_UNRESOLVED"
      ],
      "error_code": null,
      "manifest_fingerprint": "manifest-e5-s9-v1"
    },
    "export_contract": {
      "mapping_digest": "map-e5-s9-v1",
      "fallback_decision": "solid_patch",
      "warning_codes": [
        "WARN_COMPLEX_BG",
        "WARN_OVERFLOW_UNRESOLVED"
      ],
      "error_code": null,
      "manifest_fingerprint": "manifest-e5-s9-v1"
    }
  },
  "mismatch_case": {
    "status": "mismatch",
    "mismatch_fields": [
      "fallback_decision"
    ],
    "preview_contract": {
      "mapping_digest": "map-e5-s9-v1",
      "fallback_decision": "solid_patch",
      "warning_codes": [
        "WARN_COMPLEX_BG",
        "WARN_OVERFLOW_UNRESOLVED"
      ],
      "error_code": null,
      "manifest_fingerprint": "manifest-e5-s9-v1"
    },
    "export_contract": {
      "mapping_digest": "map-e5-s9-v1",
      "fallback_decision": "inpaint_ns",
      "warning_codes": [
        "WARN_COMPLEX_BG",
        "WARN_OVERFLOW_UNRESOLVED"
      ],
      "error_code": null,
      "manifest_fingerprint": "manifest-e5-s9-v1"
    }
  }
}
```

## Assessment

1. Warning ordering is normalized and does not trigger a semantic regression.
2. Fallback decision drift is detected and reported as a mismatch, preserving the story's semantic determinism contract.
