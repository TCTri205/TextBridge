-- E2-S8-T2 index health and cardinality monitoring query pack
-- Scope: release-candidate monitoring for critical E2 database indexes and tables

-- query_id: rc_critical_index_validity
-- sampling_cadence: 300s
-- purpose: Detect missing, invalid, or rebuilding indexes before RC load.
WITH critical_indexes(table_name, index_name) AS (
  VALUES
    ('documents', 'idx_documents_workspace_status'),
    ('document_blocks', 'idx_document_blocks_document_page'),
    ('document_layout_snapshots', 'idx_snapshots_document_status'),
    ('render_jobs', 'uq_render_jobs_active_per_document'),
    ('render_jobs', 'idx_render_jobs_status_lease'),
    ('processing_cache_index', 'idx_cache_lookup'),
    ('processing_cache_index', 'idx_cache_workspace_eviction')
),
index_state AS (
  SELECT
    ci.table_name,
    ci.index_name,
    CASE WHEN idx.oid IS NULL THEN 1 ELSE 0 END AS missing_index,
    CASE WHEN idx.oid IS NOT NULL AND NOT i.indisvalid THEN 1 ELSE 0 END AS invalid_index,
    CASE WHEN idx.oid IS NOT NULL AND NOT i.indisready THEN 1 ELSE 0 END AS rebuilding_index,
    COALESCE(pg_relation_size(idx.oid), 0) AS index_bytes
  FROM critical_indexes AS ci
  LEFT JOIN pg_class AS tbl
    ON tbl.relname = ci.table_name
  LEFT JOIN pg_namespace AS ns
    ON ns.oid = tbl.relnamespace
   AND ns.nspname = 'public'
  LEFT JOIN pg_class AS idx
    ON idx.relname = ci.index_name
  LEFT JOIN pg_index AS i
    ON i.indexrelid = idx.oid
   AND i.indrelid = tbl.oid
)
SELECT
  COUNT(*) AS monitored_index_count,
  SUM(missing_index) AS missing_index_count,
  SUM(invalid_index) AS invalid_index_count,
  SUM(rebuilding_index) AS rebuilding_index_count,
  MAX(index_bytes) AS max_index_bytes
FROM index_state;

-- query_id: rc_critical_table_dead_tuple_pressure
-- sampling_cadence: 300s
-- purpose: Detect dead tuple pressure that erodes index selectivity and vacuum headroom.
WITH critical_tables(table_name) AS (
  VALUES
    ('documents'),
    ('document_blocks'),
    ('document_layout_snapshots'),
    ('render_jobs'),
    ('processing_cache_index')
),
table_state AS (
  SELECT
    ct.table_name,
    COALESCE(st.n_live_tup, 0) AS live_tuples,
    COALESCE(st.n_dead_tup, 0) AS dead_tuples,
    CASE
      WHEN COALESCE(st.n_live_tup, 0) = 0 THEN 0::numeric
      ELSE ROUND(st.n_dead_tup::numeric / NULLIF(st.n_live_tup, 0), 4)
    END AS dead_tuple_ratio
  FROM critical_tables AS ct
  LEFT JOIN pg_stat_user_tables AS st
    ON st.relname = ct.table_name
)
SELECT
  COUNT(*) AS monitored_table_count,
  MAX(dead_tuple_ratio) AS max_dead_tuple_ratio,
  SUM(CASE WHEN dead_tuple_ratio >= 0.10 THEN 1 ELSE 0 END) AS warning_table_count,
  SUM(CASE WHEN dead_tuple_ratio >= 0.20 THEN 1 ELSE 0 END) AS critical_table_count
FROM table_state;

-- query_id: rc_low_scan_write_pressure
-- sampling_cadence: 300s
-- purpose: Detect critical indexes that absorb writes without corresponding scan benefit.
WITH critical_indexes(table_name, index_name) AS (
  VALUES
    ('documents', 'idx_documents_workspace_status'),
    ('document_layout_snapshots', 'idx_snapshots_document_status'),
    ('render_jobs', 'idx_render_jobs_status_lease'),
    ('processing_cache_index', 'idx_cache_lookup'),
    ('processing_cache_index', 'idx_cache_workspace_eviction')
),
index_state AS (
  SELECT
    ci.table_name,
    ci.index_name,
    COALESCE(sui.idx_scan, 0) AS idx_scan,
    COALESCE(sut.n_tup_ins, 0) + COALESCE(sut.n_tup_upd, 0) + COALESCE(sut.n_tup_del, 0) AS table_write_count
  FROM critical_indexes AS ci
  LEFT JOIN pg_class AS idx
    ON idx.relname = ci.index_name
  LEFT JOIN pg_class AS tbl
    ON tbl.relname = ci.table_name
  LEFT JOIN pg_stat_user_indexes AS sui
    ON sui.indexrelid = idx.oid
   AND sui.relid = tbl.oid
  LEFT JOIN pg_stat_user_tables AS sut
    ON sut.relid = tbl.oid
)
SELECT
  COUNT(*) AS monitored_index_count,
  SUM(CASE WHEN idx_scan = 0 AND table_write_count >= 2500 THEN 1 ELSE 0 END) AS warning_index_count,
  SUM(CASE WHEN idx_scan = 0 AND table_write_count >= 5000 THEN 1 ELSE 0 END) AS critical_index_count,
  MAX(table_write_count) AS max_table_write_count
FROM index_state;

-- query_id: rc_cache_index_cardinality_pressure
-- sampling_cadence: 300s
-- purpose: Detect cache-cardinality growth that can stress lookup and eviction indexes under RC load.
WITH workspace_cache AS (
  SELECT
    workspace_id,
    COUNT(*) AS cache_rows,
    COUNT(DISTINCT snapshot_id) AS snapshot_cardinality,
    COUNT(DISTINCT block_id) FILTER (WHERE block_id IS NOT NULL) AS block_cardinality,
    ROUND(SUM(artifact_size_bytes)::numeric / 1073741824, 3) AS artifact_gib
  FROM processing_cache_index
  GROUP BY workspace_id
)
SELECT
  COUNT(*) AS workspace_count,
  COALESCE(MAX(cache_rows), 0) AS max_rows_per_workspace,
  COALESCE(MAX(snapshot_cardinality), 0) AS max_snapshot_cardinality,
  COALESCE(MAX(block_cardinality), 0) AS max_block_cardinality,
  COALESCE(MAX(artifact_gib), 0) AS max_artifact_gib_per_workspace
FROM workspace_cache;
