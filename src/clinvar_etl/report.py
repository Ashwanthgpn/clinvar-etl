"""Run every analysis query in sql/analysis against the warehouse and print the results.

Usage: python -m clinvar_etl.report
"""

from __future__ import annotations

import sys

import duckdb

from .config import DEFAULT_PATHS, SQL_DIR


def main() -> int:
    if not DEFAULT_PATHS.warehouse_file.exists():
        print("Warehouse not found. Run the pipeline first: make run-sample", file=sys.stderr)
        return 1

    with duckdb.connect(str(DEFAULT_PATHS.warehouse_file), read_only=True) as con:
        for path in sorted((SQL_DIR / "analysis").glob("*.sql")):
            question = path.read_text().splitlines()[0].lstrip("- ").strip()
            print(f"\n=== {path.stem}: {question}")
            print(con.sql(path.read_text()))

        print("\n=== Last 5 pipeline runs")
        print(con.sql(
            "SELECT run_id, started_at, status, rows_read, rows_valid, rows_rejected, rows_loaded, checks_failed "
            "FROM pipeline_run_log ORDER BY started_at DESC LIMIT 5"
        ))
    return 0


if __name__ == "__main__":
    sys.exit(main())
