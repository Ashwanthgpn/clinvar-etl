"""Validate: split rows into valid and rejected, recording every rule a row broke.

Rejected rows are kept (not silently dropped) so they can be inspected and
the row counts can be reconciled: rows_in == rows_valid + rows_rejected.
"""

from __future__ import annotations

import datetime as dt
from collections.abc import Callable
from dataclasses import dataclass

import pandas as pd

from .config import VALID_CHROMOSOMES


@dataclass(frozen=True)
class Rule:
    name: str
    violated: Callable[[pd.DataFrame], pd.Series]  # True where the row breaks the rule


RULES: list[Rule] = [
    Rule("missing_variation_id", lambda df: df["variation_id"].isna()),
    Rule("missing_clinical_significance", lambda df: df["clinical_significance"].isna()),
    Rule("invalid_chromosome", lambda df: ~df["chromosome"].isin(VALID_CHROMOSOMES)),
    Rule("start_after_stop", lambda df: (df["start_pos"] > df["stop_pos"]).fillna(False)),
    Rule("negative_submitters", lambda df: (df["number_submitters"] < 0).fillna(False)),
    Rule(
        "last_evaluated_in_future",
        lambda df: df["last_evaluated"].map(lambda d: pd.notna(d) and d > dt.date.today()).astype(bool),
    ),
]


def validate(df: pd.DataFrame) -> tuple[pd.DataFrame, pd.DataFrame]:
    """Return (valid_rows, rejected_rows). Rejected rows get a `rejection_reason` column."""
    reasons = pd.Series("", index=df.index, dtype="string")
    for rule in RULES:
        mask = rule.violated(df).astype(bool)
        reasons = reasons.mask(mask, reasons + rule.name + ";")

    bad = reasons != ""
    valid = df[~bad].reset_index(drop=True)
    rejected = df[bad].assign(rejection_reason=reasons[bad].str.rstrip(";")).reset_index(drop=True)
    return valid, rejected
