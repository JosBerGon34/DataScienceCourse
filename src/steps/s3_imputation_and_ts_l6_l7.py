# src/steps/s3_imputation_and_ts_l6_l7.py
from __future__ import annotations

from pathlib import Path
from typing import Any
import joblib
import numpy as np
import pandas as pd
from sklearn.preprocessing import StandardScaler

from steps.ess11_pipeline import FoldSafeHotDeckImputer

ADVERSE_EXOG_COLS = ["inflation", "unemploy", "govdebt", "ginicoef"]

BG_INTERANNUAL_PATCH: dict[int, dict[str, float]] = {
    3: {"lrscale_mean": 5.18, "inflation": 7.3, "unemploy": 9.0, "govdebt": 17.0, "ginicoef": 31.2, "gdp_growth": 6.5},
    4: {"lrscale_mean": 5.05, "inflation": 12.0, "unemploy": 5.6, "govdebt": 13.7, "ginicoef": 35.9, "gdp_growth": 6.0},
    5: {"lrscale_mean": 4.92, "inflation": 3.0, "unemploy": 10.3, "govdebt": 16.2, "ginicoef": 33.2, "gdp_growth": 0.6},
    6: {"lrscale_mean": 4.84, "inflation": 2.4, "unemploy": 12.3, "govdebt": 17.6, "ginicoef": 33.6, "gdp_growth": 0.8},
    7: {"lrscale_mean": 4.79, "inflation": -1.6, "unemploy": 11.4, "govdebt": 27.0, "ginicoef": 35.4, "gdp_growth": 1.9},
    8: {"lrscale_mean": 4.71, "inflation": -1.3, "unemploy": 7.6, "govdebt": 29.0, "ginicoef": 37.7, "gdp_growth": 3.8},
    9: {"lrscale_mean": 4.66, "inflation": 2.8, "unemploy": 5.2, "govdebt": 22.3, "ginicoef": 39.6, "gdp_growth": 3.1},
    10: {"lrscale_mean": 4.58, "inflation": 2.5, "unemploy": 5.3, "govdebt": 23.9, "ginicoef": 40.0, "gdp_growth": 7.7},
    11: {"lrscale_mean": 4.52, "inflation": 8.6, "unemploy": 4.3, "govdebt": 22.9, "ginicoef": 38.4, "gdp_growth": 1.9},
}


def orient_exog_frame(df_exog: pd.DataFrame, adverse_cols: list[str] | None = None) -> pd.DataFrame:
    cols = adverse_cols if adverse_cols is not None else ADVERSE_EXOG_COLS
    out = df_exog.copy()
    for col in cols:
        if col in out.columns:
            s = pd.to_numeric(out[col], errors="coerce")
            out[col] = -s
    return out


def extract_longitudinal_ess_waves(df_waves: pd.DataFrame, bg_patch: dict[int, dict[str, float]] | None = None) -> pd.DataFrame:
    patch = bg_patch if bg_patch is not None else BG_INTERANNUAL_PATCH
    out = df_waves.copy()
    if "cntry" in out.columns and "essround" in out.columns:
        bg_mask = out["cntry"] == "BG"
        for wave_num, vals in patch.items():
            row_mask = bg_mask & (pd.to_numeric(out["essround"], errors="coerce") == wave_num)
            if row_mask.any():
                for k, v in vals.items():
                    if k in out.columns:
                        out.loc[row_mask, k] = out.loc[row_mask, k].fillna(v)
    return out


def fit_tri_tier_sarimax_5exog(
    series_by_country: dict[str, pd.DataFrame],
    exog_cols: list[str],
    order: tuple[int, int, int] = (1, 1, 1),
    cutoff_year: int = 2020,
) -> dict[str, Any]:
    from statsmodels.tsa.statespace.sarimax import SARIMAX

    fitted: dict[str, Any] = {}
    for cntry, df_c in series_by_country.items():
        df_sub = df_c.copy()
        if "year" in df_sub.columns:
            df_sub = df_sub[pd.to_numeric(df_sub["year"], errors="coerce") <= cutoff_year]
        y = pd.to_numeric(df_sub["lrscale_mean"], errors="coerce").dropna()
        valid_exog = [c for c in exog_cols if c in df_sub.columns]
        exog_aligned = orient_exog_frame(df_sub.loc[y.index, valid_exog]).ffill().bfill()
        scaler = StandardScaler()
        exog_scaled = pd.DataFrame(
            scaler.fit_transform(exog_aligned),
            index=exog_aligned.index,
            columns=valid_exog,
        )
        model = SARIMAX(y.to_numpy(dtype=np.float64), exog=exog_scaled.to_numpy(dtype=np.float64), order=order)
        res = model.fit(disp=False)
        fitted[cntry] = {
            "result": res,
            "scaler": scaler,
            "exog_cols": valid_exog,
            "order": order,
            "cutoff_year": cutoff_year,
        }
    return fitted


def load_l7_imputation_bundle(bundle_path: Path) -> dict[str, Any]:
    return joblib.load(bundle_path)