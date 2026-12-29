"""Transform: rename, type-cast, and standardise one raw chunk."""

from __future__ import annotations

import pandas as pd

from .config import COLUMN_MAP, REVIEW_STARS


class SchemaDriftError(RuntimeError):
    """The source file no longer has a column we depend on."""


INT_COLUMNS = ["variation_id", "allele_id", "gene_id", "start_pos", "stop_pos", "number_submitters", "rs_number"]
TEXT_COLUMNS = [
    "variant_type", "name", "gene_symbol", "hgnc_id", "clinical_significance", "phenotype_list",
    "origin", "assembly", "chromosome", "review_status",
]


def check_schema(df: pd.DataFrame) -> None:
    missing = sorted(set(COLUMN_MAP) - set(df.columns))
    if missing:
        raise SchemaDriftError(f"Source file is missing expected columns: {missing}")


def classify_significance(value: str | None) -> str | None:
    """Collapse ClinVar's many free-text classifications into a few analysis groups.

    e.g. "Pathogenic/Likely pathogenic" -> "Pathogenic",
         "Conflicting classifications of pathogenicity" -> "Conflicting".
    """
    if value is None or pd.isna(value):
        return None
    v = value.strip().lower()
    if "conflicting" in v:
        return "Conflicting"
    for prefix, group in (
        ("likely pathogenic", "Likely pathogenic"),
        ("pathogenic", "Pathogenic"),
        ("likely benign", "Likely benign"),
        ("benign", "Benign"),
        ("uncertain", "Uncertain significance"),
    ):
        if v.startswith(prefix):
            return group
    return "Other"


def clean_chunk(raw: pd.DataFrame, assembly: str) -> pd.DataFrame:
    """Turn one raw chunk into typed, standardised rows for a single assembly."""
    check_schema(raw)
    df = raw.rename(columns=COLUMN_MAP)[list(COLUMN_MAP.values())]
    df = df[df["assembly"] == assembly].copy()

    for col in TEXT_COLUMNS:
        df[col] = df[col].str.strip()

    for col in INT_COLUMNS:
        df[col] = pd.to_numeric(df[col], errors="coerce").astype("Int64")

    # ClinVar uses -1 as "no value" in these numeric ID columns.
    df.loc[df["gene_id"] == -1, "gene_id"] = pd.NA
    df.loc[df["rs_number"] == -1, "rs_number"] = pd.NA
    df["rs_id"] = ("rs" + df["rs_number"].astype("string")).where(df["rs_number"].notna())

    # Dates look like "Jun 29, 2015".
    df["last_evaluated"] = pd.to_datetime(df["last_evaluated"], format="%b %d, %Y", errors="coerce").dt.date

    df["significance_group"] = df["clinical_significance"].map(classify_significance)
    df["review_stars"] = df["review_status"].map(REVIEW_STARS).fillna(0).astype("Int64")

    return df.drop(columns=["rs_number", "assembly"]).reset_index(drop=True)
