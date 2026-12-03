import numpy as np
import pandas as pd
from scipy.special import expit
from sklearn.base import BaseEstimator, ClassifierMixin, TransformerMixin
from sklearn.model_selection import GroupKFold
from sklearn.neighbors import NearestNeighbors
from sklearn.preprocessing import RobustScaler
from sklearn.svm import SVC

NON_RESPONSE_CODES = {
    7, 8, 9, 77, 88, 99, 777, 888, 999,
    7777, 8888, 9999, 77777, 88888, 99999, 7777777, 8888888, 9999999,
}
ROUTE66_CODES = {6, 66, 666, 6666}

COMP_THEORETICAL_BOUNDS = {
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

ARCHETYPE_CENTROIDS = np.array([
    [0.80, 0.80, 0.75, 0.75,  1.00, 1.00, 0.85, 0.25,  0.80, 0.35, 0.35],
    [0.75, 0.75, 0.70, 0.70,  1.00, 0.00, 0.35, 0.00,  0.80, 0.65, 0.65],
    [0.20, 0.20, 0.20, 0.20,  0.00, 0.00, 0.15, 0.00,  0.40, 0.50, 0.50],
    [0.20, 0.20, 0.20, 0.20,  0.00, 1.00, 0.85, 1.00,  0.20, 0.15, 0.15],
], dtype=np.float64)


class FoldSafeHotDeckImputer(BaseEstimator, TransformerMixin):
    def __init__(self, random_state: int = 42):
        self.random_state = random_state

    def transform(self, X: pd.DataFrame, strata: np.ndarray) -> pd.DataFrame:
        X_num = X[self.feature_names_].apply(pd.to_numeric, errors="coerce").to_numpy(dtype=np.float64)
        na_mask = np.isnan(X_num)
        row_has_na = na_mask.any(axis=1)
        X_out = X_num.copy()

        if row_has_na.any():
            rng = np.random.default_rng(self.random_state)
            for st in np.unique(strata[row_has_na]):
                idx_rows = np.where((strata == st) & row_has_na)[0]
                st_key = st if st in self.donors_by_stratum_ else next(iter(self.donors_by_stratum_))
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

        X_out = np.clip(X_out, self.col_mins_, self.col_maxs_)
        return pd.DataFrame(X_out, columns=self.feature_names_, index=X.index)


class ArchetypeSystemicSVC:
    def __init__(self, zs_cols: list[str], anomaly_thr: float = 0.55, max_fit: int = 8000, random_state: int = 42):
        self.zs_cols = zs_cols
        self.anomaly_thr = anomaly_thr
        self.max_fit = max_fit
        self.random_state = random_state

    def _proba_to_df(self, P4: np.ndarray, index: pd.Index) -> pd.DataFrame:
        max_p = P4.max(axis=1)
        is_anom = (max_p < self.anomaly_thr).astype(np.float32)
        p_anom = np.clip((self.anomaly_thr - max_p) / self.anomaly_thr, 0.0, 1.0) * is_anom
        P5 = np.column_stack([P4 * (1.0 - p_anom)[:, None], p_anom]).astype(np.float32)

        eps = 1e-7
        entropy = -np.sum(P5 * np.log(np.clip(P5, eps, 1.0)), axis=1).astype(np.float32)
        pred_cls = np.where(is_anom > 0, 4, np.argmax(P4, axis=1)).astype(np.int32)

        sys_fake_neutral_weight = (
            1.00 * P5[:, 2]
            + 1.20 * P5[:, 3]
            + 0.80 * P5[:, 4]
            - 0.80 * P5[:, 0]
            - 0.50 * P5[:, 1]
        ).astype(np.float32)

        return pd.DataFrame({
            "svc_p0_prosistema_plus": P5[:, 0],
            "svc_p1_prosistema_minus": P5[:, 1],
            "svc_p2_nihilista": P5[:, 2],
            "svc_p3_disruptor": P5[:, 3],
            "svc_p4_anomalo": P5[:, 4],
            "svc_sys_pred": pred_cls,
            "svc_sys_entropy": entropy,
            "sys_fake_neutral_weight": sys_fake_neutral_weight,
        }, index=index)

    def transform_val(self, Z_va_df: pd.DataFrame) -> pd.DataFrame:
        Z = Z_va_df[self.zs_cols].to_numpy(np.float64)
        P4 = self.svc_.predict_proba(Z)
        return self._proba_to_df(P4, Z_va_df.index)


class FoldSafeSemanticProjector(BaseEstimator, TransformerMixin):
    def __init__(self, domain_cols: dict[str, list[str]]):
        self.domain_cols = domain_cols

    def transform_blocks(self, X_core: pd.DataFrame, svc_df: pd.DataFrame) -> tuple[pd.DataFrame, pd.DataFrame]:
        U_comp = pd.DataFrame(index=X_core.index)
        mid_hits, ceil_hits = [], []
        for col in X_COMP_CORE:
            lo, hi, mid = COMP_THEORETICAL_BOUNDS[col]
            s = X_core[col].to_numpy(np.float64)
            U_comp[col] = np.clip((s - lo) / (hi - lo), 0.0, 1.0)
            mid_hits.append(np.isclose(s, mid, atol=0.5).astype(np.float32))
            ceil_hits.append((s >= self.comp_q75_[col]).astype(np.float32))

        comp_mid_rate = np.mean(np.column_stack(mid_hits), axis=1).astype(np.float32)
        comp_ceil_rate = np.mean(np.column_stack(ceil_hits), axis=1).astype(np.float32)

        e4 = pd.DataFrame(index=X_core.index)
        for dom in ("immig", "inst", "redis"):
            cols = self.domain_cols[dom]
            sub = U_comp[cols].to_numpy(np.float64)
            e4[f"{dom}_std_gr"] = np.std(sub, axis=1).astype(np.float32)
            e4[f"{dom}_range_gr"] = (np.max(sub, axis=1) - np.min(sub, axis=1)).astype(np.float32)

        sys_risk_prob = expit(2.0 * svc_df["sys_fake_neutral_weight"].to_numpy(np.float32))
        e4["comp_mid_rate"] = comp_mid_rate
        e4["comp_ceil_rate"] = comp_ceil_rate
        e4["fake_neutral_score"] = (comp_mid_rate * sys_risk_prob).astype(np.float32)

        triv_strain = (
            (X_core["crmvct"] == 1).astype(np.float32)
            + (X_core["aesfdrk"] >= 3).astype(np.float32)
        ) / 2.0
        p_prosistema_plus = svc_df["svc_p0_prosistema_plus"].to_numpy(np.float32)
        e4["ceiling_desirability_score"] = (comp_ceil_rate * p_prosistema_plus * (0.35 + 0.65 * triv_strain)).astype(np.float32)

        triv_z = (X_core[X_TRIV_CORE].to_numpy(np.float64) - self.triv_mu_) / self.triv_sd_
        triv_z_mean = np.mean(triv_z, axis=1).astype(np.float32)
        e4["comp_vs_triv_divergence"] = (comp_mid_rate - np.tanh(np.abs(triv_z_mean))).astype(np.float32)

        e5 = pd.DataFrame(index=X_core.index)
        for dom in ("immig", "inst", "redis"):
            cols = self.domain_cols[dom]
            e5[f"{dom}_mean"] = U_comp[cols].mean(axis=1).astype(np.float32)

        return e4, e5


class ESS11IdeologySystemicPipeline(BaseEstimator, ClassifierMixin):
    def __init__(self, l8_bundle: dict, l9_bundle: dict, feature_dictionaries: dict):
        self.l8_bundle = l8_bundle
        self.l9_bundle = l9_bundle
        self.feature_dictionaries = feature_dictionaries

    def _preprocess_to_features(self, df_raw: pd.DataFrame) -> pd.DataFrame:
        z_sys_cols = self.l8_bundle["z_sys_cols"]
        z_sys_spec = self.l8_bundle["z_sys_spec"]
        x_base_core = self.l8_bundle["x_base_core"]
        ref_imputer = self.l8_bundle["ref_imputer"]
        ref_svc = self.l8_bundle["ref_svc"]
        ref_projector = self.l8_bundle["ref_projector"]

        df = df_raw.copy()
        pool_cols = x_base_core + z_sys_cols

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
            if spec["kind"] == "binary_yes1":
                vals = np.where(s.isna(), np.nan, np.where(s == 1, 1.0, 0.0))
            else:
                lo, hi = spec["min"], spec["max"]
                vals = np.clip((s - lo) / (hi - lo), 0.0, 1.0)
                if spec.get("invert", False):
                    vals = 1.0 - vals
            Z_oriented[f"zs_{col}"] = vals.astype(np.float64)
        zs_cols = list(Z_oriented.columns)

        X_pool_raw = pd.concat([df[x_base_core], Z_oriented], axis=1)
        X_core_raw = df[x_base_core]
        scale0_10 = ["stfgov", "imbgeco", "imwbcnt", "trstprt"]
        route_cols = [f"{c}_route66" for c in pool_cols if f"{c}_route66" in df.columns]

        e3 = pd.DataFrame(index=df.index)
        e3["na_total_in"] = X_pool_raw.isna().sum(axis=1).astype(np.float32)
        e3["na_ratio_in"] = (e3["na_total_in"] / len(pool_cols)).astype(np.float32)
        mid5_0_10 = (X_core_raw[scale0_10] == 5).sum(axis=1)
        ext_0_10 = ((X_core_raw[scale0_10] == 0) | (X_core_raw[scale0_10] == 10)).sum(axis=1)
        e3["mid5_0_10_in"] = mid5_0_10.astype(np.float32)
        e3["ext_0_10_in"] = ext_0_10.astype(np.float32)
        e3["mid_vs_ext_ratio_in"] = ((mid5_0_10 + 0.5) / (ext_0_10 + 0.5)).astype(np.float32)
        e3["struct_route66_count"] = (
            df[route_cols].apply(pd.to_numeric, errors="coerce").fillna(0).gt(0).sum(axis=1).astype(np.float32)
            if route_cols else np.float32(0.0)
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
        return self.l9_bundle["model"].predict_proba(X_full[self.l9_bundle["pruned_features"]])

    def predict(self, df_raw: pd.DataFrame) -> np.ndarray:
        return np.argmax(self.predict_proba(df_raw), axis=1).astype(np.int32)

    def predict_with_audit(self, df_raw: pd.DataFrame) -> pd.DataFrame:
        X_full = self._preprocess_to_features(df_raw)
        proba = self.l9_bundle["model"].predict_proba(X_full[self.l9_bundle["pruned_features"]])
        band_pred = np.argmax(proba, axis=1).astype(np.int32)
        band_labels = self.l9_bundle["band_labels"]
        sys_names = self.l8_bundle["sys_names"]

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
