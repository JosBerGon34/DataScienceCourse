from __future__ import annotations

import json
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

import duckdb
import joblib
import numpy as np
import pandas as pd
from sklearn.ensemble import HistGradientBoostingClassifier
from sklearn.metrics import balanced_accuracy_score, f1_score, log_loss, mean_absolute_error, roc_auc_score
from sklearn.model_selection import StratifiedGroupKFold

from steps.ess11_pipeline import (
    ArchetypeSystemicSVC,
    FoldSafeHotDeckImputer,
    FoldSafeSemanticProjector,
    NON_RESPONSE_CODES,
    ROUTE66_CODES,
    SYS_NAMES,
    X_COMP_CORE,
    X_TRIV_CORE,
)

Z_SYS_SPEC: dict[str, dict[str, Any]] = {
    "stfdem": {"kind": "scale", "min": 0.0, "max": 10.0, "invert": False},
    "trstlgl": {"kind": "scale", "min": 0.0, "max": 10.0, "invert": False},
    "psppsgva": {"kind": "scale", "min": 1.0, "max": 5.0, "invert": False},
    "psppipla": {"kind": "scale", "min": 1.0, "max": 5.0, "invert": False},
    "vote": {"kind": "binary_yes1"},
    "clsprty": {"kind": "binary_yes1"},
    "polintr": {"kind": "scale", "min": 1.0, "max": 4.0, "invert": True},
    "bctprd": {"kind": "binary_yes1"},
    "ipfrule": {"kind": "scale", "min": 1.0, "max": 6.0, "invert": True},
    "ipcrtiv": {"kind": "scale", "min": 1.0, "max": 6.0, "invert": True},
    "impdiff": {"kind": "scale", "min": 1.0, "max": 6.0, "invert": True},
}

Z_SYS_COLS: list[str] = list(Z_SYS_SPEC.keys())
X_BASE_CORE: list[str] = X_COMP_CORE + X_TRIV_CORE

DOMAIN_COLS: dict[str, list[str]] = {
    "immig": ["imdfetn", "impcntr", "imbgeco", "imwbcnt"],
    "inst": ["stfgov", "trstprt"],
    "redis": ["lrnobed", "hmsacld", "gincdif"],
}

ARCHETYPE_CENTROIDS = np.array(
    [
        [0.80, 0.80, 0.75, 0.75, 0.90, 0.85, 0.75, 0.15, 0.80, 0.45, 0.45],  # 0: Prosistema_Plus
        [0.65, 0.70, 0.55, 0.55, 0.80, 0.55, 0.55, 0.20, 0.70, 0.45, 0.45],  # 1: Prosistema_Minus
        [0.20, 0.25, 0.15, 0.15, 0.20, 0.15, 0.20, 0.15, 0.35, 0.35, 0.35],  # 2: Nihilista
        [0.25, 0.30, 0.40, 0.40, 0.45, 0.40, 0.75, 0.85, 0.25, 0.80, 0.80],  # 3: Disruptor
    ],
    dtype=np.float64,
)

BAND_LABELS: dict[int, str] = {
    0: "0-2 (Far-Left / Left)",
    1: "3-4 (Center-Left)",
    2: "5 (Exact Center)",
    3: "6-7 (Center-Right)",
    4: "8-10 (Right / Far-Right)",
}


def map_lrscale_to_5band(series: pd.Series) -> np.ndarray:
    s = pd.to_numeric(series, errors="coerce").to_numpy(dtype=np.float64)
    out = np.full(len(s), -1, dtype=np.int32)
    out[(s >= 0) & (s <= 2)] = 0
    out[(s >= 3) & (s <= 4)] = 1
    out[s == 5] = 2
    out[(s >= 6) & (s <= 7)] = 3
    out[(s >= 8) & (s <= 10)] = 4
    return out


def compute_smooth_inv_freq_weights(y: np.ndarray, base_weights: np.ndarray, power: float = 0.45) -> np.ndarray:
    classes, counts = np.unique(y, return_counts=True)
    freq_map = {int(c): float(cnt) for c, cnt in zip(classes, counts)}
    inv = np.array([(len(y) / (len(classes) * freq_map[int(yi)])) ** power for yi in y], dtype=np.float64)
    w = base_weights.astype(np.float64) * inv
    return w / np.mean(w)


def run_step4_semantic_fe_l8(
    db_path: Path,
    models_dir: Path,
    var_dict_path: Path,
    n_splits: int = 9,
    random_state: int = 42,
) -> dict[str, Any]:
    models_dir.mkdir(parents=True, exist_ok=True)
    con = duckdb.connect(str(db_path))
    try:
        source_table = "l7_ess11_audited"
        df = con.execute(f"SELECT * FROM {source_table}").df()
        df = df[df["lrscale"].notna()].reset_index(drop=True)

        y_band = map_lrscale_to_5band(df["lrscale"])
        valid_mask = y_band >= 0
        df = df.loc[valid_mask].reset_index(drop=True)
        y_band = y_band[valid_mask]

        groups = df["cntry"].astype(str).to_numpy()
        strata = pd.to_numeric(df.get("ecogroupfc", 1), errors="coerce").fillna(1).to_numpy(dtype=np.int32)
        anweight = pd.to_numeric(df.get("anweight", 1.0), errors="coerce").fillna(1.0).to_numpy(dtype=np.float64)

        pool_cols = X_BASE_CORE + Z_SYS_COLS
        work = df.copy()
        for col in pool_cols:
            if col not in work.columns:
                work[col] = np.nan
            s = pd.to_numeric(work[col], errors="coerce")
            r66_col = f"{col}_route66"
            if r66_col not in work.columns:
                work[r66_col] = s.isin(ROUTE66_CODES).astype(np.float32)
            work[col] = s.where(~s.isin(NON_RESPONSE_CODES | ROUTE66_CODES), np.nan)

        Z_oriented = pd.DataFrame(index=work.index)
        for col in Z_SYS_COLS:
            s = pd.to_numeric(work[col], errors="coerce")
            spec = Z_SYS_SPEC[col]
            if spec["kind"] == "binary_yes1":
                vals = np.where(s.isna(), np.nan, np.where(s == 1, 1.0, 0.0))
            else:
                lo, hi = spec["min"], spec["max"]
                vals = np.clip((s - lo) / (hi - lo), 0.0, 1.0)
                if spec.get("invert", False):
                    vals = 1.0 - vals
            Z_oriented[f"zs_{col}"] = vals.astype(np.float64)
        zs_cols = list(Z_oriented.columns)

        X_pool_raw = pd.concat([work[X_BASE_CORE], Z_oriented], axis=1)
        X_core_raw = work[X_BASE_CORE]
        scale0_10 = ["stfgov", "imbgeco", "imwbcnt", "trstprt"]
        route_cols = [f"{c}_route66" for c in pool_cols if f"{c}_route66" in work.columns]

        e3 = pd.DataFrame(index=work.index)
        e3["na_total_in"] = X_pool_raw.isna().sum(axis=1).astype(np.float32)
        e3["na_ratio_in"] = (e3["na_total_in"] / len(pool_cols)).astype(np.float32)
        mid5_0_10 = (X_core_raw[scale0_10] == 5).sum(axis=1)
        ext_0_10 = ((X_core_raw[scale0_10] == 0) | (X_core_raw[scale0_10] == 10)).sum(axis=1)
        e3["mid5_0_10_in"] = mid5_0_10.astype(np.float32)
        e3["ext_0_10_in"] = ext_0_10.astype(np.float32)
        e3["mid_vs_ext_ratio_in"] = ((mid5_0_10 + 0.5) / (ext_0_10 + 0.5)).astype(np.float32)
        e3["struct_route66_count"] = (
            work[route_cols].apply(pd.to_numeric, errors="coerce").fillna(0).gt(0).sum(axis=1).astype(np.float32)
            if route_cols else np.float32(0.0)
        )
        e3["has_struct_route66"] = (e3["struct_route66_count"] > 0).astype(np.float32)

        sgkf = StratifiedGroupKFold(n_splits=n_splits, shuffle=True, random_state=random_state)
        splits = list(sgkf.split(X_pool_raw, strata, groups))

        oof_core_imp = pd.DataFrame(index=work.index, columns=X_BASE_CORE, dtype=np.float32)
        oof_svc = pd.DataFrame(index=work.index, dtype=np.float32)
        oof_e4 = pd.DataFrame(index=work.index, dtype=np.float32)
        oof_e5 = pd.DataFrame(index=work.index, dtype=np.float32)
        fold_records: list[dict[str, Any]] = []

        for fold_id, (tr_idx, va_idx) in enumerate(splits):
            imp = FoldSafeHotDeckImputer(n_neighbors=3, random_state=random_state + fold_id)
            imp.fit(X_pool_raw.iloc[tr_idx], strata=strata[tr_idx])

            pool_tr = imp.transform(X_pool_raw.iloc[tr_idx], strata=strata[tr_idx])
            pool_va = imp.transform(X_pool_raw.iloc[va_idx], strata=strata[va_idx])

            svc = ArchetypeSystemicSVC(zs_cols=zs_cols, centroids=ARCHETYPE_CENTROIDS, random_state=random_state)
            svc.fit(pool_tr[zs_cols])
            svc_tr = svc.transform_val(pool_tr[zs_cols])
            svc_va = svc.transform_val(pool_va[zs_cols])

            proj = FoldSafeSemanticProjector(domain_cols=DOMAIN_COLS)
            proj.fit(pool_tr[X_BASE_CORE])
            e4_tr, e5_tr = proj.transform_blocks(pool_tr[X_BASE_CORE], svc_tr)
            e4_va, e5_va = proj.transform_blocks(pool_va[X_BASE_CORE], svc_va)

            oof_core_imp.iloc[va_idx] = pool_va[X_BASE_CORE].astype(np.float32)
            if oof_svc.empty:
                for col in svc_va.columns:
                    oof_svc[col] = np.nan
                for col in e4_va.columns:
                    oof_e4[col] = np.nan
                for col in e5_va.columns:
                    oof_e5[col] = np.nan
            oof_svc.iloc[va_idx] = svc_va
            oof_e4.iloc[va_idx] = e4_va
            oof_e5.iloc[va_idx] = e5_va

            X_tr_e1 = pool_tr[X_BASE_CORE].astype(np.float32)
            X_va_e1 = pool_va[X_BASE_CORE].astype(np.float32)
            X_tr_e6 = pd.concat([X_tr_e1, e3.iloc[tr_idx], svc_tr, e4_tr, e5_tr], axis=1)
            X_va_e6 = pd.concat([X_va_e1, e3.iloc[va_idx], svc_va, e4_va, e5_va], axis=1)

            clf_e1 = HistGradientBoostingClassifier(max_iter=180, learning_rate=0.05, max_depth=6, random_state=random_state)
            clf_e1.fit(X_tr_e1, y_band[tr_idx], sample_weight=anweight[tr_idx])
            p_e1 = clf_e1.predict_proba(X_va_e1)

            w_tr_smooth = compute_smooth_inv_freq_weights(y_band[tr_idx], anweight[tr_idx])
            clf_e6 = HistGradientBoostingClassifier(max_iter=220, learning_rate=0.05, max_depth=6, random_state=random_state)
            clf_e6.fit(X_tr_e6, y_band[tr_idx], sample_weight=w_tr_smooth)
            p_e6 = clf_e6.predict_proba(X_va_e6)

            exp_y_e6 = np.sum(p_e6 * np.arange(5)[None, :], axis=1)
            fold_records.append(
                {
                    "fold": fold_id,
                    "val_countries": ",".join(sorted(np.unique(groups[va_idx]))),
                    "n_val": int(len(va_idx)),
                    "e1_auc_ovr": float(roc_auc_score(y_band[va_idx], p_e1, multi_class="ovr", average="macro")),
                    "e1_f1_macro": float(f1_score(y_band[va_idx], np.argmax(p_e1, axis=1), average="macro")),
                    "e6_auc_ovr": float(roc_auc_score(y_band[va_idx], p_e6, multi_class="ovr", average="macro")),
                    "e6_f1_macro": float(f1_score(y_band[va_idx], np.argmax(p_e6, axis=1), average="macro")),
                    "e6_bal_acc": float(balanced_accuracy_score(y_band[va_idx], np.argmax(p_e6, axis=1))),
                    "e6_log_loss": float(log_loss(y_band[va_idx], p_e6, labels=[0, 1, 2, 3, 4])),
                    "e6_mae_band": float(mean_absolute_error(y_band[va_idx], exp_y_e6)),
                }
            )

        # Fit full-dataset reference transformers for production inference
        ref_imputer = FoldSafeHotDeckImputer(n_neighbors=3, random_state=random_state)
        ref_imputer.fit(X_pool_raw, strata=strata)
        full_pool_imp = ref_imputer.transform(X_pool_raw, strata=strata)

        ref_svc = ArchetypeSystemicSVC(zs_cols=zs_cols, centroids=ARCHETYPE_CENTROIDS, random_state=random_state)
        ref_svc.fit(full_pool_imp[zs_cols])
        full_svc = ref_svc.transform_val(full_pool_imp[zs_cols])

        ref_projector = FoldSafeSemanticProjector(domain_cols=DOMAIN_COLS)
        ref_projector.fit(full_pool_imp[X_BASE_CORE])

        meta_cols = [
            c for c in ["idno", "cntry", "macro_region", "macro_region_fc", "ecogroup", "ecogroupfc", "anweight", "lrscale"]
            if c in df.columns
        ]
        df_l8 = pd.concat(
            [
                df[meta_cols].reset_index(drop=True),
                pd.Series(y_band, name="lrscale_band"),
                pd.Series(np.zeros(len(df), dtype=np.int32), name="synth_flag"),
                oof_core_imp.reset_index(drop=True),
                e3.reset_index(drop=True),
                oof_svc.reset_index(drop=True),
                oof_e4.reset_index(drop=True),
                oof_e5.reset_index(drop=True),
            ],
            axis=1,
        )

        engineered_cols = list(e3.columns) + list(oof_svc.columns) + list(oof_e4.columns) + list(oof_e5.columns)
        feature_cols = X_BASE_CORE + engineered_cols
        df_folds = pd.DataFrame(fold_records)

        con.register("tmp_l8_df", df_l8)
        con.execute("CREATE OR REPLACE TABLE l8_ess11_semantic_fe AS SELECT * FROM tmp_l8_df")
        con.unregister("tmp_l8_df")

        con.register("tmp_l8_folds", df_folds)
        con.execute("CREATE OR REPLACE TABLE l8_fold_metrics AS SELECT * FROM tmp_l8_folds")
        con.unregister("tmp_l8_folds")

        l8_bundle = {
            "version": "L8_v2_semantic_fe_svc",
            "created_utc": datetime.now(timezone.utc).isoformat(),
            "z_sys_cols": Z_SYS_COLS,
            "z_sys_spec": Z_SYS_SPEC,
            "archetype_centroids": ARCHETYPE_CENTROIDS,
            "sys_names": SYS_NAMES,
            "x_base_core": X_BASE_CORE,
            "domain_cols": DOMAIN_COLS,
            "engineered_cols": engineered_cols,
            "feature_cols": feature_cols,
            "band_labels": BAND_LABELS,
            "ref_imputer": ref_imputer,
            "ref_svc": ref_svc,
            "ref_projector": ref_projector,
        }
        l8_bundle_path = models_dir / "l8_semantic_fe_svc_bundle.joblib"
        joblib.dump(l8_bundle, l8_bundle_path, compress=3)

        l8_fold_cache = {
            "splits": [(tr.tolist(), va.tolist()) for tr, va in splits],
            "feature_cols": feature_cols,
            "n_splits": n_splits,
            "random_state": random_state,
        }
        l8_cache_path = models_dir / "l8_fold_cache.joblib"
        joblib.dump(l8_fold_cache, l8_cache_path, compress=3)

        if var_dict_path.exists():
            contract = json.loads(var_dict_path.read_text(encoding="utf-8"))
            contract.update(
                {
                    "l8_completed": True,
                    "l8_feature_count": len(feature_cols),
                    "l8_bundle_path": str(l8_bundle_path),
                }
            )
            var_dict_path.write_text(json.dumps(contract, indent=2, ensure_ascii=False), encoding="utf-8")

        return {
            "rows": len(df_l8),
            "cols": df_l8.shape[1],
            "features": len(feature_cols),
            "e6_auc_mean": float(df_folds["e6_auc_ovr"].mean()),
            "e6_f1_mean": float(df_folds["e6_f1_macro"].mean()),
            "l8_bundle_path": str(l8_bundle_path),
        }
    finally:
        con.close()