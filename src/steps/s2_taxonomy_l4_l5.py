# src/steps/s2_taxonomy_l4_l5.py
from __future__ import annotations

import json
from pathlib import Path
from typing import Any
import duckdb
import pandas as pd

from steps.ess11_pipeline import (
    NON_RESPONSE_CODES,
    ROUTE66_CODES,
    X_COMP_CORE,
    X_TRIV_CORE,
)

ABLATION_COLUMNS_EN = [
    "Exp_ID",
    "Hypothesis_Role",
    "Imputation_train_idx",
    "Feature_Matrix",
    "Balancing_Geometry_train_idx",
    "Estimator_Tuning",
    "Validation_Contrast_Metrics",
    "Results",
    "Interpretation",
]


def load_l5_contract(contract_path: Path) -> dict[str, Any]:
    if not contract_path.exists():
        raise FileNotFoundError(f"Missing L5 contract file: {contract_path}")
    return json.loads(contract_path.read_text(encoding="utf-8"))


def fetch_l5_locked_dataset(db_path: Path) -> pd.DataFrame:
    con = duckdb.connect(str(db_path), read_only=True)
    try:
        return con.execute("SELECT * FROM l5_ess11_locked").df()
    finally:
        con.close()


def get_l5_core_sets() -> dict[str, Any]:
    return {
        "comp_core": list(X_COMP_CORE),
        "triv_core": list(X_TRIV_CORE),
        "non_response_codes": sorted(NON_RESPONSE_CODES),
        "route66_codes": sorted(ROUTE66_CODES),
    }