-- One logical table over every Parquet file. Nothing is copied into the database:
-- DuckDB reads the compressed files on disk only when a query needs them.
CREATE OR REPLACE VIEW flows_raw AS
SELECT * FROM read_parquet('{processed_dir}/*.parquet', union_by_name = true);

-- Clean labels: binary target + attack family.
-- DuckDB's normalize_names turns ' Label' into '_label' (label is a reserved word).
CREATE OR REPLACE VIEW flows AS
SELECT
    * EXCLUDE (_label),
    replace(trim(_label), chr(65533), '-')        AS attack_type,  -- CSV stores U+FFFD in 'Web Attack - XSS' etc.
    CASE WHEN trim(_label) = 'BENIGN' THEN 0 ELSE 1 END AS is_attack
FROM flows_raw;
