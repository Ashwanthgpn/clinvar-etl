import datetime as dt

import pandas as pd
import pytest

from clinvar_etl.config import COLUMN_MAP
from clinvar_etl.transform import SchemaDriftError, classify_significance, clean_chunk


def raw_row(**overrides):
    row = {
        "#AlleleID": "1", "VariationID": "100", "Type": "single nucleotide variant", "Name": "x",
        "GeneID": "672", "GeneSymbol": " BRCA1 ", "HGNC_ID": "HGNC:1100",
        "ClinicalSignificance": "Pathogenic", "LastEvaluated": "Jun 29, 2015", "RS# (dbSNP)": "80357906",
        "PhenotypeList": "Breast cancer", "Origin": "germline", "Assembly": "GRCh38", "Chromosome": "17",
        "Start": "43044295", "Stop": "43044295", "ReviewStatus": "reviewed by expert panel", "NumberSubmitters": "3",
    }
    row.update(overrides)
    return row


def test_types_and_standardisation():
    out = clean_chunk(pd.DataFrame([raw_row()], dtype="string"), "GRCh38")
    r = out.iloc[0]
    assert r["gene_symbol"] == "BRCA1"                 # whitespace stripped
    assert r["variation_id"] == 100                    # cast to int
    assert r["last_evaluated"] == dt.date(2015, 6, 29) # parsed date
    assert r["rs_id"] == "rs80357906"
    assert r["review_stars"] == 3
    assert r["significance_group"] == "Pathogenic"


def test_filters_to_target_assembly():
    df = pd.DataFrame([raw_row(), raw_row(Assembly="GRCh37")], dtype="string")
    assert len(clean_chunk(df, "GRCh38")) == 1


def test_minus_one_ids_become_null():
    out = clean_chunk(pd.DataFrame([raw_row(**{"GeneID": "-1", "RS# (dbSNP)": "-1"})], dtype="string"), "GRCh38")
    assert pd.isna(out.loc[0, "gene_id"])
    assert pd.isna(out.loc[0, "rs_id"])


def test_bad_date_becomes_null_not_crash():
    out = clean_chunk(pd.DataFrame([raw_row(LastEvaluated="sometime")], dtype="string"), "GRCh38")
    assert pd.isna(out.loc[0, "last_evaluated"])


def test_schema_drift_is_detected():
    df = pd.DataFrame([raw_row()], dtype="string").drop(columns=["ClinicalSignificance"])
    with pytest.raises(SchemaDriftError, match="ClinicalSignificance"):
        clean_chunk(df, "GRCh38")


@pytest.mark.parametrize(
    "raw, expected",
    [
        ("Pathogenic", "Pathogenic"),
        ("Pathogenic/Likely pathogenic", "Pathogenic"),
        ("Likely pathogenic", "Likely pathogenic"),
        ("Benign/Likely benign", "Benign"),
        ("Likely benign", "Likely benign"),
        ("Uncertain significance", "Uncertain significance"),
        ("Conflicting classifications of pathogenicity", "Conflicting"),
        ("drug response", "Other"),
        (None, None),
    ],
)
def test_classify_significance(raw, expected):
    assert classify_significance(raw) == expected


def test_column_map_has_no_duplicate_targets():
    assert len(set(COLUMN_MAP.values())) == len(COLUMN_MAP)
