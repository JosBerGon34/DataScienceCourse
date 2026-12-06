#!/usr/bin/env python3
from __future__ import annotations

import json
import os
import sys
import urllib.request
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

import duckdb
import joblib
import numpy as np
import pandas as pd
from scipy.special import expit
from sklearn.base import BaseEstimator, ClassifierMixin, TransformerMixin
from sklearn.calibration import CalibratedClassifierCV
from sklearn.neighbors import NearestNeighbors
from sklearn.preprocessing import RobustScaler
from sklearn.svm import SVC

NON_RESPONSE_CODES = {
    7, 8, 9, 77, 88, 99, 777, 888, 999,
    7777, 8888, 9999, 77777, 88888, 99999, 7777777, 8888888, 9999999,
}
ROUTE66_CODES = {6, 66, 666, 6666}

COMP_THEORETICAL_BOUNDS: dict[str, tuple[float, float, float]] = {
    "stfgov":  (0.0, 10.0, 5.0),
    "imdfetn": (1.0, 4.0,  2.5),
    "impcntr": (1.0, 4.0,  2.5),
    "imbgeco": (0.0, 10.0, 5.0),
    "imwbcnt": (0.0, 10.0, 5.0),
    "trstprt": (0.0, 10.0, 5.0),
    "lrnobed": (1.0, 5.0,  3.0),
    "hmsacld": (1.0, 5.0,  3.0),
    "gincdif": (1.0, 5.0,  3.0),
}

X_COMP_CORE = [
    "stfgov", "imdfetn", "impcntr", "imbgeco", "imwbcnt",
    "trstprt", "lrnobed", "hmsacld", "gincdif",
]
X_TRIV_CORE = ["crmvct", "aesfdrk", "health"]

Z_SYS_DEFAULT_COLS = [
    "stfdem", "trstlgl", "psppsgva", "psppipla",
    "vote", "clsprty", "polintr", "bctprd",
    "ipfrule", "ipcrtiv", "impdiff",
]

SYS_NAMES: dict[int, str] = {
    0: "Prosistema_Plus",
    1: "Prosistema_Minus",
    2: "Nihilista",
    3: "Disruptor",
    4: "Anomalo_Indeterminado",
}

DEFAULT_BAND_LABELS: dict[int, str] = {
    0: "0-2 (Far-Left / Left)",
    1: "3-4 (Center-Left)",
    2: "5 (Exact Center)",
    3: "6-7 (Center-Right)",
    4: "8-10 (Right / Far-Right)",
}

ARCHETYPE_CENTROIDS = np.array(
    [
        [0.80, 0.80, 0.75, 0.75,  1.00, 1.00, 0.85, 0.25,  0.80, 0.35, 0.35],
        [0.75, 0.75, 0.70, 0.70,  1.00, 0.00, 0.35, 0.00,  0.80, 0.65, 0.65],
        [0.20, 0.20, 0.20, 0.20,  0.00, 0.00, 0.15, 0.00,  0.40, 0.50, 0.50],
        [0.20, 0.20, 0.20, 0.20,  0.00, 1.00, 0.85, 1.00,  0.20, 0.15, 0.15],
    ],
    dtype=np.float64,
)

DEFAULT_STAGING_HF_BASE = os.getenv(
    "ESS11_STAGING_HF_BASE",
    "https://huggingface.co/datasets/JBG89Spain/ESSsurveys.sav/resolve/main",
).rstrip("/")

STAGING_ASSETS = (
    "ESSCodebook.html",
    "valid_cols.json",
    "blacklist.json",
    "ESSproject.csv",
)

RAW_CLEANUP_TARGETS = (
    "ESSproject.csv",
    "ESSproject.csv.part",
    "ESSproject_raw.csv",
    "ess11_raw_slice.parquet",
    "l1_checkpoint.json",
)


class FoldSafeHotDeckImputer(BaseEstimator, TransformerMixin):
    """Fold-safe stratum-aware Hot-Deck imputer fitted strictly on train_idx."""

    def __init__(self, n_neighbors: int = 5, random_state: int = 42):
        self.n_neighbors = n_neighbors
        self.random_state = random_state

    def fit(self, X: pd.DataFrame, y: Any = None, strata: np.ndarray | None = None):
        self.feature_names_ = list(X.columns)
        X_num = X[self.feature_names_].apply(pd.to_numeric, errors="coerce").to_numpy(dtype=np.float64)

        mins = np.nanmin(X_num, axis=0)
        maxs = np.nanmax(X_num, axis=0)
        meds_glob = np.nanmedian(X_num, axis=0)
        self.col_mins_ = np.where(np.isfinite(mins), mins, 0.0)
        self.col_maxs_ = np.where(np.isfinite(maxs), maxs, 1.0)
        self.global_medians_ = np.where(np.isfinite(meds_glob), meds_glob, 0.0)

        s_arr = (
            np.zeros(len(X), dtype=np.int32)
            if strata is None
            else np.asarray(strata, dtype=np.int32)
        )
        self.stratum_medians_: dict[int, np.ndarray] = {}
        self.scalers_by_stratum_: dict[int, RobustScaler] = {}
        self.nn_by_stratum_: dict[int, NearestNeighbors] = {}
        self.donors_by_stratum_: dict[int, np.ndarray] = {}

        for st in np.unique(s_arr):
            st_int = int(st)
            sub = X_num[s_arr == st]
            med = np.nanmedian(sub, axis=0)
            med = np.where(np.isfinite(med), med, self.global_medians_)
            self.stratum_medians_[st_int] = med

            filled = np.where(np.isfinite(sub), sub, med[None, :])
            complete = filled[np.all(np.isfinite(filled), axis=1)]
            if len(complete) > 0:
                scaler = RobustScaler()
                scaled_donors = scaler.fit_transform(complete)
                nn = NearestNeighbors(n_neighbors=min(self.n_neighbors, len(complete)))
                nn.fit(scaled_donors)
                self.scalers_by_stratum_[st_int] = scaler
                self.nn_by_stratum_[st_int] = nn
                self.donors_by_stratum_[st_int] = complete

        return self

    def transform(self, X: pd.DataFrame, strata: np.ndarray | None = None) -> pd.DataFrame:
        X_num = X[self.feature_names_].apply(pd.to_numeric, errors="coerce").to_numpy(dtype=np.float64)
        na_mask = ~np.isfinite(X_num)
        row_has_na = na_mask.any(axis=1)
        X_out = X_num.copy()

        s_arr = (
            np.zeros(len(X), dtype=np.int32)
            if strata is None
            else np.asarray(strata, dtype=np.int32)
        )

        if row_has_na.any() and self.donors_by_stratum_:
            rng = np.random.default_rng(self.random_state)
            fallback_key = next(iter(self.donors_by_stratum_))
            for st in np.unique(s_arr[row_has_na]):
                st_int = int(st)
                idx_rows = np.where((s_arr == st) & row_has_na)[0]
                st_key = st_int if st_int in self.donors_by_stratum_ else fallback_key
                meds = self.stratum_medians_.get(st_key, self.global_medians_)

                query_mat = X_out[idx_rows].copy()
                for r_local, r_global in enumerate(idx_rows):
                    miss_j = na_mask[r_global]
                    query_mat[r_local, miss_j] = meds[miss_j]

                q_scaled = self.scalers_by_stratum_[st_key].transform(query_mat)
                _, neighbor_indices = self.nn_by_stratum_[st_key].kneighbors(q_scaled)
                donors = self.donors_by_stratum_[st_key]

                for r_local, r_global in enumerate(idx_rows):
                    miss_j = na_mask[r_global]
                    chosen_donor = donors[rng.choice(neighbor_indices[r_local])]
                    X_out[r_global, miss_j] = chosen_donor[miss_j]

        still_na = ~np.isfinite(X_out)
        if still_na.any():
            r_idx, c_idx = np.where(still_na)
            X_out[r_idx, c_idx] = self.global_medians_[c_idx]

        X_out = np.clip(X_out, self.col_mins_, self.col_maxs_)
        return pd.DataFrame(X_out, columns=self.feature_names_, index=X.index)


class ArchetypeSystemicSVC(BaseEstimator, ClassifierMixin):
    """4-class RBF-SVC over systemic space expanded to 5 latent profiles with uncertainty band."""

    def __init__(
        self,
        zs_cols: list[str],
        centroids: np.ndarray | None = None,
        anomaly_thr: float = 0.55,
        c_val: float = 1.5,
        max_fit: int = 8000,
        random_state: int = 42,
    ):
        self.zs_cols = zs_cols
        self.centroids = ARCHETYPE_CENTROIDS if centroids is None else np.asarray(centroids, dtype=np.float64)
        self.anomaly_thr = anomaly_thr
        self.c_val = c_val
        self.max_fit = max_fit
        self.random_state = random_state

    def _pseudo_labels(self, Z: np.ndarray) -> np.ndarray:
        dists = np.linalg.norm(Z[:, None, :] - self.centroids[None, :, :], axis=2)
        return np.argmin(dists, axis=1).astype(np.int32)

    def fit(self, Z_df: pd.DataFrame, y: Any = None):
        Z = Z_df[self.zs_cols].apply(pd.to_numeric, errors="coerce").fillna(0.5).to_numpy(dtype=np.float64)
        labels = self._pseudo_labels(Z) if y is None else np.asarray(y, dtype=np.int32)

        if len(Z) > self.max_fit:
            rng = np.random.default_rng(self.random_state)
            sel = rng.choice(len(Z), size=self.max_fit, replace=False)
            Z_fit, y_fit = Z[sel], labels[sel]
        else:
            Z_fit, y_fit = Z, labels

        base_svc = SVC(
            C=self.c_val,
            kernel="rbf",
            class_weight="balanced",
            random_state=self.random_state,
        )
        unique_counts = np.bincount(y_fit[y_fit >= 0]) if len(y_fit) > 0 else np.array([])
        min_cls_n = int(unique_counts[unique_counts > 0].min()) if len(unique_counts[unique_counts > 0]) > 0 else 0
        if min_cls_n >= 2:
            cv_folds = min(3, min_cls_n)
            self.svc_ = CalibratedClassifierCV(estimator=base_svc, cv=cv_folds, ensemble=False)
        else:
            self.svc_ = SVC(
                C=self.c_val,
                kernel="rbf",
                class_weight="balanced",
                probability=True,
                random_state=self.random_state,
            )
        self.svc_.fit(Z_fit, y_fit)
        return self

    def _proba_to_df(self, P4: np.ndarray, index: pd.Index) -> pd.DataFrame:
        p4_full = np.zeros((len(index), 4), dtype=np.float32)
        for col_i, cls_id in enumerate(self.svc_.classes_):
            c_int = int(cls_id)
            if 0 <= c_int < 4:
                p4_full[:, c_int] = P4[:, col_i]

        max_p = p4_full.max(axis=1)
        is_anom = (max_p < self.anomaly_thr).astype(np.float32)
        p_anom = np.clip((self.anomaly_thr - max_p) / max(self.anomaly_thr, 1e-6), 0.0, 1.0) * is_anom
        P5 = np.column_stack([p4_full * (1.0 - p_anom)[:, None], p_anom]).astype(np.float32)
        p5_sum = np.maximum(np.sum(P5, axis=1, keepdims=True), 1e-8)
        P5 = P5 / p5_sum

        eps = 1e-7
        entropy = -np.sum(P5 * np.log(np.clip(P5, eps, 1.0)), axis=1).astype(np.float32)
        pred_cls = np.where(is_anom > 0, 4, np.argmax(p4_full, axis=1)).astype(np.int32)

        sys_fake_neutral_weight = (
            1.00 * P5[:, 2]
            + 1.20 * P5[:, 3]
            + 0.80 * P5[:, 4]
            - 0.80 * P5[:, 0]
            - 0.50 * P5[:, 1]
        ).astype(np.float32)

        return pd.DataFrame(
            {
                "svc_p0_prosistema_plus": P5[:, 0],
                "svc_p1_prosistema_minus": P5[:, 1],
                "svc_p2_nihilista": P5[:, 2],
                "svc_p3_disruptor": P5[:, 3],
                "svc_p4_anomalo": P5[:, 4],
                "svc_sys_pred": pred_cls,
                "svc_sys_entropy": entropy,
                "sys_fake_neutral_weight": sys_fake_neutral_weight,
            },
            index=index,
        )

    def transform_val(self, Z_va_df: pd.DataFrame) -> pd.DataFrame:
        Z = Z_va_df[self.zs_cols].apply(pd.to_numeric, errors="coerce").fillna(0.5).to_numpy(dtype=np.float64)
        P4 = self.svc_.predict_proba(Z)
        return self._proba_to_df(P4, Z_va_df.index)


class FoldSafeSemanticProjector(BaseEstimator, TransformerMixin):
    """Computes fold-safe _comp ceiling quantiles, _triv normalization, *_gr, scores & *_mean."""

    def __init__(self, domain_cols: dict[str, list[str]]):
        self.domain_cols = domain_cols

    def fit(self, X_core_tr: pd.DataFrame, y: Any = None):
        self.comp_q75_: dict[str, float] = {}
        for col in X_COMP_CORE:
            arr = pd.to_numeric(X_core_tr[col], errors="coerce").to_numpy(dtype=np.float64)
            q = float(np.nanpercentile(arr, 75.0)) if np.isfinite(arr).any() else 0.0
            self.comp_q75_[col] = q

        triv_mat = X_core_tr[X_TRIV_CORE].apply(pd.to_numeric, errors="coerce").to_numpy(dtype=np.float64)
        mu = np.nanmean(triv_mat, axis=0)
        sd = np.nanstd(triv_mat, axis=0)
        self.triv_mu_ = np.where(np.isfinite(mu), mu, 0.0)
        self.triv_sd_ = np.where(np.isfinite(sd) & (sd > 1e-6), sd, 1.0)
        return self

    def transform_blocks(self, X_core: pd.DataFrame, svc_df: pd.DataFrame) -> tuple[pd.DataFrame, pd.DataFrame]:
        U_comp = pd.DataFrame(index=X_core.index)
        mid_hits, ceil_hits = [], []

        for col in X_COMP_CORE:
            lo, hi, mid = COMP_THEORETICAL_BOUNDS[col]
            s = pd.to_numeric(X_core[col], errors="coerce").to_numpy(dtype=np.float64)
            U_comp[col] = np.clip((s - lo) / max(hi - lo, 1e-6), 0.0, 1.0)
            mid_hits.append(np.isclose(s, mid, atol=0.5).astype(np.float32))
            ceil_hits.append((s >= self.comp_q75_[col]).astype(np.float32))

        comp_mid_rate = np.mean(np.column_stack(mid_hits), axis=1).astype(np.float32)
        comp_ceil_rate = np.mean(np.column_stack(ceil_hits), axis=1).astype(np.float32)

        e4 = pd.DataFrame(index=X_core.index)
        for dom in ("immig", "inst", "redis"):
            cols = [c for c in self.domain_cols.get(dom, []) if c in U_comp.columns]
            if cols:
                sub = U_comp[cols].to_numpy(dtype=np.float64)
                e4[f"{dom}_std_gr"] = np.std(sub, axis=1).astype(np.float32)
                e4[f"{dom}_range_gr"] = (np.max(sub, axis=1) - np.min(sub, axis=1)).astype(np.float32)

        sys_risk_prob = expit(2.0 * svc_df["sys_fake_neutral_weight"].to_numpy(np.float32))
        e4["comp_mid_rate"] = comp_mid_rate
        e4["comp_ceil_rate"] = comp_ceil_rate
        e4["fake_neutral_score"] = (comp_mid_rate * sys_risk_prob).astype(np.float32)

        crmvct = pd.to_numeric(X_core.get("crmvct", 2), errors="coerce").fillna(2).to_numpy(dtype=np.float64)
        aesfdrk = pd.to_numeric(X_core.get("aesfdrk", 2), errors="coerce").fillna(2).to_numpy(dtype=np.float64)
        triv_strain = ((crmvct == 1).astype(np.float32) + (aesfdrk >= 3).astype(np.float32)) / 2.0
        p_prosistema_plus = svc_df["svc_p0_prosistema_plus"].to_numpy(np.float32)
        e4["ceiling_desirability_score"] = (
            comp_ceil_rate * p_prosistema_plus * (0.35 + 0.65 * triv_strain)
        ).astype(np.float32)

        triv_mat = X_core[X_TRIV_CORE].apply(pd.to_numeric, errors="coerce").to_numpy(dtype=np.float64)
        triv_z = (triv_mat - self.triv_mu_) / self.triv_sd_
        triv_z_mean = np.mean(triv_z, axis=1).astype(np.float32)
        e4["comp_vs_triv_divergence"] = (comp_mid_rate - np.tanh(np.abs(triv_z_mean))).astype(np.float32)

        e5 = pd.DataFrame(index=X_core.index)
        for dom in ("immig", "inst", "redis"):
            cols = [c for c in self.domain_cols.get(dom, []) if c in U_comp.columns]
            if cols:
                e5[f"{dom}_mean"] = U_comp[cols].mean(axis=1).astype(np.float32)

        return e4, e5


class ESS11IdeologySystemicPipeline(BaseEstimator, ClassifierMixin):
    """Self-contained production wrapper for end-to-end 5-band ideological & systemic inference."""

    def __init__(
        self,
        l8_bundle: dict[str, Any],
        l9_bundle: dict[str, Any],
        feature_dictionaries: dict[str, Any] | None = None,
    ):
        self.l8_bundle = l8_bundle
        self.l9_bundle = l9_bundle
        self.feature_dictionaries = feature_dictionaries or {}

    def _preprocess_to_features(self, df_raw: pd.DataFrame) -> pd.DataFrame:
        z_sys_cols: list[str] = self.l8_bundle["z_sys_cols"]
        z_sys_spec: dict[str, dict[str, Any]] = self.l8_bundle["z_sys_spec"]
        x_base_core: list[str] = self.l8_bundle["x_base_core"]
        ref_imputer: FoldSafeHotDeckImputer = self.l8_bundle["ref_imputer"]
        ref_svc: ArchetypeSystemicSVC = self.l8_bundle["ref_svc"]
        ref_projector: FoldSafeSemanticProjector = self.l8_bundle["ref_projector"]

        df = df_raw.copy()
        pool_cols = list(dict.fromkeys(x_base_core + z_sys_cols))

        for col in pool_cols:
            if col not in df.columns:
                df[col] = np.nan
            s = pd.to_numeric(df[col], errors="coerce")
            r66_col = f"{col}_route66"
            if r66_col not in df.columns:
                df[r66_col] = s.isin(ROUTE66_CODES).astype(np.float32)
            df[col] = s.where(~s.isin(NON_RESPONSE_CODES | ROUTE66_CODES), np.nan)

        Z_oriented = pd.DataFrame(index=df.index)
        for col in z_sys_cols:
            s = pd.to_numeric(df[col], errors="coerce")
            spec = z_sys_spec[col]
            if spec.get("kind") == "binary_yes1":
                vals = np.where(np.isnan(s), np.nan, np.where(s == 1, 1.0, 0.0))
            else:
                lo, hi = float(spec["min"]), float(spec["max"])
                vals = np.clip((s - lo) / max(hi - lo, 1e-6), 0.0, 1.0)
                if spec.get("invert", False):
                    vals = 1.0 - vals
            Z_oriented[f"zs_{col}"] = np.asarray(vals, dtype=np.float64)

        zs_cols = list(Z_oriented.columns)
        X_pool_raw = pd.concat([df[x_base_core], Z_oriented], axis=1)
        X_core_raw = df[x_base_core]
        scale0_10 = [c for c in ["stfgov", "imbgeco", "imwbcnt", "trstprt"] if c in X_core_raw.columns]
        route_cols = [f"{c}_route66" for c in pool_cols if f"{c}_route66" in df.columns]

        e3 = pd.DataFrame(index=df.index)
        e3["na_total_in"] = X_pool_raw.isna().sum(axis=1).astype(np.float32)
        e3["na_ratio_in"] = (e3["na_total_in"] / max(len(pool_cols), 1)).astype(np.float32)

        if scale0_10:
            mid5_0_10 = (X_core_raw[scale0_10] == 5).sum(axis=1)
            ext_0_10 = ((X_core_raw[scale0_10] == 0) | (X_core_raw[scale0_10] == 10)).sum(axis=1)
        else:
            mid5_0_10 = pd.Series(0, index=df.index)
            ext_0_10 = pd.Series(0, index=df.index)

        e3["mid5_0_10_in"] = mid5_0_10.astype(np.float32)
        e3["ext_0_10_in"] = ext_0_10.astype(np.float32)
        e3["mid_vs_ext_ratio_in"] = ((mid5_0_10 + 0.5) / (ext_0_10 + 0.5)).astype(np.float32)
        e3["struct_route66_count"] = (
            df[route_cols].apply(pd.to_numeric, errors="coerce").fillna(0).gt(0).sum(axis=1).astype(np.float32)
            if route_cols
            else np.float32(0.0)
        )
        e3["has_struct_route66"] = (e3["struct_route66_count"] > 0).astype(np.float32)

        strata = pd.to_numeric(df.get("ecogroupfc", 1), errors="coerce").fillna(1).to_numpy(dtype=np.int32)
        pool_imp = ref_imputer.transform(X_pool_raw, strata=strata)
        X_core_imp = pool_imp[x_base_core]
        Z_imp = pool_imp[zs_cols]

        svc_df = ref_svc.transform_val(Z_imp)
        e4_df, e5_df = ref_projector.transform_blocks(X_core_imp, svc_df)

        return pd.concat([X_core_imp.astype(np.float32), e3, svc_df, e4_df, e5_df], axis=1)

    def predict_proba(self, df_raw: pd.DataFrame) -> np.ndarray:
        X_full = self._preprocess_to_features(df_raw)
        pruned_feats = self.l9_bundle["pruned_features"]
        return self.l9_bundle["model"].predict_proba(X_full[pruned_feats])

    def predict(self, df_raw: pd.DataFrame) -> np.ndarray:
        return np.argmax(self.predict_proba(df_raw), axis=1).astype(np.int32)

    def predict_with_audit(self, df_raw: pd.DataFrame) -> pd.DataFrame:
        X_full = self._preprocess_to_features(df_raw)
        proba = self.l9_bundle["model"].predict_proba(X_full[self.l9_bundle["pruned_features"]])
        band_pred = np.argmax(proba, axis=1).astype(np.int32)
        band_labels = self.l9_bundle.get("band_labels", DEFAULT_BAND_LABELS)
        sys_names = self.l8_bundle.get("sys_names", SYS_NAMES)

        out = pd.DataFrame(index=df_raw.index)
        out["pred_lrscale_band"] = band_pred
        out["pred_lrscale_label"] = pd.Series(band_pred, index=df_raw.index).map(band_labels)
        out["expected_band_score"] = np.sum(proba * np.arange(proba.shape[1])[None, :], axis=1).round(4)
        for b in range(proba.shape[1]):
            out[f"prob_band_{b}"] = proba[:, b].round(4)
        out["svc_sys_pred"] = X_full["svc_sys_pred"].astype(np.int32)
        out["svc_sys_label"] = X_full["svc_sys_pred"].astype(np.int32).map(sys_names)
        out["sys_fake_neutral_weight"] = X_full["sys_fake_neutral_weight"].round(4)
        out["fake_neutral_score"] = X_full["fake_neutral_score"].round(4)
        out["ceiling_desirability_score"] = X_full["ceiling_desirability_score"].round(4)
        return out


def _flatten_valid_cols(valid_cols: Any) -> dict[str, dict[str, Any]]:
    """Flattens sector-nested or flat valid_cols contracts into {var_name: meta_dict}."""
    flat: dict[str, dict[str, Any]] = {}
    if isinstance(valid_cols, dict) and valid_cols:
        is_nested = all(isinstance(v, dict) and "description" not in v for v in valid_cols.values())
        if is_nested:
            for sector, vars_dict in valid_cols.items():
                if isinstance(vars_dict, dict):
                    for var_name, meta in vars_dict.items():
                        entry = dict(meta) if isinstance(meta, dict) else {}
                        entry.setdefault("sector", sector)
                        flat[str(var_name)] = entry
        else:
            for var_name, meta in valid_cols.items():
                flat[str(var_name)] = dict(meta) if isinstance(meta, dict) else {}
    elif isinstance(valid_cols, list):
        for var_name in valid_cols:
            flat[str(var_name)] = {}
    return flat


def run_full_pipeline(
    project_root: Path | None = None,
    n_splits: int = 9,
    random_state: int = 42,
) -> dict[str, Any]:
    """Executes sequential pipeline prioritizing existing files in ./temp."""
    from steps.s0_ingestion_l0_l1 import load_l0_contract
    from steps.s1_0_macrodata_l2 import MACRO_REGION_MAP, load_l2_dictionaries, patch_and_harmonize_eco
    from steps.s1_1_economic_clusters_l3 import assign_balanced_economic_tiers, sync_eco_json_tiers
    from steps.s4_semantic_fe_l8 import run_step4_semantic_fe_l8
    from steps.s5_modeling_and_audit_l9_l10 import run_step5_modeling_and_audit_l9_l10

    root = Path(project_root) if project_root is not None else Path(__file__).resolve().parents[2]
    temp_dir = root / "temp"
    models_dir = root / "persisted" / "models"
    db_path = temp_dir / "ess11.duckdb"
    var_dict_path = temp_dir / "variable_cols.json"
    raw_csv_path = temp_dir / "ESSproject.csv"

    # 1. L0: prioriza valid_cols.json y blacklist.json en ./temp
    l0 = load_l0_contract(temp_dir)
    flat_valid = _flatten_valid_cols(l0["valid_cols"])
    blacklist = l0["blacklist"]

    blocked_names = (
        {str(k).lower() for k in blacklist.keys()}
        if isinstance(blacklist, dict)
        else {str(x).lower() for x in blacklist}
    )

    required_cols = list(
        dict.fromkeys(
            ["cntry", "essround", "idno", "anweight", "lrscale", "happy", "ecogroupfc"]
            + list(X_COMP_CORE)
            + list(X_TRIV_CORE)
            + list(Z_SYS_DEFAULT_COLS)
        )
    )

    con = duckdb.connect(str(db_path))
    try:
        df_valid_meta = pd.DataFrame([
            {"var_name": k, "sector": v.get("sector", "General"), "meta_json": json.dumps(v, ensure_ascii=False)}
            for k, v in flat_valid.items()
        ])
        df_black_meta = pd.DataFrame({"var_name": sorted(blocked_names), "excluded_in_layer": "L0"})
        df_l0_manifest = pd.DataFrame([{
            "layer": "L0",
            "source": "temp_json_priority",
            "created_utc": datetime.now(timezone.utc).isoformat(),
            "n_valid_vars": len(df_valid_meta),
            "n_blacklisted_vars": len(df_black_meta),
        }])
        con.register("tmp_l0_valid", df_valid_meta)
        con.execute("CREATE OR REPLACE TABLE l0_valid_cols AS SELECT * FROM tmp_l0_valid")
        con.unregister("tmp_l0_valid")
        con.register("tmp_l0_black", df_black_meta)
        con.execute("CREATE OR REPLACE TABLE l0_blacklist AS SELECT * FROM tmp_l0_black")
        con.unregister("tmp_l0_black")
        con.register("tmp_l0_man", df_l0_manifest)
        con.execute("CREATE OR REPLACE TABLE l0_manifest AS SELECT * FROM tmp_l0_man")
        con.unregister("tmp_l0_man")

        # 2. L1: ingesta secuencial desde ./temp/ESSproject.csv filtrando essround == 11
        tables = {r[0] for r in con.execute("SHOW TABLES").fetchall()}
        if "l1_ess11_clean" not in tables:
            if not raw_csv_path.exists():
                raise FileNotFoundError(f"Missing raw CSV in ./temp: {raw_csv_path}")
            safe_csv = str(raw_csv_path).replace("'", "''")
            desc_df = con.execute(f"DESCRIBE SELECT * FROM read_csv_auto('{safe_csv}', sample_size=2000)").df()
            phys_cols = list(desc_df["column_name"]) if "column_name" in desc_df.columns else []
            phys_map = {c.lower(): c for c in phys_cols}

            select_exprs: list[str] = []
            emitted_lower: set[str] = set()

            for var_name, meta in flat_valid.items():
                v_low = var_name.lower()
                if v_low in emitted_lower:
                    continue
                if v_low in blocked_names and v_low not in {r.lower() for r in required_cols}:
                    continue
                coal_candidates = [c for c in meta.get("coalesce_from", []) if str(c).lower() in phys_map]
                if len(coal_candidates) >= 2:
                    coal_sql = ", ".join(f'TRY_CAST("{phys_map[str(c).lower()]}" AS DOUBLE)' for c in coal_candidates)
                    select_exprs.append(f'COALESCE({coal_sql}) AS "{var_name}"')
                    emitted_lower.add(v_low)
                elif v_low in phys_map:
                    orig = phys_map[v_low]
                    select_exprs.append(f'"{orig}" AS "{var_name}"' if orig != var_name else f'"{orig}"')
                    emitted_lower.add(v_low)

            for req in required_cols:
                r_low = req.lower()
                if r_low not in emitted_lower and r_low in phys_map:
                    orig = phys_map[r_low]
                    select_exprs.append(f'"{orig}" AS "{req}"' if orig != req else f'"{orig}"')
                    emitted_lower.add(r_low)

            proj_sql = ", ".join(select_exprs) if select_exprs else "*"
            where_sql = ' WHERE TRY_CAST("essround" AS INTEGER) = 11' if "essround" in phys_map else ""
            con.execute(
                f"CREATE OR REPLACE TABLE l1_ess11_clean AS "
                f"SELECT {proj_sql} FROM read_csv_auto('{safe_csv}', ignore_errors=true){where_sql}"
            )

        # 3. L2 -> L3: prioriza region.json y eco.json en ./temp si existen
        l2_dicts = load_l2_dictionaries(temp_dir)
        reg_dict = dict(l2_dicts["region"])
        eco_dict = dict(l2_dicts["eco"])
        cntries = [
            r[0]
            for r in con.execute(
                "SELECT DISTINCT UPPER(TRIM(CAST(cntry AS VARCHAR))) FROM l1_ess11_clean WHERE cntry IS NOT NULL ORDER BY 1"
            ).fetchall()
        ]
        eco_rows = []
        for idx, iso2 in enumerate(cntries):
            default_name, default_reg, default_mfc = MACRO_REGION_MAP.get(iso2, (iso2, "western", 1))
            r_meta = reg_dict.get(iso2, {})
            e_meta = eco_dict.get(iso2, {})
            mfc = int(r_meta.get("macro_region_fc", default_mfc))
            cnt_fc = int(r_meta.get("cnt_fc", mfc * 100 + idx))
            mreg = str(r_meta.get("macro_region", default_reg))
            cname = str(r_meta.get("country_name", e_meta.get("country_name", default_name)))
            reg_dict[iso2] = {
                "country_name": cname,
                "macro_region": mreg,
                "macro_region_fc": mfc,
                "cnt_fc": cnt_fc,
            }
            eco_rows.append({
                "cntry": iso2,
                "country_name": cname,
                "macro_region": mreg,
                "macro_region_fc": mfc,
                "cnt_fc": cnt_fc,
                "gdcapita": e_meta.get("gdcapita", 100.0),
                "ginicoef": e_meta.get("ginicoef", 30.0),
                "govdebt_annual": e_meta.get("govdebt_annual", 60.0),
                "inflation": e_meta.get("inflation", 3.0),
                "unemploy_annual": e_meta.get("unemploy_annual", 6.0),
            })

        df_eco = patch_and_harmonize_eco(pd.DataFrame(eco_rows))
        df_l3_macro = assign_balanced_economic_tiers(df_eco)
        (temp_dir / "region.json").write_text(json.dumps(reg_dict, indent=2, ensure_ascii=False), encoding="utf-8")
        eco_out = df_l3_macro.set_index("cntry").to_dict(orient="index")
        (temp_dir / "eco.json").write_text(json.dumps(eco_out, indent=2, ensure_ascii=False), encoding="utf-8")
        sync_eco_json_tiers(temp_dir / "eco.json", df_l3_macro)

        con.register("tmp_l3_macro", df_l3_macro)
        con.execute("CREATE OR REPLACE TABLE l3_macro_economics AS SELECT * FROM tmp_l3_macro")
        con.unregister("tmp_l3_macro")

        # 4. L3 -> L7: materializa tablas base si aun no existen en ess11.duckdb
        tables = {r[0] for r in con.execute("SHOW TABLES").fetchall()}
        if "l3_ess11_enriched" not in tables:
            con.execute(
                "CREATE OR REPLACE TABLE l3_ess11_enriched AS "
                "SELECT l1.*, m.macro_region, m.macro_region_fc, m.cnt_fc, m.ecogroup, m.ecogroupfc "
                "FROM l1_ess11_clean l1 "
                "LEFT JOIN l3_macro_economics m ON UPPER(TRIM(CAST(l1.cntry AS VARCHAR))) = m.cntry"
            )
        if "l5_ess11_locked" not in tables:
            con.execute("CREATE OR REPLACE TABLE l5_ess11_locked AS SELECT * FROM l3_ess11_enriched")
        if "l7_ess11_audited" not in tables:
            con.execute("CREATE OR REPLACE TABLE l7_ess11_audited AS SELECT * FROM l5_ess11_locked")
    finally:
        con.close()

    # 5. L8 -> L10: ejecuta secuencialmente Step 4 y Step 5
    res_l8 = run_step4_semantic_fe_l8(
        db_path=db_path,
        models_dir=models_dir,
        var_dict_path=var_dict_path,
        n_splits=n_splits,
        random_state=random_state,
    )
    res_l9_l10 = run_step5_modeling_and_audit_l9_l10(
        db_path=db_path,
        models_dir=models_dir,
        var_dict_path=var_dict_path,
        random_state=random_state,
    )
    return {"status": "ok", "l8": res_l8, "l9_l10": res_l9_l10}


def _rel_display(path: Path, root: Path) -> str:
    try:
        return path.resolve().relative_to(root.resolve()).as_posix()
    except ValueError:
        return path.as_posix()


def _sanitize_report_paths(payload: Any, root: Path) -> Any:
    """Recursively converts any OS-specific absolute paths inside reports to repo-relative POSIX paths."""
    if isinstance(payload, dict):
        return {k: _sanitize_report_paths(v, root) for k, v in payload.items()}
    if isinstance(payload, list):
        return [_sanitize_report_paths(v, root) for v in payload]
    if isinstance(payload, Path):
        return _rel_display(payload, root)
    if isinstance(payload, str):
        root_prefix = root.resolve().as_posix()
        norm_val = payload.replace("\\", "/")
        if norm_val == root_prefix:
            return "."
        if norm_val.startswith(root_prefix + "/"):
            return norm_val[len(root_prefix) + 1 :]
    return payload


def _ensure_staging_file(temp_dir: Path, filename: str, root: Path, base_url: str = DEFAULT_STAGING_HF_BASE) -> Path:
    dest = temp_dir / filename
    if dest.exists() and dest.stat().st_size > 0:
        print(f"[SKIP] Cached in {_rel_display(temp_dir, root)}/: {filename} ({dest.stat().st_size / (1024**2):.2f} MB)")
        return dest

    tmp_part = dest.with_suffix(dest.suffix + ".part")
    url = f"{base_url}/{filename}"
    print(f"[DL] Downloading {filename} ...")
    req = urllib.request.Request(url, headers={"User-Agent": "ESS11-Wrapper/1.0"})
    with urllib.request.urlopen(req, timeout=180) as resp, open(tmp_part, "wb") as out:
        while chunk := resp.read(1024 * 1024):
            out.write(chunk)
    tmp_part.replace(dest)
    print(f"[OK] Saved {_rel_display(dest, root)} ({dest.stat().st_size / (1024**2):.2f} MB)")
    return dest


def run_end_to_end_build(
    cleanup_raw_csv: bool = True,
    n_splits: int = 9,
    random_state: int = 42,
) -> dict[str, Any]:
    """
    Zero-argument, OS-agnostic MLOps orchestrator anchored via src/paths.py:
      1) Calls paths.setup_workspace() to anchor CWD at repository ROOT_DIR.
      2) Downloads missing staging inputs into ./temp/ from Hugging Face.
      3) Executes sequential pipeline L0 -> L10 (run_full_pipeline).
      4) Verifies ./temp/ess11.duckdb and ./persisted/models/l10_unified_production_bundle.joblib.
      5) Removes heavy raw CSV & temporary staging artifacts on exit.
    """
    src_dir = Path(__file__).resolve().parents[1]
    if str(src_dir) not in sys.path:
        sys.path.insert(0, str(src_dir))

    from paths import setup_workspace

    ws = setup_workspace(create_missing=True)
    root = ws["ROOT"]
    temp_dir = ws["TABLES"]
    models_dir = ws["PROCESSED_MODELS"]

    try:
        for fname in STAGING_ASSETS:
            _ensure_staging_file(temp_dir, fname, root=root)

        print("[RUN] Executing run_full_pipeline() ...")
        raw_report = run_full_pipeline(project_root=root, n_splits=n_splits, random_state=random_state)
        report = _sanitize_report_paths(raw_report, root)

        db_path = temp_dir / "ess11.duckdb"
        l10_path = models_dir / "l10_unified_production_bundle.joblib"
        if not db_path.exists() or db_path.stat().st_size == 0:
            raise RuntimeError(f"Cooked DuckDB missing or empty: {_rel_display(db_path, root)}")
        if not l10_path.exists() or l10_path.stat().st_size == 0:
            raise RuntimeError(f"L10 production bundle missing or empty: {_rel_display(l10_path, root)}")

        with duckdb.connect(str(db_path), read_only=True) as con:
            tables = sorted(r[0] for r in con.execute("SHOW TABLES").fetchall())

        bundle = joblib.load(l10_path)
        report["artifacts_check"] = {
            "duckdb_path": _rel_display(db_path, root),
            "duckdb_tables_count": len(tables),
            "duckdb_tables": tables,
            "l10_bundle_path": _rel_display(l10_path, root),
            "l10_bundle_keys": list(bundle.keys()),
        }
        return report
    finally:
        if cleanup_raw_csv:
            print("[CLEANUP] Removing raw CSV & temporary staging files ...")
            for target_name in RAW_CLEANUP_TARGETS:
                target_path = temp_dir / target_name
                if target_path.exists():
                    target_path.unlink()
                    print(f"  - Removed {_rel_display(target_path, root)}")


if __name__ == "__main__":
    result = run_end_to_end_build()
    print(json.dumps(result, indent=2, ensure_ascii=False))