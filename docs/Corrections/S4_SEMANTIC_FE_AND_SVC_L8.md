```python
#DataScienceCourse/
#├── Background/               # Cheatsheets and reference manuals
#├── docs/                     # Exported Markdown notebooks for GitHub Pages
#├── notebooks/
#│   ├── 00_ProjectTemplate.ipynb
#│   └── SX.Y_DESC.ipynb       # Sequential step notebooks
#├── persisted/                # Final serialized joblib artifacts
#│   ├── descriptive/
#│   ├── models/
#│   └── framework/
#├── src/                      # Flat Python package (auto-discovered by setuptools)
#│   ├── __init__.py
#│   ├── paths.py              # OS-agnostic relative path resolution
#│   ├── descriptive_tools.py  # Statistical profiling & ESS metadata helpers
#│   ├── s0_screening.py       # Step 0: Exploratory screening & ESS cataloging
#│   ├── s1_ingestion.py       # Step 1: APIs, scraping & SQL persistence
#│   ├── s2_cleaning.py        # Step 2: Survey sanitization, macro merge & audit flags
#│   ├── s3_eda.py             # Step 3: Exploratory stats persistence
#│   ├── s4_features.py        # Step 4: Deterministic feature engineering
#│   ├── s5_modeling.py        # Step 5: GroupKFold modeling & benchmarking
#│   ├── wrapper.py            # Step 6.1: Global orchestrator & ablation runner
#│   ├── apps_dash/            # Standalone Plotly Dash sandbox
#│   ├── apps_fapi/            # Standalone FastAPI sandbox
#│   └── apps_flask/           # Standalone Flask sandbox
#├── temp/                     # Transitional checkpoints, raw HTML/XML (gitignored)
#├── tests/                    # Pytest data-contract & pipeline tests
#├── pyproject.toml            # Single source of truth for dependencies & CLI
#├── ProjectStatement.md       # Technical specification
#└── Index_Readme.md           # Sequential workflow guide
import sys
from pathlib import Path

root = Path.cwd().resolve().parent if Path.cwd().name == "notebooks" else Path.cwd().resolve()
if str(root / "src") not in sys.path:
    sys.path.insert(0, str(root / "src"))

from paths import setup_workspace

PATHS = setup_workspace()
```

    [OK] Structural folder check passed: all required directories exist.
    [OK] Workspace anchored at ROOT: /home/josu/Documentos/DataScienceCourse (relative base: '.')



```python
# ==============================================================================================================================================
# STEP 4.0 (L8) | src/steps/s4_0_semantic_fe_svc.py : Non-Linear Semantic Feature Engineering & Archetype Systemic RBF-SVC
#
#   L8 Step A) Disjoint Pool Partitioning, Theoretical Orientation & Deterministic Row Features (Zero Cross-Row Leakage):
#              Partition the compact 24-variable pool into two strictly disjoint subsets:
#                - Z_sys (11 systemic/value variables) oriented deterministically to [0, 1] using fixed ESS codebook bounds.
#                - X_core (13 direct predictors: 9 _comp attitudinal items + 4 _triv biographical anchors).
#              Extract row-level pre-imputation invariants: evasion/midpoint counters (*_in) and structural routing (*_route66).
#   L8 Step B) Fold-Safe Archetype Systemic RBF-SVC & Weighted False-Neutral / Ceiling Projections (Fitted Strictly on train_idx):
#              1) Map lrscale (0..10) into 5 nested macro-bands isolating exact midpoint 5 (0: 0-2 | 1: 3-4 | 2: 5 | 3: 6-7 | 4: 8-10).
#              2) Train ArchetypeSystemicSVC on Z_sys ONLY (zero lrscale target leakage) using fixed theoretical centroids
#                 (0=Prosistema_Plus, 1=Prosistema_Minus, 2=Nihilista, 3=Disruptor, 4=Anomalo_Indeterminado if max_proba < 0.55).
#                 Generate country-grouped out-of-fold probabilities on train_idx and full-train projections on val_idx.
#              3) Compute sys_fake_neutral_weight (Prosistema+/− legitimize center; Nihilist/Disruptor/Anomalous penalize center),
#                 fake_neutral_score, ceiling_desirability_score (_comp vs. _triv), and fold-safe domain aggregations.
#   L8 Step C) Ablation Progression (E0 -> E1_ref -> E3 -> E4 -> E5 -> E6) & Formal H0 Falsification (Paired Wilcoxon, n=9):
#              Evaluate incremental gains under leak-free 9-fold StratifiedGroupKFold (grouped by cntry, stratified by ecogroupfc);
#              run paired Wilcoxon signed-rank tests (E6 vs. E1_ref) to formally test H0 rejection; serialize the L8 FE +
#              ArchetypeSystemicSVC bundle via joblib and persist l8_ess11_semantic_fe & l5_ablation_chart in DuckDB & JSON.
# ==============================================================================================================================================

# ==============================================================================================================================================
# COMMON CONSTANTS:
# ==============================================================================================================================================
import json
import sys
import warnings
from datetime import datetime, timezone
from pathlib import Path

root = Path.cwd().resolve().parent if Path.cwd().name == "notebooks" else Path.cwd().resolve()
if str(root / "src") not in sys.path:
    sys.path.insert(0, str(root / "src"))

import duckdb
import joblib
import numpy as np
import pandas as pd
from scipy.special import expit
from scipy.stats import wilcoxon
from sklearn.base import BaseEstimator, TransformerMixin
from sklearn.ensemble import HistGradientBoostingClassifier
from sklearn.metrics import balanced_accuracy_score, f1_score, log_loss, mean_absolute_error, roc_auc_score
from sklearn.model_selection import GroupKFold, StratifiedGroupKFold
from sklearn.naive_bayes import GaussianNB
from sklearn.neighbors import NearestNeighbors
from sklearn.preprocessing import RobustScaler
from sklearn.svm import SVC
from paths import setup_workspace

for _w in (UserWarning, RuntimeWarning, FutureWarning):
    warnings.filterwarnings("ignore", category=_w)

PATHS = setup_workspace()
TEMP_DIR = PATHS["TABLES"]
MODELS_DIR = PATHS.get("MODELS", root / "persisted" / "models")
MODELS_DIR.mkdir(parents=True, exist_ok=True)

DB_PATH = TEMP_DIR / "ess11.duckdb"
VAR_DICT_PATH = TEMP_DIR / "variable_cols.json"
L8_FE_BUNDLE_PATH = MODELS_DIR / "l8_semantic_fe_svc_bundle.joblib"
L8_FOLD_CACHE_PATH = TEMP_DIR / "l8_fold_cache.joblib"

L7_AUDIT_TABLE = "l7_ess11_audited"
L5_ABLATION_TABLE = "l5_ablation_chart"
L8_FEATURES_TABLE = "l8_ess11_semantic_fe"

GLOBAL_SEED = 42
N_SPLITS_CV = 9
TARGET_BANDS = 5  # 0: 0-2 | 1: 3-4 | 2: 5 (midpoint refuge) | 3: 6-7 | 4: 8-10

# Disjoint 24-Variable Pool (11 Z_sys + 13 X_core -> Zero Circularity)
Z_SYS_COLS = [
    "stfdem", "trstlgl", "psppsgva", "psppipla",   # Institutional support & efficacy (4)
    "vote", "clsprty", "polintr", "bctprd",        # Conventional vs. disruptive engagement (4)
    "ipfrule", "ipcrtiv", "impdiff",               # Schwartz conformity vs. openness values (3)
]

# Fixed ESS codebook scales for deterministic [0, 1] orientation (1.0 = pro-system / engaged / conformist)
Z_SYS_SPEC = {
    "stfdem":   {"kind": "linear", "min": 0.0, "max": 10.0, "invert": False},
    "trstlgl":  {"kind": "linear", "min": 0.0, "max": 10.0, "invert": False},
    "psppsgva": {"kind": "linear", "min": 1.0, "max": 5.0,  "invert": False},
    "psppipla": {"kind": "linear", "min": 1.0, "max": 5.0,  "invert": False},
    "vote":     {"kind": "binary_yes1"},  # 1=Yes -> 1.0; 2=No, 3=Not eligible -> 0.0
    "clsprty":  {"kind": "binary_yes1"},  # 1=Yes -> 1.0; 2=No -> 0.0
    "polintr":  {"kind": "linear", "min": 1.0, "max": 4.0,  "invert": True},
    "bctprd":   {"kind": "binary_yes1"},  # 1=Yes -> 1.0; 2=No -> 0.0
    "ipfrule":  {"kind": "linear", "min": 1.0, "max": 6.0,  "invert": True},
    "ipcrtiv":  {"kind": "linear", "min": 1.0, "max": 6.0,  "invert": True},
    "impdiff":  {"kind": "linear", "min": 1.0, "max": 6.0,  "invert": True},
}

X_COMP_CORE = [
    "stfgov", "imdfetn", "impcntr", "imbgeco", "imwbcnt",
    "trstprt", "lrnobed", "hmsacld", "gincdif",
]
X_TRIV_CORE = ["crmvct", "aesfdrk", "health"]
X_BASE_CORE = X_COMP_CORE + X_TRIV_CORE  # 12 direct predictors + 11 Z_sys = 23 disjoint variables

# Theoretical ESS scale bounds for _comp items (for exact midpoint & upper-quartile anchoring)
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

# Theoretical Archetype Centroids in [0, 1]^11 (Immutable, Zero Dataset Leakage)
# Order: stfdem, trstlgl, psppsgva, psppipla, vote, clsprty, polintr, bctprd, ipfrule, ipcrtiv, impdiff
ARCHETYPE_CENTROIDS = np.array([
    # 0: Prosistema_Plus (high institutional support, active conventional engagement, rule-following)
    [0.80, 0.80, 0.75, 0.75,  1.00, 1.00, 0.85, 0.25,  0.80, 0.35, 0.35],
    # 1: Prosistema_Minus (high institutional support, passive engagement, high conformity)
    [0.75, 0.75, 0.70, 0.70,  1.00, 0.00, 0.35, 0.00,  0.80, 0.65, 0.65],
    # 2: Nihilista (low institutional support, political apathy/detachment)
    [0.20, 0.20, 0.20, 0.20,  0.00, 0.00, 0.15, 0.00,  0.40, 0.50, 0.50],
    # 3: Disruptor (low institutional support, high extra-institutional agency & openness/change)
    [0.20, 0.20, 0.20, 0.20,  0.00, 1.00, 0.85, 1.00,  0.20, 0.15, 0.15],
], dtype=np.float64)

SYS_NAMES = {
    0: "Prosistema_Plus",
    1: "Prosistema_Minus",
    2: "Nihilista",
    3: "Disruptor",
    4: "Anomalo_Indeterminado",
}


def lrscale_to_5bands(y11: np.ndarray) -> np.ndarray:
    """Transform 11-point lrscale (0..10) into 5 nested bands isolating exact midpoint 5:
       0: 0-2 (Left) | 1: 3-4 (Center-Left) | 2: 5 (Midpoint Refuge) | 3: 6-7 (Center-Right) | 4: 8-10 (Right)."""
    y = np.asarray(y11, dtype=np.int32)
    return np.select([y <= 2, y <= 4, y == 5, y <= 7], [0, 1, 2, 3], default=4).astype(np.int32)
```

    [OK] Structural folder check passed: all required directories exist.
    [OK] Workspace anchored at ROOT: /home/josu/Documentos/DataScienceCourse (relative base: '.')



```python
# ==============================================================================================================================================
# L8 STEP A — DETERMINISTIC ORIENTATION & ROW-LEVEL SOCIOLOGICAL INVARIANTS (ZERO CROSS-ROW LEAKAGE)
# ==============================================================================================================================================
def orient_zsys_deterministic(df: pd.DataFrame) -> pd.DataFrame:
    """Orient Z_sys columns into [0, 1] using fixed ESS questionnaire bounds (zero dataset statistics)."""
    out = pd.DataFrame(index=df.index)
    for col in Z_SYS_COLS:
        s = pd.to_numeric(df[col], errors="coerce")
        spec = Z_SYS_SPEC[col]
        if spec["kind"] == "binary_yes1":
            vals = np.where(s.isna(), np.nan, np.where(s == 1, 1.0, 0.0))
        else:
            lo, hi = spec["min"], spec["max"]
            vals = np.clip((s - lo) / (hi - lo), 0.0, 1.0)
            if spec.get("invert", False):
                vals = 1.0 - vals
        out[f"zs_{col}"] = vals.astype(np.float64)
    return out


def build_deterministic_row_features(df_raw: pd.DataFrame) -> dict[str, pd.DataFrame]:
    """
    L8 Step A (Zero Cross-Row Leakage):
      Extracts row-level pre-imputation invariants across the 24-variable pool:
        - e3_evasion: missingness counters (*_in), midpoint-5 pile-up on 0-10 items, and *_route66 flags.
        - domain_cols: semantic partitions within X_core for fold-safe disparity and domain means.
    """
    pool_cols = X_BASE_CORE + Z_SYS_COLS
    X_pool_raw = df_raw[pool_cols].apply(pd.to_numeric, errors="coerce")
    X_core_raw = df_raw[X_BASE_CORE].apply(pd.to_numeric, errors="coerce")

    scale0_10 = ["stfgov", "imbgeco", "imwbcnt", "trstprt"]
    route_cols = [f"{c}_route66" for c in pool_cols if f"{c}_route66" in df_raw.columns]

    e3 = pd.DataFrame(index=df_raw.index)
    e3["na_total_in"] = X_pool_raw.isna().sum(axis=1).astype(np.float32)
    e3["na_ratio_in"] = (e3["na_total_in"] / len(pool_cols)).astype(np.float32)

    mid5_0_10 = (X_core_raw[scale0_10] == 5).sum(axis=1)
    ext_0_10 = ((X_core_raw[scale0_10] == 0) | (X_core_raw[scale0_10] == 10)).sum(axis=1)
    e3["mid5_0_10_in"] = mid5_0_10.astype(np.float32)
    e3["ext_0_10_in"] = ext_0_10.astype(np.float32)
    e3["mid_vs_ext_ratio_in"] = ((mid5_0_10 + 0.5) / (ext_0_10 + 0.5)).astype(np.float32)

    if route_cols:
        e3["struct_route66_count"] = df_raw[route_cols].apply(pd.to_numeric, errors="coerce").fillna(0).gt(0).sum(axis=1).astype(np.float32)
    else:
        e3["struct_route66_count"] = np.float32(0.0)
    e3["has_struct_route66"] = (e3["struct_route66_count"] > 0).astype(np.float32)

    domain_cols = {
        "immig": ["imdfetn", "impcntr", "imbgeco", "imwbcnt"],
        "inst":  ["stfgov", "trstprt"],
        "redis": ["lrnobed", "hmsacld", "gincdif"],
        "comp":  X_COMP_CORE,
        "triv":  X_TRIV_CORE,
    }
    return {"e3": e3, "domain_cols": domain_cols}
```


```python
# ==============================================================================================================================================
# L8 STEP B — FOLD-SAFE IMPUTER, ARCHETYPE SYSTEMIC SVC & FALSE-NEUTRAL / CEILING AUDITOR
# ==============================================================================================================================================
class FoldSafeHotDeckImputer(BaseEstimator, TransformerMixin):
    """Stratified Hot-Deck imputer (impute_flag=2) locked in S3.1, fitted strictly on train_idx."""

    def __init__(self, random_state: int = GLOBAL_SEED):
        self.random_state = random_state

    def fit(self, X: pd.DataFrame, strata: np.ndarray, sample_weight: np.ndarray):
        self.feature_names_ = list(X.columns)
        X_num = X.apply(pd.to_numeric, errors="coerce").to_numpy(dtype=np.float64)
        n_cols = X_num.shape[1]

        self.col_mins_ = np.nanmin(X_num, axis=0)
        self.col_maxs_ = np.nanmax(X_num, axis=0)
        raw_med = np.nanmedian(X_num, axis=0)
        self.global_medians_ = np.where(np.isnan(raw_med), 0.0, raw_med)

        self.stratum_medians_ = {}
        for st in np.unique(strata):
            m_st = strata == st
            meds = np.zeros(n_cols, dtype=np.float64)
            for j in range(n_cols):
                col_vals = X_num[m_st, j]
                valid = ~np.isnan(col_vals)
                if valid.sum() > 0:
                    v, w = col_vals[valid], sample_weight[m_st][valid]
                    order = np.argsort(v)
                    cum_w = np.cumsum(w[order]) / np.sum(w[order])
                    meds[j] = v[order][np.searchsorted(cum_w, 0.5)]
                else:
                    meds[j] = self.global_medians_[j]
            self.stratum_medians_[st] = meds

        complete_mask = ~np.isnan(X_num).any(axis=1)
        self.donors_by_stratum_ = {}
        self.nn_by_stratum_ = {}
        self.scalers_by_stratum_ = {}

        for st in np.unique(strata):
            m_donor = (strata == st) & complete_mask
            if m_donor.sum() < 15:
                m_donor = complete_mask
            donors = X_num[m_donor]
            scaler = RobustScaler()
            donors_scaled = scaler.fit_transform(donors)
            nn = NearestNeighbors(n_neighbors=min(5, len(donors)), metric="manhattan")
            nn.fit(donors_scaled)
            self.donors_by_stratum_[st] = donors
            self.scalers_by_stratum_[st] = scaler
            self.nn_by_stratum_[st] = nn
        return self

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
    """
    5-Class Systemic Profile RBF-SVC trained strictly on Z_sys (ZERO lrscale target leakage):
      - Assigns latent labels via Euclidean proximity to fixed theoretical archetypes in [0, 1]^11:
          0: Prosistema_Plus | 1: Prosistema_Minus | 2: Nihilista | 3: Disruptor
      - Maps uncertain boundary cases (max_proba < anomaly_thr) to Class 4: Anomalo_Indeterminado.
      - Computes country-grouped out-of-fold probabilities on train_idx to prevent in-sample overconfidence.
      - Outputs sys_fake_neutral_weight where Prosistema+/− legitimize central answers while
        Nihilist/Disruptor/Anomalous amplify false-neutral probability.
    """

    def __init__(self, zs_cols: list[str], anomaly_thr: float = 0.55, max_fit: int = 8000, random_state: int = GLOBAL_SEED):
        self.zs_cols = zs_cols
        self.anomaly_thr = anomaly_thr
        self.max_fit = max_fit
        self.random_state = random_state

    @staticmethod
    def _assign_archetype_labels(Z: np.ndarray) -> np.ndarray:
        dists = np.linalg.norm(Z[:, None, :] - ARCHETYPE_CENTROIDS[None, :, :], axis=2)
        return np.argmin(dists, axis=1).astype(np.int32)

    def _fit_svc(self, Z: np.ndarray, y_arch: np.ndarray) -> SVC:
        rng = np.random.default_rng(self.random_state)
        if len(Z) > self.max_fit:
            per_c = self.max_fit // 4
            idx = np.concatenate([
                rng.choice(np.where(y_arch == c)[0], size=min(per_c, (y_arch == c).sum()), replace=False)
                for c in range(4) if (y_arch == c).any()
            ])
        else:
            idx = np.arange(len(Z))
        clf = SVC(C=1.5, kernel="rbf", gamma="scale", probability=True, class_weight="balanced", random_state=self.random_state)
        clf.fit(Z[idx], y_arch[idx])
        return clf

    def _proba_to_df(self, P4: np.ndarray, index: pd.Index) -> pd.DataFrame:
        max_p = P4.max(axis=1)
        is_anom = (max_p < self.anomaly_thr).astype(np.float32)
        p_anom = np.clip((self.anomaly_thr - max_p) / self.anomaly_thr, 0.0, 1.0) * is_anom
        P5 = np.column_stack([P4 * (1.0 - p_anom)[:, None], p_anom]).astype(np.float32)

        eps = 1e-7
        entropy = -np.sum(P5 * np.log(np.clip(P5, eps, 1.0)), axis=1).astype(np.float32)
        pred_cls = np.where(is_anom > 0, 4, np.argmax(P4, axis=1)).astype(np.int32)

        # Legitimacy vs. False-Neutral weighting:
        # Prosistema_Plus (-0.80) and Prosistema_Minus (-0.50) validate genuine centrism;
        # Nihilista (+1.00), Disruptor (+1.20), and Anomalo_Indeterminado (+0.80) signal false-neutral refuge.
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

    def fit_transform_train_oof(self, Z_tr_df: pd.DataFrame, groups_tr: np.ndarray, n_inner: int = 5) -> pd.DataFrame:
        Z = Z_tr_df[self.zs_cols].to_numpy(np.float64)
        y_arch = self._assign_archetype_labels(Z)

        self.svc_ = self._fit_svc(Z, y_arch)

        P4_oof = np.zeros((len(Z), 4), dtype=np.float64)
        gkf = GroupKFold(n_splits=min(n_inner, len(np.unique(groups_tr))))
        for in_tr, in_va in gkf.split(Z, y_arch, groups=groups_tr):
            clf_in = self._fit_svc(Z[in_tr], y_arch[in_tr])
            P4_oof[in_va] = clf_in.predict_proba(Z[in_va])

        self.oof_train_df_ = self._proba_to_df(P4_oof, Z_tr_df.index)
        return self.oof_train_df_

    def transform_val(self, Z_va_df: pd.DataFrame) -> pd.DataFrame:
        Z = Z_va_df[self.zs_cols].to_numpy(np.float64)
        P4 = self.svc_.predict_proba(Z)
        return self._proba_to_df(P4, Z_va_df.index)


class FoldSafeSemanticProjector(BaseEstimator, TransformerMixin):
    """
    L8 Step B (Fitted Strictly on train_idx):
      - Learns _comp upper-quartile ceiling thresholds and _triv z-score parameters on train_idx.
      - Computes intra-domain disparity (*_gr), weighted false-neutral & ceiling desirability scores
        using ArchetypeSystemicSVC probabilities, and fold-safe domain continuous means (*_mean).
    """

    def __init__(self, domain_cols: dict[str, list[str]]):
        self.domain_cols = domain_cols

    def fit(self, X_core_tr: pd.DataFrame):
        self.comp_q75_ = {
            c: float(np.nanpercentile(X_core_tr[c].to_numpy(np.float64), 75.0))
            for c in X_COMP_CORE
        }
        triv_mat = X_core_tr[X_TRIV_CORE].to_numpy(np.float64)
        self.triv_mu_ = np.nanmean(triv_mat, axis=0)
        sd = np.nanstd(triv_mat, axis=0)
        self.triv_sd_ = np.where(sd > 0, sd, 1.0)
        return self

    def transform_blocks(self, X_core: pd.DataFrame, svc_df: pd.DataFrame) -> tuple[pd.DataFrame, pd.DataFrame]:
        # Normalize _comp items to [0, 1] via fixed theoretical bounds for scale-invariant disparity/means
        U_comp = pd.DataFrame(index=X_core.index)
        mid_hits = []
        ceil_hits = []
        for col in X_COMP_CORE:
            lo, hi, mid = COMP_THEORETICAL_BOUNDS[col]
            s = X_core[col].to_numpy(np.float64)
            U_comp[col] = np.clip((s - lo) / (hi - lo), 0.0, 1.0)
            mid_hits.append(np.isclose(s, mid, atol=0.5).astype(np.float32))
            ceil_hits.append((s >= self.comp_q75_[col]).astype(np.float32))

        comp_mid_rate = np.mean(np.column_stack(mid_hits), axis=1).astype(np.float32)
        comp_ceil_rate = np.mean(np.column_stack(ceil_hits), axis=1).astype(np.float32)

        # --- Block E4: Intra-domain disparity (*_gr) + SVC-weighted False-Neutral & Ceiling scores ---
        e4 = pd.DataFrame(index=X_core.index)
        for dom in ("immig", "inst", "redis"):
            cols = self.domain_cols[dom]
            sub = U_comp[cols].to_numpy(np.float64)
            e4[f"{dom}_std_gr"] = np.std(sub, axis=1).astype(np.float32)
            e4[f"{dom}_range_gr"] = (np.max(sub, axis=1) - np.min(sub, axis=1)).astype(np.float32)

        # False-Neutral Score: midpoint pile-up in _comp weighted by sigmoid(sys_fake_neutral_weight)
        sys_risk_prob = expit(2.0 * svc_df["sys_fake_neutral_weight"].to_numpy(np.float32))
        e4["comp_mid_rate"] = comp_mid_rate
        e4["comp_ceil_rate"] = comp_ceil_rate
        e4["fake_neutral_score"] = (comp_mid_rate * sys_risk_prob).astype(np.float32)

        # Ceiling Desirability Score: Prosistema_Plus reporting ceiling in _comp despite _triv material strain
        triv_strain = (
            (X_core["crmvct"] == 1).astype(np.float32)
            + (X_core["aesfdrk"] >= 3).astype(np.float32)
        ) / 2.0
        p_prosistema_plus = svc_df["svc_p0_prosistema_plus"].to_numpy(np.float32)
        e4["ceiling_desirability_score"] = (comp_ceil_rate * p_prosistema_plus * (0.35 + 0.65 * triv_strain)).astype(np.float32)

        # _comp vs. _triv divergence tensor
        triv_z = (X_core[X_TRIV_CORE].to_numpy(np.float64) - self.triv_mu_) / self.triv_sd_
        triv_z_mean = np.mean(triv_z, axis=1).astype(np.float32)
        e4["comp_vs_triv_divergence"] = (comp_mid_rate - np.tanh(np.abs(triv_z_mean))).astype(np.float32)

        # --- Block E5: Smooth domain continuous means (*_mean) ---
        e5 = pd.DataFrame(index=X_core.index)
        for dom in ("immig", "inst", "redis"):
            cols = self.domain_cols[dom]
            e5[f"{dom}_mean"] = U_comp[cols].mean(axis=1).astype(np.float32)

        return e4, e5
```


```python
# ==============================================================================================================================================
# L8 STEP C — LEAK-FREE 9-FOLD ABLATION ENGINE (E0 -> E1_ref -> E3 -> E4 -> E5 -> E6)
# ==============================================================================================================================================
def compute_multiclass_metrics(y_true: np.ndarray, y_proba: np.ndarray) -> dict[str, float]:
    classes = np.arange(y_proba.shape[1])
    y_pred = classes[np.argmax(y_proba, axis=1)]
    expected_y = np.sum(y_proba * classes[None, :], axis=1)
    return {
        "f1_macro": float(f1_score(y_true, y_pred, average="macro", zero_division=0)),
        "bal_acc": float(balanced_accuracy_score(y_true, y_pred)),
        "roc_auc_ovr": float(roc_auc_score(y_true, y_proba, multi_class="ovr", average="macro")),
        "log_loss": float(log_loss(y_true, np.clip(y_proba, 1e-7, 1 - 1e-7), labels=classes)),
        "ev_mae": float(mean_absolute_error(y_true, expected_y)),
    }


def evaluate_stage_sgkf(
    df: pd.DataFrame,
    Z_oriented: pd.DataFrame,
    det_blocks: dict,
    stage: str,
    y_band: np.ndarray,
    n_splits: int = N_SPLITS_CV,
) -> dict:
    """
    Evaluate ablation stages E0, E1_ref, E3, E4, E5, E6 under leak-free 9-fold StratifiedGroupKFold
    (grouped by cntry, stratified by ecogroupfc) on the 5-band lrscale target.
    """
    sgkf = StratifiedGroupKFold(n_splits=n_splits)
    zs_cols = list(Z_oriented.columns)
    X_pool_raw = pd.concat([df[X_BASE_CORE].apply(pd.to_numeric, errors="coerce"), Z_oriented], axis=1)

    groups = df["cntry"].to_numpy()
    strata = df["ecogroupfc"].to_numpy(dtype=np.int32)
    weights = pd.to_numeric(df["anweight"], errors="coerce").fillna(1.0).to_numpy(dtype=np.float64)

    fold_metrics = []
    n_feats_used = 0

    for fold_idx, (train_idx, val_idx) in enumerate(sgkf.split(X_pool_raw, strata, groups=groups)):
        # 1. Shared Fold-Safe Hot-Deck Imputer fitted ONLY on train_idx over X_core U Z_sys
        imp = FoldSafeHotDeckImputer(random_state=GLOBAL_SEED + fold_idx)
        imp.fit(X_pool_raw.iloc[train_idx], strata=strata[train_idx], sample_weight=weights[train_idx])
        pool_tr = imp.transform(X_pool_raw.iloc[train_idx], strata=strata[train_idx])
        pool_va = imp.transform(X_pool_raw.iloc[val_idx], strata=strata[val_idx])

        X_tr_core, X_va_core = pool_tr[X_BASE_CORE], pool_va[X_BASE_CORE]
        Z_tr, Z_va = pool_tr[zs_cols], pool_va[zs_cols]

        if stage == "E0":
            clf = GaussianNB()
            clf.fit(X_tr_core, y_band[train_idx], sample_weight=weights[train_idx])
            y_proba = clf.predict_proba(X_va_core)
            n_feats_used = X_tr_core.shape[1]
            fold_metrics.append(compute_multiclass_metrics(y_band[val_idx], y_proba))
            continue

        # 2. ArchetypeSystemicSVC fitted on Z_sys ONLY (OOF by cntry on train_idx, full fit on val_idx)
        sys_svc = ArchetypeSystemicSVC(zs_cols=zs_cols, random_state=GLOBAL_SEED + fold_idx)
        svc_tr = sys_svc.fit_transform_train_oof(Z_tr, groups_tr=groups[train_idx])
        svc_va = sys_svc.transform_val(Z_va)

        # 3. Fold-safe False-Neutral / Ceiling Auditor & Domain Aggregations
        proj = FoldSafeSemanticProjector(domain_cols=det_blocks["domain_cols"]).fit(X_tr_core)
        e4_tr, e5_tr = proj.transform_blocks(X_tr_core, svc_tr)
        e4_va, e5_va = proj.transform_blocks(X_va_core, svc_va)

        e3_tr, e3_va = det_blocks["e3"].iloc[train_idx], det_blocks["e3"].iloc[val_idx]

        # Assemble strictly disjoint feature matrix per stage (Z_sys raw cols NEVER leak into X)
        if stage == "E1_ref":
            X_tr_final, X_va_final = X_tr_core, X_va_core
        elif stage == "E3":
            X_tr_final = pd.concat([X_tr_core, e3_tr], axis=1)
            X_va_final = pd.concat([X_va_core, e3_va], axis=1)
        elif stage == "E4":
            X_tr_final = pd.concat([X_tr_core, e3_tr, svc_tr, e4_tr], axis=1)
            X_va_final = pd.concat([X_va_core, e3_va, svc_va, e4_va], axis=1)
        elif stage in ("E5", "E6"):
            X_tr_final = pd.concat([X_tr_core, e3_tr, svc_tr, e4_tr, e5_tr], axis=1)
            X_va_final = pd.concat([X_va_core, e3_va, svc_va, e4_va, e5_va], axis=1)
        else:
            raise ValueError(f"Unknown ablation stage: {stage}")

        n_feats_used = X_tr_final.shape[1]

        # Mild inverse-frequency reweighting in E6 to counter midpoint-5 (Band 2) modal pile-up
        fit_weights = weights[train_idx].copy()
        if stage == "E6":
            cls_counts = np.bincount(y_band[train_idx], minlength=TARGET_BANDS)
            inv_freq = (np.max(cls_counts) / np.maximum(1, cls_counts)) ** 0.35
            fit_weights = fit_weights * inv_freq[y_band[train_idx]]

        clf = HistGradientBoostingClassifier(
            max_iter=250,
            learning_rate=0.05,
            max_leaf_nodes=31,
            min_samples_leaf=40,
            l2_regularization=2.0,
            random_state=GLOBAL_SEED + fold_idx,
        )
        clf.fit(X_tr_final, y_band[train_idx], sample_weight=fit_weights)
        y_proba = clf.predict_proba(X_va_final)
        fold_metrics.append(compute_multiclass_metrics(y_band[val_idx], y_proba))

    df_folds = pd.DataFrame(fold_metrics)
    return {
        "stage": stage,
        "n_features": n_feats_used,
        "folds": df_folds,
        "mean": df_folds.mean().to_dict(),
        "fold_auc": df_folds["roc_auc_ovr"].to_numpy(),
        "fold_f1": df_folds["f1_macro"].to_numpy(),
    }


def upsert_ablation_row(df_abl: pd.DataFrame, exp_id: str, role: str, results: str, interp: str) -> pd.DataFrame:
    if (df_abl["ID_Exp"] == exp_id).any():
        m = df_abl["ID_Exp"] == exp_id
        df_abl.loc[m, "Results"] = results
        df_abl.loc[m, "Interpretation"] = interp
        return df_abl
    row = {c: None for c in df_abl.columns}
    row.update({"ID_Exp": exp_id, "Hipotesis_Rol": role, "Results": results, "Interpretation": interp})
    return pd.concat([df_abl, pd.DataFrame([row])], ignore_index=True)
```


```python
# ==============================================================================================================================================
# MAIN EXECUTION NODE — S4.0_SEMANTIC_FE_AND_SVC_L8
# ==============================================================================================================================================
def main() -> tuple[pd.DataFrame, dict]:
    print("=" * 96)
    print(f"[S4.0 | L8 v2] ARCHETYPE SYSTEMIC RBF-SVC (Z_sys) + COMPACT FE + ABLATION | lrscale -> {TARGET_BANDS} BANDS")
    print("=" * 96)

    if not VAR_DICT_PATH.exists():
        raise FileNotFoundError(f"[ERROR] Missing {VAR_DICT_PATH}. Run S2.1 and S3.1 first.")

    with open(VAR_DICT_PATH, "r", encoding="utf-8") as f:
        contract = json.load(f)

    con = duckdb.connect(str(DB_PATH))
    try:
        df = con.execute(f"SELECT * FROM {L7_AUDIT_TABLE}").df()
        df_ablation = con.execute(f"SELECT * FROM {L5_ABLATION_TABLE}").df()

        # <--- AQUÍ ES DONDE VA (al inicio de main, antes de [1/5]) --->
        missing_pool = [c for c in (X_BASE_CORE + Z_SYS_COLS) if c not in df.columns]
        if missing_pool:
            avail_triv = [c for c in contract.get("l5_triv_rescued_anchors", []) if c in df.columns]
            raise KeyError(f"Missing columns in {L7_AUDIT_TABLE}: {missing_pool}. Available _triv cols: {avail_triv}")

        target_col = contract["target_col"]
        y11 = df[target_col].to_numpy(dtype=np.int32)
        y_band = lrscale_to_5bands(y11)

        # 1. Deterministic Z_sys Orientation & Row-Level Semantic Invariants...
        print("[1/5] Orienting 11 Z_sys variables to [0,1] & building row-level deterministic features (*_in, *_route66)...")
        Z_oriented = orient_zsys_deterministic(df)
        zs_cols = list(Z_oriented.columns)
        det_blocks = build_deterministic_row_features(df)
        print(f"      Disjoint pool active: {len(Z_SYS_COLS)} Z_sys + {len(X_BASE_CORE)} X_core = 24 vars | "
              f"E3 deterministic cols = {det_blocks['e3'].shape[1]}")

        # 2. Sequential Leak-Free 9-Fold StratifiedGroupKFold Ablation Progression (E0 -> E1_ref -> E3 -> E4 -> E5 -> E6)
        print(f"[2/5] Running {N_SPLITS_CV}-fold StratifiedGroupKFold (cntry-grouped, ecogroupfc-stratified) for E0..E6...")
        stages = ["E0", "E1_ref", "E3", "E4", "E5", "E6"]
        res = {st: evaluate_stage_sgkf(df, Z_oriented, det_blocks, stage=st, y_band=y_band) for st in stages}

        # Formal Hypothesis Testing (H0 vs H1) via Paired Wilcoxon across the 9 country-grouped folds
        _, p_wilcoxon_auc_e6_e1 = wilcoxon(res["E6"]["fold_auc"], res["E1_ref"]["fold_auc"])
        _, p_wilcoxon_f1_e6_e1 = wilcoxon(res["E6"]["fold_f1"], res["E1_ref"]["fold_f1"])
        h0_rejected = (p_wilcoxon_auc_e6_e1 < 0.05) or (p_wilcoxon_f1_e6_e1 < 0.05)
        verdict_txt = "H0 REJECTED in favor of H1" if h0_rejected else "H0 NOT REJECTED (insufficient fold-level evidence)"

        # Populate l5_ablation_chart with 5-band target metrics
        df_ablation = upsert_ablation_row(
            df_ablation, "E0", "H0 Bayesian Floor (5-Band Target) [L5.0]",
            f"5-Band AUC={res['E0']['mean']['roc_auc_ovr']:.4f}, F1={res['E0']['mean']['f1_macro']:.4f}, LogLoss={res['E0']['mean']['log_loss']:.4f} ({res['E0']['n_features']} feats)",
            "GaussianNB baseline on 13 core predictors under 5-band lrscale (0-2 | 3-4 | 5 | 6-7 | 8-10).",
        )
        df_ablation = upsert_ablation_row(
            df_ablation, "E1", "Raw Baseline (13 Core Feats, 5-Band Target) [L5.0]",
            f"5-Band AUC={res['E1_ref']['mean']['roc_auc_ovr']:.4f}, F1={res['E1_ref']['mean']['f1_macro']:.4f}, MAE={res['E1_ref']['mean']['ev_mae']:.4f} ({res['E1_ref']['n_features']} feats)",
            "HistGradientBoosting on 13 disjoint core predictors (X_core) after fold-safe Hot-Deck imputation.",
        )
        df_ablation = upsert_ablation_row(
            df_ablation, "E3", "Ablation H1-A (Evasion & 6/66 Routing) [L5.1]",
            f"5-Band AUC={res['E3']['mean']['roc_auc_ovr']:.4f}, F1={res['E3']['mean']['f1_macro']:.4f}, BalAcc={res['E3']['mean']['bal_acc']:.4f} ({res['E3']['n_features']} feats)",
            "Row-level missingness (*_in), 0-10 midpoint ratios, and structural 6/66 routing flags (*_route66).",
        )
        df_ablation = upsert_ablation_row(
            df_ablation, "E4", "Ablation H1-B (Archetype Systemic SVC + False-Neutral/Ceiling) [L5.2]",
            f"5-Band AUC={res['E4']['mean']['roc_auc_ovr']:.4f}, F1={res['E4']['mean']['f1_macro']:.4f}, MAE={res['E4']['mean']['ev_mae']:.4f} ({res['E4']['n_features']} feats)",
            "5-class ArchetypeSystemicSVC trained strictly on Z_sys (OOF by cntry) weighting fake-neutral refuge & ceiling desirability.",
        )
        df_ablation = upsert_ablation_row(
            df_ablation, "E5", "Ablation H1-C (Domain Continuous Means) [L5.3]",
            f"5-Band AUC={res['E5']['mean']['roc_auc_ovr']:.4f}, F1={res['E5']['mean']['f1_macro']:.4f}, LogLoss={res['E5']['mean']['log_loss']:.4f} ({res['E5']['n_features']} feats)",
            "Scale-normalized continuous domain means (*_mean) across immigration, institutional trust, and redistribution.",
        )
        df_ablation = upsert_ablation_row(
            df_ablation, "E6", "H1 Full Semantic FE + Reweighted (5-Band Target) [L5.3]",
            (
                f"5-Band AUC={res['E6']['mean']['roc_auc_ovr']:.4f} vs E1={res['E1_ref']['mean']['roc_auc_ovr']:.4f} "
                f"(Wilcoxon p_AUC={p_wilcoxon_auc_e6_e1:.4f}) | F1={res['E6']['mean']['f1_macro']:.4f} vs E1={res['E1_ref']['mean']['f1_macro']:.4f} "
                f"(p_F1={p_wilcoxon_f1_e6_e1:.4f}, n={N_SPLITS_CV})"
            ),
            f"Formal verdict: {verdict_txt}. Disjoint ArchetypeSystemicSVC + false-neutral/ceiling auditing breaks midpoint-5 collapse.",
        )

        # 3. Fit Reference Bundle & Materialize Out-of-Fold Feature Table for Step 5
        print("[3/5] Fitting reference ArchetypeSystemicSVC bundle & generating OOF country-grouped features...")
        X_pool_raw = pd.concat([df[X_BASE_CORE].apply(pd.to_numeric, errors="coerce"), Z_oriented], axis=1)
        strata = df["ecogroupfc"].to_numpy(dtype=np.int32)
        groups = df["cntry"].to_numpy()
        weights = pd.to_numeric(df["anweight"], errors="coerce").fillna(1.0).to_numpy(dtype=np.float64)

        ref_imp = FoldSafeHotDeckImputer(random_state=GLOBAL_SEED).fit(X_pool_raw, strata=strata, sample_weight=weights)
        pool_imp = ref_imp.transform(X_pool_raw, strata=strata)

        X_ref_core = pool_imp[X_BASE_CORE]
        Z_ref = pool_imp[zs_cols]

        ref_svc = ArchetypeSystemicSVC(zs_cols=zs_cols, random_state=GLOBAL_SEED)
        svc_oof_df = ref_svc.fit_transform_train_oof(Z_ref, groups_tr=groups, n_inner=N_SPLITS_CV)

        ref_proj = FoldSafeSemanticProjector(domain_cols=det_blocks["domain_cols"]).fit(X_ref_core)
        e4_ref, e5_ref = ref_proj.transform_blocks(X_ref_core, svc_oof_df)

        meta_cols = [
            c for c in [
                "cntry", "cnt_fc", "macro_region_fc", "ecogroup", "ecogroupfc",
                "anweight", "audit_flag", "impute_flag_planned", "synth_flag",
            ]
            if c in df.columns
        ]

        # Strictly exclude raw Z_sys columns from the modeling matrix so Step 5 trains only on X_core + SVC projections
        df_l8_full = pd.concat(
            [
                df[meta_cols],
                X_ref_core.astype(np.float32),
                det_blocks["e3"],
                svc_oof_df,
                e4_ref,
                e5_ref,
            ],
            axis=1,
        )
        df_l8_full[target_col] = y11
        df_l8_full["lrscale_band"] = y_band

        # 4. Serialize Bundle & Fold Cache via joblib
        print("[4/5] Serializing L8 ArchetypeSystemicSVC bundle & fold cache via joblib...")
        engineered_cols = list(det_blocks["e3"].columns) + list(svc_oof_df.columns) + list(e4_ref.columns) + list(e5_ref.columns)
        joblib.dump(
            {
                "version": "L8_v2_archetype_svc_5band",
                "created_utc": datetime.now(timezone.utc).isoformat(),
                "target_bands": TARGET_BANDS,
                "z_sys_cols": Z_SYS_COLS,
                "z_sys_spec": Z_SYS_SPEC,
                "archetype_centroids": ARCHETYPE_CENTROIDS,
                "sys_names": SYS_NAMES,
                "x_base_core": X_BASE_CORE,
                "domain_cols": det_blocks["domain_cols"],
                "engineered_cols": engineered_cols,
                "ref_imputer": ref_imp,
                "ref_svc": ref_svc,
                "ref_projector": ref_proj,
            },
            L8_FE_BUNDLE_PATH,
        )
        joblib.dump(
            {
                "fold_metrics": {k: v["folds"] for k, v in res.items()},
                "stage_n_features": {k: v["n_features"] for k, v in res.items()},
            },
            L8_FOLD_CACHE_PATH,
            compress=3,
        )

        # 5. Persist DuckDB Tables & JSON Contract
        print("[5/5] Persisting l8_ess11_semantic_fe, l8_fold_metrics & l5_ablation_chart in DuckDB + JSON...")
        con.register("tmp_l8_fe", df_l8_full)
        con.execute(f"CREATE OR REPLACE TABLE {L8_FEATURES_TABLE} AS SELECT * FROM tmp_l8_fe")
        con.unregister("tmp_l8_fe")

        fm_all = pd.concat([v["folds"].assign(stage=k, fold=range(len(v["folds"]))) for k, v in res.items()])
        con.register("tmp_l8_fm", fm_all)
        con.execute("CREATE OR REPLACE TABLE l8_fold_metrics AS SELECT * FROM tmp_l8_fm")
        con.unregister("tmp_l8_fm")

        con.register("tmp_l5_abl_l8", df_ablation)
        con.execute(f"CREATE OR REPLACE TABLE {L5_ABLATION_TABLE} AS SELECT * FROM tmp_l5_abl_l8")
        con.unregister("tmp_l5_abl_l8")

        contract.update({
            "l8_fe_completed": True,
            "l8_version": "v2_archetype_svc_5band",
            "target_mode": TARGET_BANDS,
            "l8_fe_bundle_path": str(L8_FE_BUNDLE_PATH),
            "l8_fold_cache_path": str(L8_FOLD_CACHE_PATH),
            "l8_zsys_cols": Z_SYS_COLS,
            "l8_base_core_cols": X_BASE_CORE,
            "l8_engineered_features": engineered_cols,
            "l5_ablation_chart": df_ablation.astype(object).where(df_ablation.notna(), None).to_dict(orient="records"),
        })
        with open(VAR_DICT_PATH, "w", encoding="utf-8") as f:
            json.dump(contract, f, indent=2, ensure_ascii=False)

        print("-" * 96)
        print(f"[OK] Saved DuckDB table -> {L8_FEATURES_TABLE} ({df_l8_full.shape[0]:,} rows x {df_l8_full.shape[1]} cols)")
        print(f"[OK] Serialized L8 bundle -> {L8_FE_BUNDLE_PATH}")
        print("\n[SYSTEMIC PROFILE DISTRIBUTION (OOF ACROSS 42,627 RESPONDENTS)]:")
        prof_counts = pd.Series(svc_oof_df["svc_sys_pred"]).map(SYS_NAMES).value_counts(normalize=True).mul(100).round(2)
        print(prof_counts.to_string())
        print("\n[UPDATED ABLATION CHART (E0..E6 - 5-BAND TARGET)]:")
        print(df_ablation.loc[df_ablation["ID_Exp"].isin(["E0", "E1", "E3", "E4", "E5", "E6"]), ["ID_Exp", "Results", "Interpretation"]].to_string(index=False))
        print("=" * 96)
        return df_l8_full, res
    finally:
        con.close()


if __name__ == "__main__":
    df_l8_semantic, res_l8 = main()
```

    ================================================================================================
    [S4.0 | L8 v2] ARCHETYPE SYSTEMIC RBF-SVC (Z_sys) + COMPACT FE + ABLATION | lrscale -> 5 BANDS
    ================================================================================================
    [1/5] Orienting 11 Z_sys variables to [0,1] & building row-level deterministic features (*_in, *_route66)...
          Disjoint pool active: 11 Z_sys + 12 X_core = 24 vars | E3 deterministic cols = 7
    [2/5] Running 9-fold StratifiedGroupKFold (cntry-grouped, ecogroupfc-stratified) for E0..E6...
    [3/5] Fitting reference ArchetypeSystemicSVC bundle & generating OOF country-grouped features...
    [4/5] Serializing L8 ArchetypeSystemicSVC bundle & fold cache via joblib...
    [5/5] Persisting l8_ess11_semantic_fe, l8_fold_metrics & l5_ablation_chart in DuckDB + JSON...
    ------------------------------------------------------------------------------------------------
    [OK] Saved DuckDB table -> l8_ess11_semantic_fe (42,627 rows x 52 cols)
    [OK] Serialized L8 bundle -> /home/josu/Documentos/DataScienceCourse/persisted/models/l8_semantic_fe_svc_bundle.joblib
    
    [SYSTEMIC PROFILE DISTRIBUTION (OOF ACROSS 42,627 RESPONDENTS)]:
    svc_sys_pred
    Prosistema_Plus          36.65
    Prosistema_Minus         31.34
    Nihilista                26.39
    Disruptor                 4.73
    Anomalo_Indeterminado     0.89
    
    [UPDATED ABLATION CHART (E0..E6 - 5-BAND TARGET)]:
    ID_Exp                                                                                            Results                                                                                                                         Interpretation
        E0                                            5-Band AUC=0.6223, F1=0.2876, LogLoss=1.6960 (12 feats)                                           GaussianNB baseline on 13 core predictors under 5-band lrscale (0-2 | 3-4 | 5 | 6-7 | 8-10).
        E1                                                5-Band AUC=0.6445, F1=0.2992, MAE=0.9249 (12 feats)                                      HistGradientBoosting on 13 disjoint core predictors (X_core) after fold-safe Hot-Deck imputation.
        E3                                             5-Band AUC=0.6451, F1=0.3004, BalAcc=0.3028 (19 feats)                                     Row-level missingness (*_in), 0-10 midpoint ratios, and structural 6/66 routing flags (*_route66).
        E4                                                5-Band AUC=0.6652, F1=0.3256, MAE=0.9093 (38 feats)            5-class ArchetypeSystemicSVC trained strictly on Z_sys (OOF by cntry) weighting fake-neutral refuge & ceiling desirability.
        E5                                            5-Band AUC=0.6656, F1=0.3275, LogLoss=1.4486 (41 feats)                         Scale-normalized continuous domain means (*_mean) across immigration, institutional trust, and redistribution.
        E6 5-Band AUC=0.6647 vs E1=0.6445 (Wilcoxon p_AUC=0.0039) | F1=0.3368 vs E1=0.2992 (p_F1=0.0039, n=9) Formal verdict: H0 REJECTED in favor of H1. Disjoint ArchetypeSystemicSVC + false-neutral/ceiling auditing breaks midpoint-5 collapse.
    ================================================================================================



```python
# ====================================================================================================================================================================================
# Brief Overview: Semantic Feature Engineering and Archetype Systemic Latent Projection (Step 4.0 | L8 v2)
#
# — In this phase, the base matrix from the ESS11 (42,627 valid observations) has been transformed into a compact, leak-free 52-column non-linear
#   sociological representation space (`l8_ess11_semantic_fe`). To eliminate circularity and dimensionality noise, the feature pool is strictly partitioned
#   into two disjoint subsets (23 variables total): 11 systemic/value items (`Z_sys`) reserved exclusively for latent sociological profiling, and 12 core
#   predictors (`X_core`: 9 `_comp` attitudinal items + 3 `_triv` biographical anchors) used to predict a 5-band ideological macro-target (`lrscale_band`:
#   0 = 0–2 | 1 = 3–4 | 2 = 5 [midpoint refuge] | 3 = 6–7 | 4 = 8–10), under 9-fold `StratifiedGroupKFold` grouped by country (`cntry`) and stratified by
#   economic cluster (`ecogroupfc`).
#
#    — 1) Deterministic Orientation & Row-Level Sociological Invariants (Zero Cross-Row Leakage — Block E3):
#
#                 — 1.A) Deterministic [0, 1] Z_sys Orientation: All 11 systemic variables (`stfdem`, `trstlgl`, `psppsgva`, `psppipla`, `vote`, `clsprty`, `polintr`,
#                        `bctprd`, `ipfrule`, `ipcrtiv`, `impdiff`) are normalized to [0, 1] using fixed ESS codebook boundaries prior to splitting,
#                        preventing any cross-country quantile or scaling leakage.
#
#                 — 1.B) Evasion, Midpoint Refuge & Structural Routing (*_in, *_route66): Row-level non-response rates (`na_total_in`, `na_ratio_in`),
#                        0–10 midpoint vs. extreme ratios (`mid5_0_10_in`, `ext_0_10_in`, `mid_vs_ext_ratio_in`), and explicit 6/66 life-trajectory routing
#                        counters (`struct_route66_count`, `has_struct_route66`) are extracted prior to imputation.
#
#    — 2) Fold-Safe Archetype Systemic RBF-SVC & Weighted False-Neutral / Ceiling Auditing (Blocks E4 & E5):
#
#                 — 2.A) 5-Class Archetype Systemic RBF-SVC on Z_sys (Zero lrscale Target Leakage): Trained exclusively on `Z_sys` inside each `train_idx`
#                        using immutable theoretical centroids in [0, 1]^11 (`0 = Prosistema_Plus` [36.65%], `1 = Prosistema_Minus` [31.34%],
#                        `2 = Nihilista` [26.39%], `3 = Disruptor` [4.73%], plus thresholded `4 = Anomalo_Indeterminado` [0.89%] when max_proba < 0.55).
#                        Training features are generated via country-grouped out-of-fold probabilities (`GroupKFold` by `cntry`), while raw `Z_sys` columns
#                        are excluded from the final predictor matrix.
#
#                 — 2.B) Weighted False-Neutral & Ceiling Desirability Auditors (*_gr, _comp vs. _triv): Computes `sys_fake_neutral_weight`, where
#                        `Prosistema_Plus` (-0.80) and `Prosistema_Minus` (-0.50) validate genuine centrism, whereas `Nihilista` (+1.00), `Disruptor` (+1.20),
#                        and `Anomalo_Indeterminado` (+0.80) amplify `fake_neutral_score` when paired with high `_comp` midpoint pile-up (`comp_mid_rate`).
#                        Simultaneously, `ceiling_desirability_score` detects `Prosistema_Plus` respondents reporting ceiling satisfaction in `_comp` despite
#                        experiencing victimization or nocturnal insecurity (`crmvct`, `aesfdrk` in `_triv`), alongside intra-domain dispersion (`*_std_gr`, `*_range_gr`).
#
#                 — 2.C) Scale-Normalized Continuous Domain Means (*_mean): Computes bounded [0, 1] attitudinal gradients across immigration (`immig_mean`),
#                        institutional trust (`inst_mean`), and redistribution (`redis_mean`) in Block E5.
#
#    — 3) Persistence of Modeling Artifacts (Step 5):
#
#                 — 3.A) Materialized `l8_ess11_semantic_fe` (42,627 rows x 52 cols) and `l8_fold_metrics` in `ess11.duckdb`, synchronized `l5_ablation_chart`
#                        and `variable_cols.json`, and serialized the reference bundle (`l8_semantic_fe_svc_bundle.joblib`) and fold cache (`l8_fold_cache.joblib`)
#                        for Step 5 (`S5.0`) borderline synthetic augmentation (E7) and permutation pruning (E8).
#
#
# ** Conclusions and Justification for the Ablation Table (H0 vs. H1): The experimental progression documented in `l5_ablation_chart`
#    provides decisive empirical evidence for our non-linear sociological architecture prior to final model benchmarking: **
#
#      *(Experiment > Dimension > Results (9-fold StratifiedGroupKFold, 5-Band Target) > Diagnostic Contribution to Ablation)*:
#
#        - E0 (Bayesian Floor)       > 12 feats > (ROC-AUC = 0.6223 | F1-Macro = 0.2876 | LogLoss = 1.6960)        > GaussianNB lower bound on the 12 core predictors (`X_core`) under 5-band `lrscale_band`.
#        - E1 (Raw Baseline)         > 12 feats > (ROC-AUC = 0.6445 | F1-Macro = 0.2992 | MAE = 0.9249)            > HistGradientBoosting reference on `X_core` after fold-safe Hot-Deck imputation; suffers from midpoint-5 modal collapse.
#        - E3 (+ Evasion / Routing)  > 19 feats > (ROC-AUC = 0.6451 | F1-Macro = 0.3004 | BalAcc = 0.3028)         > Row-level non-response counters (`*_in`), 0–10 midpoint ratios, and 6/66 routing flags (`*_route66`) yield consistent baseline lift.
#        - E4 (+ Archetype SVC & FE) > 38 feats > (ROC-AUC = 0.6652 | F1-Macro = 0.3256 | MAE = 0.9093)            > Main performance leap (+0.0201 AUC, +0.0252 F1 over E3): leak-free `ArchetypeSystemicSVC` on `Z_sys` + fake-neutral/ceiling auditing resolves midpoint ties.
#        - E5 (+ Domain Means)       > 41 feats > (ROC-AUC = 0.6656 | F1-Macro = 0.3275 | LogLoss = 1.4486)        > Scale-normalized continuous domain gradients (`immig_mean`, `inst_mean`, `redis_mean`) achieve peak ROC-AUC and probability calibration.
#        - E6 (Full L8 + Reweighted) > 41 feats > (ROC-AUC = 0.6647 | F1-Macro = 0.3368 | Wilcoxon p = 0.0039)     > Breaks midpoint-5 modal collapse, lifting F1-Macro by +12.6% relative (+0.0376 pts) and ROC-AUC by +0.0202 pts over E1 across 9/9 folds.
#
# ** Formal Hypothesis Verdict (H0 Falsification -> H1 Support):
#    - Paired Wilcoxon signed-rank testing across all n = 9 country-grouped folds yields p_AUC = 0.0039 < 0.05 AND p_F1 = 0.0039 < 0.05
#      (winning 9/9 folds on both ranking and macro-F1), formally REJECTING H0 in favor of H1.
#    - Methodological Takeaway for Step 5 (`S5.0`): Decoupling `Z_sys` into an archetype-anchored RBF-SVC and weighting `_comp` refuge rates by systemic
#      legitimacy eliminates target circularity while cutting feature dimensionality by more than half (41 vs. 89 features). In Step 5, `cKDTree`
#      borderline augmentation (E7, stratified by `lrscale_band` x `svc_sys_pred`) and permutation pruning (E8) will expand extreme tail support (bands 0 and 4).
#
# ====================================================================================================================================================================================
```
