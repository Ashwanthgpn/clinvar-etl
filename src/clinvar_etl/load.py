"""Load: build the DuckDB star schema from processed Parquet, then run quality checks."""

from __future__ import annotations

import logging
from dataclasses import dataclass
from pathlib import Path

import duckdb

from .config import SQL_DIR

log = logging.getLogger(__name__)

RUN_LOG_DDL = """
CREATE TABLE IF NOT EXISTS pipeline_run_log (
    run_id              VARCHAR PRIMARY KEY,
    started_at          TIMESTAMP,
    finished_at         TIMESTAMP,
    source              VARCHAR,
    status              VARCHAR,
    rows_read           BIGINT,
    rows_other_assembly BIGINT,
    rows_valid          BIGINT,
    rows_rejected       BIGINT,
    rows_loaded         BIGINT,
    checks_failed       INTEGER,
    error_message       VARCHAR
);
"""


@dataclass
class CheckResult:
    name: str
    failing_rows: int

    @property
    def passed(self) -> bool:
        return self.failing_rows == 0


def _sql_files(folder: str) -> list[Path]:
    return sorted((SQL_DIR / folder).glob("*.sql"))


def build_models(con: duckdb.DuckDBPyConnection, processed_dir: Path) -> None:
    """Run every model in sql/models in filename order. Each one is CREATE OR REPLACE,
    so re-running is a clean full refresh (idempotent)."""
    glob = (processed_dir / "*.parquet").as_posix().replace("'", "''")
    for path in _sql_files("models"):
        sql = path.read_text().replace("{{ processed_glob }}", glob)
        log.info("Building model %s", path.stem)
        con.execute(sql)


def run_checks(con: duckdb.DuckDBPyConnection) -> list[CheckResult]:
    """Each check query returns the rows that break a rule. Zero rows = pass."""
    results = []
    for path in _sql_files("checks"):
        failing = con.execute(f"SELECT count(*) FROM ({path.read_text().rstrip().rstrip(';')})").fetchone()[0]
        result = CheckResult(path.stem, failing)
        if result.passed:
            log.info("Check %-32s PASS", path.stem)
        else:
            log.error("Check %-32s FAIL (%d rows)", path.stem, failing)
        results.append(result)
    return results


def reconcile(con: duckdb.DuckDBPyConnection, processed_dir: Path) -> tuple[int, int]:
    """Compare distinct variants in the processed files with rows in the fact table."""
    glob = (processed_dir / "*.parquet").as_posix().replace("'", "''")
    expected = con.execute(f"SELECT count(DISTINCT variation_id) FROM read_parquet('{glob}')").fetchone()[0]
    loaded = con.execute("SELECT count(*) FROM fact_variant").fetchone()[0]
    return expected, loaded


def write_run_log(con: duckdb.DuckDBPyConnection, record: dict) -> None:
    con.execute(RUN_LOG_DDL)
    cols = ", ".join(record)
    params = ", ".join("?" for _ in record)
    con.execute(f"INSERT INTO pipeline_run_log ({cols}) VALUES ({params})", list(record.values()))
