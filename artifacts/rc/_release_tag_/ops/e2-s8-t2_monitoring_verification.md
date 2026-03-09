# E2-S8-T2 Index Monitoring Verification Log

- issue_id: `TextBridge-urf.3.8.2`
- story_ref: `E2-S8`
- release_tag: `_release_tag_`
- environment: `local-docs-validation`
- timestamp: `2026-03-09T10:48:39.9063906+07:00`
- operator: `Codex`

## Artifact Paths

- query_pack: `artifacts/rc/_release_tag_/ops/e2-s8-t2_index_monitoring_queries.sql`
- alert_config: `artifacts/rc/_release_tag_/ops/e2-s8-t2_alert_config.json`
- validator: `scripts/index_monitoring_invariants.py`
- tests: `tests/test_index_monitoring_invariants.py`

## Verification Targets

1. Confirm the RC monitoring pack covers the critical indexes declared in the physical schema.
2. Confirm warning and critical alert thresholds exist for RC load monitoring.
3. Confirm alert labels stay within the low-cardinality policy and do not use document, snapshot, block, or job identifiers.

## Deterministic Validation Runs

| command | result | notes |
| :-- | :--: | :-- |
| `python scripts/index_monitoring_invariants.py` | PASS | Validator confirmed 4 query IDs, schema-aligned critical indexes, 300s cadence, and low-cardinality alert policy. |
| `python tests/test_index_monitoring_invariants.py` | PASS | `4` tests passed. Covers repo-pack validation, query-id coverage, forbidden-label rejection, and schema alignment. |

## RC Threshold Summary

- `rc_critical_index_validity`: warning on missing or rebuilding indexes; critical on invalid indexes.
- `rc_critical_table_dead_tuple_pressure`: warning at `dead_tuple_ratio >= 0.10`; critical at `>= 0.20`.
- `rc_low_scan_write_pressure`: warning when zero-scan critical indexes sit on `>= 2500` writes; critical at `>= 5000` writes.
- `rc_cache_index_cardinality_pressure`: warning at `120000` rows per workspace, `40000` snapshots, or `2.5 GiB`; critical at `200000` rows, `70000` snapshots, or `4.0 GiB`.

## Outcome

- verification_status: `PASS`
- done_evidence: `RC monitoring queries and alert thresholds exist for index health and cache cardinality pressure, and the pack validates against the current physical schema.`
- unblock_statement: `E2-S8 implementation and verification artifacts are ready for story closure review.`
