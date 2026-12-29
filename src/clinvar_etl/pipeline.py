"""Run the full pipeline: extract -> transform -> validate -> write Parquet -> load -> check -> reconcile.

Usage:
    python -m clinvar_etl.pipeline --source sample          # bundled sample, runs in seconds
    python -m clinvar_etl.pipeline --source ncbi --limit 500000
    python -m clinvar_etl.pipeline --source ncbi            # full ClinVar file
"""

from __future__ import annotations

import argparse
import datetime as dt
import logging
import shutil
import sys
import uuid
from dataclasses import dataclass, field
from pathlib import Path

import duckdb
import pyarrow as pa
import pyarrow.parquet as pq

from .config import CLINVAR_URL, DEFAULT_PATHS, PROCESSED_SCHEMA, SAMPLE_FILE, TARGET_ASSEMBLY, Paths
from .extract import download_clinvar, iter_chunks
from .load import build_models, reconcile, run_checks, write_run_log
from .transform import clean_chunk
from .validate import validate

log = logging.getLogger("clinvar_etl")


class PipelineError(RuntimeError):
    pass


@dataclass
class RunStats:
    run_id: str = field(default_factory=lambda: uuid.uuid4().hex[:12])
    started_at: dt.datetime = field(default_factory=dt.datetime.now)
    rows_read: int = 0
    rows_other_assembly: int = 0
    rows_valid: int = 0
    rows_rejected: int = 0
    rows_loaded: int = 0
    checks_failed: int = 0


def _reset_outputs(paths: Paths) -> None:
    """Clear previous processed/rejected output so each run is a clean full refresh."""
    shutil.rmtree(paths.processed_dir, ignore_errors=True)
    paths.rejected_file.unlink(missing_ok=True)
    paths.ensure()


def process_file(source: Path, paths: Paths, stats: RunStats, chunk_size: int, limit: int | None) -> None:
    """Stream the source through transform + validate, writing one Parquet part per chunk."""
    for i, raw in enumerate(iter_chunks(source, chunk_size, limit)):
        stats.rows_read += len(raw)
        clean = clean_chunk(raw, TARGET_ASSEMBLY)
        stats.rows_other_assembly += len(raw) - len(clean)

        valid, rejected = validate(clean)
        stats.rows_valid += len(valid)
        stats.rows_rejected += len(rejected)

        if len(valid):
            table = pa.Table.from_pandas(valid, schema=PROCESSED_SCHEMA, preserve_index=False)
            pq.write_table(table, paths.processed_dir / f"part-{i:05d}.parquet")
        if len(rejected):
            rejected.to_csv(paths.rejected_file, mode="a", index=False, header=not paths.rejected_file.exists())

        log.info("Chunk %d: read=%d valid=%d rejected=%d", i, len(raw), len(valid), len(rejected))

    # Reconciliation #1: nothing lost between reading and validating.
    if stats.rows_read != stats.rows_other_assembly + stats.rows_valid + stats.rows_rejected:
        raise PipelineError(f"Row counts do not add up: {stats}")
    if stats.rows_valid == 0:
        raise PipelineError("No valid rows produced; refusing to load an empty warehouse")


def run(source: Path, paths: Paths = DEFAULT_PATHS, chunk_size: int = 200_000, limit: int | None = None) -> RunStats:
    paths.ensure()
    stats = RunStats()
    status, error = "failed", None
    log.info("Run %s starting, source=%s", stats.run_id, source)

    with duckdb.connect(str(paths.warehouse_file)) as con:
        try:
            _reset_outputs(paths)
            process_file(source, paths, stats, chunk_size, limit)

            build_models(con, paths.processed_dir)
            checks = run_checks(con)
            stats.checks_failed = sum(not c.passed for c in checks)

            # Reconciliation #2: every distinct valid variant landed in the fact table.
            expected, stats.rows_loaded = reconcile(con, paths.processed_dir)
            if expected != stats.rows_loaded:
                raise PipelineError(
                    f"Reconciliation failed: {expected} distinct variants processed, {stats.rows_loaded} loaded"
                )
            if stats.checks_failed:
                raise PipelineError(f"{stats.checks_failed} data-quality check(s) failed")

            status = "success"
            return stats
        except Exception as exc:
            error = f"{type(exc).__name__}: {exc}"
            raise
        finally:
            write_run_log(
                con,
                {
                    "run_id": stats.run_id,
                    "started_at": stats.started_at,
                    "finished_at": dt.datetime.now(),
                    "source": str(source),
                    "status": status,
                    "rows_read": stats.rows_read,
                    "rows_other_assembly": stats.rows_other_assembly,
                    "rows_valid": stats.rows_valid,
                    "rows_rejected": stats.rows_rejected,
                    "rows_loaded": stats.rows_loaded,
                    "checks_failed": stats.checks_failed,
                    "error_message": error,
                },
            )
            log.info(
                "Run %s %s: read=%d other_assembly=%d valid=%d rejected=%d loaded=%d",
                stats.run_id, status.upper(), stats.rows_read, stats.rows_other_assembly,
                stats.rows_valid, stats.rows_rejected, stats.rows_loaded,
            )


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="ClinVar ETL pipeline")
    parser.add_argument("--source", choices=["sample", "ncbi", "file"], default="sample")
    parser.add_argument("--file", type=Path, help="Path to a local variant_summary file (with --source file)")
    parser.add_argument("--limit", type=int, help="Only read the first N rows (useful for quick runs)")
    parser.add_argument("--chunk-size", type=int, default=200_000)
    parser.add_argument("--force-download", action="store_true")
    args = parser.parse_args(argv)

    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)-7s %(name)s: %(message)s")

    if args.source == "sample":
        source = SAMPLE_FILE
    elif args.source == "ncbi":
        source = download_clinvar(CLINVAR_URL, DEFAULT_PATHS.raw_dir, force=args.force_download)
    else:
        if not args.file:
            parser.error("--source file needs --file PATH")
        source = args.file

    try:
        run(source, DEFAULT_PATHS, chunk_size=args.chunk_size, limit=args.limit)
    except Exception:
        log.exception("Pipeline failed")
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
