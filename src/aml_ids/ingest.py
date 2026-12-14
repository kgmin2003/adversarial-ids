"""Convert raw CSV files to compressed Parquet, one file at a time.

Low-disk mode (--delete-csv) removes each CSV once its Parquet copy has been
verified to contain the same number of rows, so you never need space for the
whole raw dataset plus its copy at the same time.

Usage:
    python -m aml_ids.ingest [--raw-dir DIR] [--out-dir DIR] [--delete-csv]
"""
from __future__ import annotations

import argparse
from pathlib import Path

import duckdb

from aml_ids.config import PROCESSED_DIR, RAW_DIR


def csv_to_parquet(csv_path: Path, out_dir: Path, con: duckdb.DuckDBPyConnection) -> Path:
    """Convert one CSV to zstd-compressed Parquet with normalized column names."""
    out_path = out_dir / (csv_path.stem.replace(" ", "_") + ".parquet")
    src = str(csv_path).replace("'", "''")
    dst = str(out_path).replace("'", "''")
    # normalize_names: ' Flow Bytes/s' -> 'flow_bytess', ' Label' -> '_label'
    con.execute(
        f"""
        COPY (
            SELECT * FROM read_csv('{src}', normalize_names = true, sample_size = -1)
        ) TO '{dst}' (FORMAT parquet, COMPRESSION zstd)
        """
    )
    return out_path


def row_count(con: duckdb.DuckDBPyConnection, path: Path, kind: str) -> int:
    p = str(path).replace("'", "''")
    if kind == "csv":
        q = f"SELECT count(*) FROM read_csv('{p}', normalize_names = true, sample_size = -1)"
    else:
        q = f"SELECT count(*) FROM read_parquet('{p}')"
    return con.execute(q).fetchone()[0]


def ingest(raw_dir: Path = RAW_DIR, out_dir: Path = PROCESSED_DIR, delete_csv: bool = False) -> list[Path]:
    out_dir.mkdir(parents=True, exist_ok=True)
    csvs = sorted(raw_dir.glob("*.csv"))
    if not csvs:
        print(f"No CSV files found in {raw_dir}")
        return []

    con = duckdb.connect()
    written = []
    for csv_path in csvs:
        before = csv_path.stat().st_size
        out_path = csv_to_parquet(csv_path, out_dir, con)
        after = out_path.stat().st_size
        print(f"{csv_path.name}: {before/1e6:.1f} MB -> {after/1e6:.1f} MB ({before/max(after,1):.1f}x smaller)")

        if delete_csv:
            n_csv, n_pq = row_count(con, csv_path, "csv"), row_count(con, out_path, "parquet")
            if n_csv == n_pq:
                csv_path.unlink()
                print(f"  verified {n_pq:,} rows, deleted CSV")
            else:
                print(f"  row mismatch ({n_csv} vs {n_pq}); CSV kept")
        written.append(out_path)
    return written


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--raw-dir", type=Path, default=RAW_DIR)
    ap.add_argument("--out-dir", type=Path, default=PROCESSED_DIR)
    ap.add_argument("--delete-csv", action="store_true", help="delete each CSV after verified conversion")
    args = ap.parse_args()
    ingest(args.raw_dir, args.out_dir, args.delete_csv)


if __name__ == "__main__":
    main()
