"""End-to-end tests: run the real pipeline on the bundled sample into a temp directory."""

import duckdb
import pytest

from clinvar_etl.config import SAMPLE_FILE, Paths
from clinvar_etl.pipeline import PipelineError, run


@pytest.fixture
def paths(tmp_path):
    return Paths(tmp_path / "data")


def query(paths, sql):
    with duckdb.connect(str(paths.warehouse_file), read_only=True) as con:
        return con.execute(sql).fetchall()


def test_sample_run_succeeds_and_reconciles(paths):
    stats = run(SAMPLE_FILE, paths, chunk_size=40)
    assert stats.rows_read == stats.rows_other_assembly + stats.rows_valid + stats.rows_rejected
    assert stats.rows_loaded == stats.rows_valid  # sample has no cross-chunk duplicates
    assert stats.rows_rejected == 5
    assert stats.checks_failed == 0
    assert paths.rejected_file.exists()


def test_rerun_is_idempotent(paths):
    run(SAMPLE_FILE, paths, chunk_size=40)
    first = query(paths, "SELECT count(*) FROM fact_variant")[0][0]
    run(SAMPLE_FILE, paths, chunk_size=40)
    second = query(paths, "SELECT count(*) FROM fact_variant")[0][0]
    assert first == second
    assert query(paths, "SELECT count(*), count(DISTINCT status) FROM pipeline_run_log") == [(2, 1)]


def test_chunk_size_does_not_change_result(paths, tmp_path):
    run(SAMPLE_FILE, paths, chunk_size=7)
    small = query(paths, "SELECT sum(variation_id), count(*) FROM fact_variant")
    other = Paths(tmp_path / "other")
    run(SAMPLE_FILE, other, chunk_size=1000)
    assert small == query(other, "SELECT sum(variation_id), count(*) FROM fact_variant")


def test_duplicates_across_chunks_are_collapsed(paths, tmp_path):
    lines = SAMPLE_FILE.read_text().splitlines()
    doubled = tmp_path / "doubled.tsv"
    doubled.write_text("\n".join(lines + lines[1:]) + "\n")  # every data row twice
    stats = run(doubled, paths, chunk_size=50)
    assert stats.rows_valid == 2 * stats.rows_loaded
    assert query(paths, "SELECT count(*) - count(DISTINCT variation_id) FROM fact_variant") == [(0,)]


def test_empty_result_fails_and_is_logged(paths, tmp_path):
    header = SAMPLE_FILE.read_text().splitlines()[0]
    empty = tmp_path / "empty.tsv"
    empty.write_text(header + "\n")
    with pytest.raises(PipelineError):
        run(empty, paths)
    assert query(paths, "SELECT status FROM pipeline_run_log") == [("failed",)]
