from __future__ import annotations

import json
from pathlib import Path
from typing import Any
import duckdb
import pandas as pd


def load_l0_contract(temp_dir: Path) -> dict[str, Any]:
    valid_path = temp_dir / "valid_cols.json"
    black_path = temp_dir / "blacklist.json"
    if not valid_path.exists():
        raise FileNotFoundError(f"Missing L0 dictionary: {valid_path}")
    with open(valid_path, "r", encoding="utf-8") as f:
        valid_cols = json.load(f)
    blacklist = json.loads(black_path.read_text(encoding="utf-8")) if black_path.exists() else {}
    return {
        "layer": "L0",
        "valid_cols": valid_cols,
        "blacklist": blacklist,
        "valid_count": len(valid_cols),
    }


def fetch_l1_clean_snapshot(db_path: Path, limit: int | None = None) -> pd.DataFrame:
    sql = "SELECT * FROM l1_ess11_clean"
    if limit is not None:
        sql += f" LIMIT {int(limit)}"
    con = duckdb.connect(str(db_path), read_only=True)
    try:
        return con.execute(sql).df()
    finally:
        con.close()