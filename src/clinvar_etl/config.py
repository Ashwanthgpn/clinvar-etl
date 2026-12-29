"""Central configuration: paths, source URL, and the column contract with ClinVar."""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path

import pyarrow as pa

PROJECT_ROOT = Path(__file__).resolve().parents[2]
SQL_DIR = PROJECT_ROOT / "sql"
SAMPLE_FILE = PROJECT_ROOT / "data" / "sample" / "variant_summary_sample.tsv"

CLINVAR_URL = "https://ftp.ncbi.nlm.nih.gov/pub/clinvar/tab_delimited/variant_summary.txt.gz"

# ClinVar lists every variant once per genome assembly. We keep one assembly
# so each variant appears exactly once.
TARGET_ASSEMBLY = "GRCh38"

# Source column name -> our snake_case name. This is the contract with the
# upstream file: if any of these disappear, the pipeline stops (schema drift).
COLUMN_MAP: dict[str, str] = {
    "#AlleleID": "allele_id",
    "VariationID": "variation_id",
    "Type": "variant_type",
    "Name": "name",
    "GeneID": "gene_id",
    "GeneSymbol": "gene_symbol",
    "HGNC_ID": "hgnc_id",
    "ClinicalSignificance": "clinical_significance",
    "LastEvaluated": "last_evaluated",
    "RS# (dbSNP)": "rs_number",
    "PhenotypeList": "phenotype_list",
    "Origin": "origin",
    "Assembly": "assembly",
    "Chromosome": "chromosome",
    "Start": "start_pos",
    "Stop": "stop_pos",
    "ReviewStatus": "review_status",
    "NumberSubmitters": "number_submitters",
}

# Values ClinVar uses to mean "missing".
NA_VALUES = ["-", "na", ""]

VALID_CHROMOSOMES = {str(i) for i in range(1, 23)} | {"X", "Y", "MT", "Un"}

# ClinVar's "gold star" review levels.
REVIEW_STARS: dict[str, int] = {
    "practice guideline": 4,
    "reviewed by expert panel": 3,
    "criteria provided, multiple submitters, no conflicts": 2,
    "criteria provided, conflicting classifications": 1,
    "criteria provided, conflicting interpretations": 1,
    "criteria provided, single submitter": 1,
}

# Fixed output schema for the processed Parquet files. Enforcing it means every
# chunk has identical column types, even when a chunk has an all-empty column.
PROCESSED_SCHEMA = pa.schema(
    [
        ("variation_id", pa.int64()),
        ("allele_id", pa.int64()),
        ("variant_type", pa.string()),
        ("name", pa.string()),
        ("gene_id", pa.int64()),
        ("gene_symbol", pa.string()),
        ("hgnc_id", pa.string()),
        ("clinical_significance", pa.string()),
        ("significance_group", pa.string()),
        ("last_evaluated", pa.date32()),
        ("rs_id", pa.string()),
        ("phenotype_list", pa.string()),
        ("origin", pa.string()),
        ("chromosome", pa.string()),
        ("start_pos", pa.int64()),
        ("stop_pos", pa.int64()),
        ("review_status", pa.string()),
        ("review_stars", pa.int64()),
        ("number_submitters", pa.int64()),
    ]
)


@dataclass(frozen=True)
class Paths:
    """All filesystem locations for one pipeline run. Tests point this at a temp dir."""

    data_dir: Path

    @property
    def raw_dir(self) -> Path:
        return self.data_dir / "raw"

    @property
    def processed_dir(self) -> Path:
        return self.data_dir / "processed" / "variants"

    @property
    def rejected_file(self) -> Path:
        return self.data_dir / "rejected" / "rejected_variants.csv"

    @property
    def warehouse_file(self) -> Path:
        return self.data_dir / "warehouse" / "clinvar.duckdb"

    def ensure(self) -> None:
        for d in (self.raw_dir, self.processed_dir, self.rejected_file.parent, self.warehouse_file.parent):
            d.mkdir(parents=True, exist_ok=True)


DEFAULT_PATHS = Paths(PROJECT_ROOT / "data")
