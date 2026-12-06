# src/steps/s1_1_economic_clusters_l3.py
from __future__ import annotations

import json
from pathlib import Path
import duckdb
import numpy as np
import pandas as pd

CLUSTER_BASE_COLS = ["gdcapita", "ginicoef", "govdebt_annual", "inflation", "unemploy_annual"]
ECO_TIER_LABELS = {0: "Poor", 1: "Mid", 2: "Rich"}


def assign_balanced_economic_tiers(df_node: pd.DataFrame, n_tiers: int = 3) -> pd.DataFrame:
    """Assigns balanced economic tiers (Poor=0, Mid=1, Rich=2) ordered by mean GDP per capita."""
    out = df_node.copy().sort_values(["gdcapita", "cntry"]).reset_index(drop=True)
    n = len(out)
    base_size, rem = divmod(n, n_tiers)
    tier_ids: list[int] = []
    for tier_idx in range(n_tiers):
        count = base_size + (1 if tier_idx < rem else 0)
        tier_ids.extend([tier_idx] * count)

    out["ecogroupfc"] = np.array(tier_ids, dtype=np.int32)
    out["ecogroup"] = out["ecogroupfc"].map(ECO_TIER_LABELS)
    return out.sort_values(["macro_region_fc", "cnt_fc"]).reset_index(drop=True)


def sync_eco_json_tiers(eco_json_path: Path, df_l3_macro: pd.DataFrame) -> None:
    if not eco_json_path.exists():
        return
    payload = json.loads(eco_json_path.read_text(encoding="utf-8"))
    for _, row in df_l3_macro.iterrows():
        iso2 = str(row["cntry"])
        if iso2 in payload and isinstance(payload[iso2], dict):
            payload[iso2]["ecogroup"] = str(row["ecogroup"])
            payload[iso2]["ecogroupfc"] = int(row["ecogroupfc"])
    eco_json_path.write_text(json.dumps(payload, indent=2, ensure_ascii=False), encoding="utf-8")


def fetch_l3_macro_table(db_path: Path) -> pd.DataFrame:
    con = duckdb.connect(str(db_path), read_only=True)
    try:
        return con.execute("SELECT * FROM l3_macro_economics ORDER BY macro_region_fc, cnt_fc").df()
    finally:
        con.close()