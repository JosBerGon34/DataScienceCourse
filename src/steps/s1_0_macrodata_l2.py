# src/steps/s1_0_macrodata_l2.py
from __future__ import annotations

import json
from pathlib import Path
from typing import Any
import duckdb
import pandas as pd

EU27_GDP_PPP_USD_REF = 59500.0

MANUAL_MACRO_PATCH: dict[str, dict[str, float]] = {
    "GB": {"ginicoef": 32.6},
    "IL": {"govdebt_annual": 62.1, "ginicoef": 37.9},
    "IS": {"ginicoef": 26.1},
    "ME": {"govdebt_annual": 60.5},
    "RS": {"govdebt_annual": 48.2},
    "UA": {"govdebt_annual": 84.4, "unemploy_annual": 18.2, "ginicoef": 25.6},
}

MACRO_REGION_MAP: dict[str, tuple[str, str, int]] = {
    "BG": ("Bulgaria", "eastern", 0),
    "CZ": ("Czechia", "eastern", 0),
    "HU": ("Hungary", "eastern", 0),
    "PL": ("Poland", "eastern", 0),
    "RO": ("Romania", "eastern", 0),
    "RU": ("Russian Federation", "eastern", 0),
    "SK": ("Slovakia", "eastern", 0),
    "UA": ("Ukraine", "eastern", 0),
    "AT": ("Austria", "western", 1),
    "BE": ("Belgium", "western", 1),
    "CH": ("Switzerland", "western", 1),
    "DE": ("Germany", "western", 1),
    "FR": ("France", "western", 1),
    "GB": ("United Kingdom", "western", 1),
    "IE": ("Ireland", "western", 1),
    "LU": ("Luxembourg", "western", 1),
    "NL": ("Netherlands", "western", 1),
    "DK": ("Denmark", "northern", 2),
    "EE": ("Estonia", "northern", 2),
    "FI": ("Finland", "northern", 2),
    "IS": ("Iceland", "northern", 2),
    "LT": ("Lithuania", "northern", 2),
    "LV": ("Latvia", "northern", 2),
    "NO": ("Norway", "northern", 2),
    "SE": ("Sweden", "northern", 2),
    "AL": ("Albania", "southern", 3),
    "CY": ("Cyprus", "southern", 3),
    "ES": ("Spain", "southern", 3),
    "GR": ("Greece", "southern", 3),
    "HR": ("Croatia", "southern", 3),
    "IL": ("Israel", "southern", 3),
    "IT": ("Italy", "southern", 3),
    "ME": ("Montenegro", "southern", 3),
    "MK": ("North Macedonia", "southern", 3),
    "PT": ("Portugal", "southern", 3),
    "RS": ("Serbia", "southern", 3),
    "SI": ("Slovenia", "southern", 3),
    "XK": ("Kosovo", "southern", 3),
}


def patch_and_harmonize_eco(df_eco: pd.DataFrame) -> pd.DataFrame:
    df = df_eco.copy()
    if "gdcapita" in df.columns:
        usd_mask = df["gdcapita"].notna() & (df["gdcapita"] > 1000.0)
        if usd_mask.any():
            df.loc[usd_mask, "gdcapita"] = (df.loc[usd_mask, "gdcapita"] / EU27_GDP_PPP_USD_REF) * 100.0
    for iso2, patch_vals in MANUAL_MACRO_PATCH.items():
        mask = df["cntry"] == iso2
        if mask.any():
            for col, val in patch_vals.items():
                if col in df.columns:
                    df.loc[mask, col] = df.loc[mask, col].fillna(val)
    return df


def load_l2_dictionaries(temp_dir: Path) -> dict[str, Any]:
    reg_path = temp_dir / "region.json"
    eco_path = temp_dir / "eco.json"
    return {
        "region": json.loads(reg_path.read_text(encoding="utf-8")) if reg_path.exists() else {},
        "eco": json.loads(eco_path.read_text(encoding="utf-8")) if eco_path.exists() else {},
    }


def fetch_l2_merged_snapshot(db_path: Path, limit: int | None = None) -> pd.DataFrame:
    sql = "SELECT * FROM l2_ess11_merged"
    if limit is not None:
        sql += f" LIMIT {int(limit)}"
    con = duckdb.connect(str(db_path), read_only=True)
    try:
        return con.execute(sql).df()
    finally:
        con.close()