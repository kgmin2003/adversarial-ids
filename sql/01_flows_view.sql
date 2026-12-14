-- One logical table over every Parquet file. Nothing is copied into the database:
-- DuckDB reads the compressed files on disk only when a query needs them.
CREATE OR REPLACE VIEW flows_raw AS
SELECT * FROM read_parquet('{processed_dir}/*.parquet', union_by_name = true);

-- Clean labels: binary target + attack family.
CREATE OR REPLACE VIEW flows AS
SELECT
    * EXCLUDE (label),
    trim(label)                                   AS attack_type,
    CASE WHEN trim(label) = 'BENIGN' THEN 0 ELSE 1 END AS is_attack
FROM flows_raw;
