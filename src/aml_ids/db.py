"""DuckDB access layer: creates SQL views over the Parquet files and runs SQL scripts.

Usage:
    python -m aml_ids.db --profile     # writes reports/profile.md
"""
from __future__ import annotations

import argparse
import re

import duckdb
import pandas as pd

from aml_ids.config import DB_PATH, PROCESSED_DIR, REPORTS_DIR, SQL_DIR


def connect(read_only: bool = False) -> duckdb.DuckDBPyConnection:
    con = duckdb.connect(str(DB_PATH), read_only=read_only)
    if not read_only:
        view_sql = (SQL_DIR / "01_flows_view.sql").read_text()
        con.execute(view_sql.format(processed_dir=PROCESSED_DIR.as_posix()))
    return con


def named_queries(sql_text: str) -> dict[str, str]:
    """Split a .sql file on '-- name: <query_name>' markers."""
    parts = re.split(r"^--\s*name:\s*(\w+)\s*$", sql_text, flags=re.MULTILINE)
    # parts = [preamble, name1, body1, name2, body2, ...]
    return {parts[i]: parts[i + 1].strip() for i in range(1, len(parts), 2)}


def to_table(df: pd.DataFrame) -> str:
    """Markdown table if `tabulate` is installed, otherwise a plain-text block."""
    try:
        return df.to_markdown(index=False)
    except ImportError:
        return "```\n" + df.to_string(index=False) + "\n```"


def run_profile() -> str:
    con = connect()
    queries = named_queries((SQL_DIR / "02_profile.sql").read_text())
    sections = ["# Data profile\n"]
    for name, q in queries.items():
        df: pd.DataFrame = con.execute(q).df()
        print(f"\n== {name} ==\n{df.to_string(index=False)}")
        sections.append(f"## {name}\n\n{to_table(df)}\n")
    report = "\n".join(sections)
    (REPORTS_DIR / "profile.md").write_text(report)
    return report


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--profile", action="store_true")
    args = ap.parse_args()
    if args.profile:
        run_profile()


if __name__ == "__main__":
    main()
