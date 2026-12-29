import datetime as dt

import pandas as pd

from clinvar_etl.validate import validate


def good(**overrides):
    row = {
        "variation_id": 1, "clinical_significance": "Benign", "chromosome": "1",
        "start_pos": 10, "stop_pos": 20, "number_submitters": 1, "last_evaluated": dt.date(2020, 1, 1),
    }
    row.update(overrides)
    return row


def frame(rows):
    df = pd.DataFrame(rows)
    for col in ("variation_id", "start_pos", "stop_pos", "number_submitters"):
        df[col] = df[col].astype("Int64")
    return df


def test_clean_rows_pass():
    valid, rejected = validate(frame([good(), good(variation_id=2)]))
    assert len(valid) == 2 and len(rejected) == 0


def test_each_rule_catches_its_case():
    rows = [
        good(variation_id=None),
        good(clinical_significance=None),
        good(chromosome="chr7"),
        good(start_pos=50, stop_pos=10),
        good(number_submitters=-1),
        good(last_evaluated=dt.date(2999, 1, 1)),
    ]
    valid, rejected = validate(frame(rows))
    assert len(valid) == 0
    assert list(rejected["rejection_reason"]) == [
        "missing_variation_id",
        "missing_clinical_significance",
        "invalid_chromosome",
        "start_after_stop",
        "negative_submitters",
        "last_evaluated_in_future",
    ]


def test_row_breaking_several_rules_lists_all_reasons():
    _, rejected = validate(frame([good(clinical_significance=None, chromosome="99")]))
    assert rejected.loc[0, "rejection_reason"] == "missing_clinical_significance;invalid_chromosome"


def test_null_positions_are_allowed():
    valid, _ = validate(frame([good(start_pos=None, stop_pos=None)]))
    assert len(valid) == 1


def test_counts_always_add_up():
    rows = [good(), good(chromosome="bad"), good(variation_id=3)]
    valid, rejected = validate(frame(rows))
    assert len(valid) + len(rejected) == len(rows)
