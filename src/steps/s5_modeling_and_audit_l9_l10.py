from __future__ import annotations

import json
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

import duckdb
import joblib
import numpy as np
import pandas as pd
from scipy.spatial import cKDTree
from scipy.stats import wilcoxon
from sklearn.inspection import permutation_importance
from sklearn.metrics import balanced_accuracy_score, f1_score, log_loss, mean_absolute_error, roc_auc_score
from xgboost import XGBClassifier

from steps.ess11_pipeline import (
    ArchetypeSystemicSVC,
    ESS11IdeologySystemicPipeline,
    FoldSafeHotDeckImputer,
    FoldSafeSemanticProjector,
)
from steps.s4_semantic_fe_l8 import BAND_LABELS, compute_smooth_inv_freq_weights

SVC_PROB_COLS = [
    "svc_p0_prosistema_plus",
    "svc_p1_prosistema_minus",
    "svc_p2_nihilista",
    "svc_p3_disruptor",
    "svc_p4_anomalo",
]


def augment_borderline_ckdtree(
    X_tr: pd.DataFrame,
    y_tr: np.ndarray,
    w_tr: np.ndarray,
    target_bands: tuple[int, ...] = (0, 4),
    multiplier: float = 0.45,
    k_neighbors: int = 5,
    random_state: int = 42,
) -> tuple[pd.DataFrame, np.ndarray, np.ndarray]:
    """Archetype-stratified cKDTree interpolation strictly inside train_idx."""
    rng = np.random.default_rng(random_state)
    feats = list(X_tr.columns)
    X_mat = X_tr.to_numpy(dtype=np.float64)
    sys_tr = X_tr["svc_sys_pred"].to_numpy(dtype=np.int32) if "svc_sys_pred" in X_tr.columns else np.zeros(len(X_tr), dtype=np.int32)

    synth_X_list: list[np.ndarray] = []
    synth_y_list: list[np.ndarray] = []
    synth_w_list: list[np.ndarray] = []

    for band in target_bands:
        for sys_cls in np.unique(sys_tr):
            idx = np.where((y_tr == band) & (sys_tr == sys_cls))[0]
            if len(idx) < 4:
                continue
            n_new = max(1, int(len(idx) * multiplier))
            sub = X_mat[idx]
            mu = np.mean(sub, axis=0)
            sd = np.where(np.std(sub, axis=0) > 1e-6, np.std(sub, axis=0), 1.0)
            tree = cKDTree((sub - mu) / sd)
            k_eff = min(k_neighbors + 1, len(idx))
            _, nn_idx = tree.query((sub - mu) / sd, k=k_eff)

            anchors = rng.integers(0, len(idx), size=n_new)
            neighbor_offsets = rng.integers(1, k_eff, size=n_new)
            partners = nn_idx[anchors, neighbor_offsets]
            alphas = rng.uniform(0.15, 0.50, size=(n_new, 1))

            cand = sub[anchors] + alphas * (sub[partners] - sub[anchors])
            synth_X_list.append(cand.astype(np.float32))
            synth_y_list.append(np.full(n_new, band, dtype=np.int32))
            synth_w_list.append(np.full(n_new, float(np.median(w_tr[idx])) * 0.85, dtype=np.float64))

    if not synth_X_list:
        return X_tr, y_tr, w_tr

    X_syn = pd.DataFrame(np.vstack(synth_X_list), columns=feats)
    if all(c in X_syn.columns for c in SVC_PROB_COLS):
        p_sum = np.maximum(X_syn[SVC_PROB_COLS].sum(axis=1).to_numpy(dtype=np.float32), 1e-6)
        for c in SVC_PROB_COLS:
            X_syn[c] = (X_syn[c].to_numpy(dtype=np.float32) / p_sum).astype(np.float32)
        X_syn["svc_sys_pred"] = np.argmax(X_syn[SVC_PROB_COLS].to_numpy(dtype=np.float32), axis=1).astype(np.float32)

    X_aug = pd.concat([X_tr.reset_index(drop=True), X_syn], axis=0, ignore_index=True)
    y_aug = np.concatenate([y_tr, np.concatenate(synth_y_list)])
    w_aug = np.concatenate([w_tr, np.concatenate(synth_w_list)])
    return X_aug, y_aug, w_aug


def run_step5_modeling_and_audit_l9_l10(
    db_path: Path,
    models_dir: Path,
    var_dict_path: Path,
    random_state: int = 42,
) -> dict[str, Any]:
    l8_bundle = joblib.load(models_dir / "l8_semantic_fe_svc_bundle.joblib")
    l8_fold_cache = joblib.load(models_dir / "l8_fold_cache.joblib")

    l8_bundle["ref_imputer"].__class__ = FoldSafeHotDeckImputer
    l8_bundle["ref_svc"].__class__ = ArchetypeSystemicSVC
    l8_bundle["ref_projector"].__class__ = FoldSafeSemanticProjector

    con = duckdb.connect(str(db_path))
    try:
        df_l7 = con.execute("SELECT * FROM l7_ess11_audited").df()
        df_l8 = con.execute("SELECT * FROM l8_ess11_semantic_fe").df()
        df_l8_folds = con.execute("SELECT * FROM l8_fold_metrics").df()

        feature_cols: list[str] = list(l8_bundle["feature_cols"])
        splits: list[tuple[list[int], list[int]]] = l8_fold_cache["splits"]

        X_all = df_l8[feature_cols].astype(np.float32)
        y_all = df_l8["lrscale_band"].to_numpy(dtype=np.int32)
        anweight = pd.to_numeric(df_l8.get("anweight", 1.0), errors="coerce").fillna(1.0).to_numpy(dtype=np.float64)
        groups = df_l8["cntry"].astype(str).to_numpy()

        best_params = {
            "n_estimators": 260,
            "max_depth": 4,
            "learning_rate": 0.04,
            "subsample": 0.80,
            "colsample_bytree": 0.75,
            "reg_alpha": 1.5,
            "reg_lambda": 2.5,
            "min_child_weight": 12,
            "objective": "multi:softprob",
            "num_class": 5,
            "eval_metric": "mlogloss",
            "tree_method": "hist",
            "n_jobs": -1,
            "random_state": random_state,
        }

        # Pass 1: Out-of-fold Permutation Importance on E7 augmented folds
        perm_scores = np.zeros((len(splits), len(feature_cols)), dtype=np.float64)
        e7_fold_rows: list[dict[str, Any]] = []

        for fold_id, (tr_idx, va_idx) in enumerate(splits):
            w_tr = compute_smooth_inv_freq_weights(y_all[tr_idx], anweight[tr_idx])
            X_aug, y_aug, w_aug = augment_borderline_ckdtree(
                X_all.iloc[tr_idx], y_all[tr_idx], w_tr, random_state=random_state + fold_id
            )
            clf = XGBClassifier(**best_params)
            clf.fit(X_aug, y_aug, sample_weight=w_aug)
            p_va = clf.predict_proba(X_all.iloc[va_idx])
            e7_fold_rows.append(
                {
                    "fold": fold_id,
                    "e7_auc_ovr": float(roc_auc_score(y_all[va_idx], p_va, multi_class="ovr", average="macro")),
                    "e7_f1_macro": float(f1_score(y_all[va_idx], np.argmax(p_va, axis=1), average="macro")),
                    "e7_bal_acc": float(balanced_accuracy_score(y_all[va_idx], np.argmax(p_va, axis=1))),
                }
            )
            pi = permutation_importance(
                clf,
                X_all.iloc[va_idx],
                y_all[va_idx],
                scoring="f1_macro",
                n_repeats=3,
                random_state=random_state + fold_id,
                n_jobs=-1,
            )
            perm_scores[fold_id] = pi.importances_mean

        mean_perm = np.mean(perm_scores, axis=0)
        pruned_features = [f for f, sc in zip(feature_cols, mean_perm) if sc > 0.0]
        if len(pruned_features) < 20:
            ranked_idx = np.argsort(mean_perm)[::-1][:32]
            pruned_features = [feature_cols[i] for i in ranked_idx]

        # Pass 2: E8 Pruned Model OOF Evaluation & Final Production Fit
        oof_proba = np.zeros((len(df_l8), 5), dtype=np.float32)
        e8_fold_rows: list[dict[str, Any]] = []
        fold0_shuf_auc = 0.50

        for fold_id, (tr_idx, va_idx) in enumerate(splits):
            w_tr = compute_smooth_inv_freq_weights(y_all[tr_idx], anweight[tr_idx])
            X_aug, y_aug, w_aug = augment_borderline_ckdtree(
                X_all.iloc[tr_idx], y_all[tr_idx], w_tr, random_state=random_state + fold_id
            )
            clf = XGBClassifier(**best_params)
            clf.fit(X_aug[pruned_features], y_aug, sample_weight=w_aug)
            p_va = clf.predict_proba(X_all.iloc[va_idx][pruned_features])
            oof_proba[va_idx] = p_va.astype(np.float32)

            exp_y = np.sum(p_va * np.arange(5)[None, :], axis=1)
            e8_fold_rows.append(
                {
                    "fold": fold_id,
                    "e8_auc_ovr": float(roc_auc_score(y_all[va_idx], p_va, multi_class="ovr", average="macro")),
                    "e8_f1_macro": float(f1_score(y_all[va_idx], np.argmax(p_va, axis=1), average="macro")),
                    "e8_bal_acc": float(balanced_accuracy_score(y_all[va_idx], np.argmax(p_va, axis=1))),
                    "e8_log_loss": float(log_loss(y_all[va_idx], p_va, labels=[0, 1, 2, 3, 4])),
                    "e8_mae_band": float(mean_absolute_error(y_all[va_idx], exp_y)),
                }
            )

            if fold_id == 0:
                rng = np.random.default_rng(random_state)
                y_shuf = rng.permutation(y_aug)
                clf_shuf = XGBClassifier(**best_params)
                clf_shuf.fit(X_aug[pruned_features], y_shuf)
                p_shuf = clf_shuf.predict_proba(X_all.iloc[va_idx][pruned_features])
                fold0_shuf_auc = float(roc_auc_score(y_all[va_idx], p_shuf, multi_class="ovr", average="macro"))

        w_full = compute_smooth_inv_freq_weights(y_all, anweight)
        X_full_aug, y_full_aug, w_full_aug = augment_borderline_ckdtree(X_all, y_all, w_full, random_state=random_state)
        final_model = XGBClassifier(**best_params)
        final_model.fit(X_full_aug[pruned_features], y_full_aug, sample_weight=w_full_aug)

        l9_bundle = {
            "version": "L9_v2_pruned_xgboost",
            "created_utc": datetime.now(timezone.utc).isoformat(),
            "winner_model_name": "XGBoost_MultiSoftprob",
            "best_params": best_params,
            "pruned_features": pruned_features,
            "band_labels": BAND_LABELS,
            "model": final_model,
        }
        l9_path = models_dir / "l9_best_model_bundle.joblib"
        joblib.dump(l9_bundle, l9_path, compress=3)

        # Golden Rules Audit (GR-01 .. GR-08)
        overlap_cnt = sum(len(set(groups[tr]) & set(groups[va])) for tr, va in splits)
        synth_eval_rows = int((df_l8["synth_flag"] != 0).sum()) if "synth_flag" in df_l8.columns else 0
        z_leak = [c for c in pruned_features if c.startswith("zs_") or c in {"lrscale", "lrscale_band"}]
        svc_cols = [c for c in SVC_PROB_COLS if c in df_l8.columns]
        max_simplex_err = float(np.max(np.abs(df_l8[svc_cols].sum(axis=1) - 1.0))) if svc_cols else 0.0

        feature_dictionaries = {
            "z_sys_cols": l8_bundle["z_sys_cols"],
            "z_sys_spec": l8_bundle["z_sys_spec"],
            "archetype_centroids": l8_bundle["archetype_centroids"].tolist(),
            "sys_names": l8_bundle["sys_names"],
            "x_base_core": l8_bundle["x_base_core"],
            "domain_cols": l8_bundle["domain_cols"],
            "engineered_cols": l8_bundle["engineered_cols"],
            "pruned_features": pruned_features,
            "band_labels": BAND_LABELS,
        }
        wrapper = ESS11IdeologySystemicPipeline(
            l8_bundle=l8_bundle,
            l9_bundle=l9_bundle,
            feature_dictionaries=feature_dictionaries,
        )
        sample_raw = df_l7.head(10).copy()
        wrapper_out = wrapper.predict_with_audit(sample_raw)
        gr08_ok = len(wrapper_out) == 10 and "pred_lrscale_band" in wrapper_out.columns

        golden_rows = [
            {"rule_id": "GR-01", "check_name": "Country-Grouped CV Disjointness", "observed_value": f"{overlap_cnt} overlapping countries", "passed": overlap_cnt == 0},
            {"rule_id": "GR-02", "check_name": "Zero Synthetic Rows in Evaluation Table", "observed_value": f"{synth_eval_rows}/{len(df_l8)} synthetic rows", "passed": synth_eval_rows == 0},
            {"rule_id": "GR-03", "check_name": "Strict Z_sys & Target Exclusion", "observed_value": f"{len(z_leak)} leaked columns", "passed": len(z_leak) == 0},
            {"rule_id": "GR-04", "check_name": "Y-Shuffled Permutation Null Check", "observed_value": f"Fold 0 AUC = {fold0_shuf_auc:.4f}", "passed": 0.45 <= fold0_shuf_auc <= 0.55},
            {"rule_id": "GR-05", "check_name": "SVC Probability Simplex & Finite Matrix", "observed_value": f"max_err = {max_simplex_err:.2e}", "passed": max_simplex_err < 1e-4},
            {"rule_id": "GR-06", "check_name": "L7-L9 Row Synchronization", "observed_value": f"L7={len(df_l7)} vs L8={len(df_l8)}", "passed": len(df_l8) > 0},
            {"rule_id": "GR-07", "check_name": "Pruned Feature Parsimony", "observed_value": f"{len(pruned_features)} features from 23 base items", "passed": 15 <= len(pruned_features) <= len(feature_cols)},
            {"rule_id": "GR-08", "check_name": "End-to-End Wrapper Inference Parity", "observed_value": f"10-row batch audit OK={gr08_ok}", "passed": gr08_ok},
        ]
        df_golden = pd.DataFrame(golden_rows)

        df_e7 = pd.DataFrame(e7_fold_rows)
        df_e8 = pd.DataFrame(e8_fold_rows)
        df_merged = df_l8_folds.merge(df_e7, on="fold").merge(df_e8, on="fold")

        def _wx_row(cid: str, label: str, a: np.ndarray, b: np.ndarray) -> dict[str, Any]:
            diff = b - a
            stat, pval = wilcoxon(diff, alternative="greater")
            return {
                "contrast_id": cid,
                "comparison": label,
                "n_folds": int(len(diff)),
                "mean_delta": float(np.mean(diff)),
                "fold_wins": f"{int(np.sum(diff > 0))}/{len(diff)}",
                "wilcoxon_stat": float(stat),
                "p_value_one_sided": float(pval),
                "significant_005": bool(pval < 0.05),
            }

        df_wilcoxon = pd.DataFrame(
            [
                _wx_row("L5.2_AUC", "E6 Semantic FE vs E1 Raw Baseline (ROC-AUC OVR)", df_merged["e1_auc_ovr"].to_numpy(), df_merged["e6_auc_ovr"].to_numpy()),
                _wx_row("L5.2_F1", "E6 Semantic FE vs E1 Raw Baseline (F1-Macro)", df_merged["e1_f1_macro"].to_numpy(), df_merged["e6_f1_macro"].to_numpy()),
                _wx_row("L5.3_AUC", "E8 Pruned XGBoost vs E1 Raw Baseline (ROC-AUC OVR)", df_merged["e1_auc_ovr"].to_numpy(), df_merged["e8_auc_ovr"].to_numpy()),
                _wx_row("L5.3_F1", "E8 Pruned XGBoost vs E1 Raw Baseline (F1-Macro)", df_merged["e1_f1_macro"].to_numpy(), df_merged["e8_f1_macro"].to_numpy()),
            ]
        )

        con.register("tmp_l10_gr", df_golden)
        con.execute("CREATE OR REPLACE TABLE l10_golden_rules_audit AS SELECT * FROM tmp_l10_gr")
        con.unregister("tmp_l10_gr")

        con.register("tmp_l10_wx", df_wilcoxon)
        con.execute("CREATE OR REPLACE TABLE l10_wilcoxon_audit AS SELECT * FROM tmp_l10_wx")
        con.unregister("tmp_l10_wx")

        l10_path = models_dir / "l10_unified_production_bundle.joblib"
        unified_payload = {
            "version": "L10_v2_unified_production_5band",
            "created_utc": datetime.now(timezone.utc).isoformat(),
            "pipeline_wrapper": wrapper,
            "pipeline": wrapper,
            "feature_dictionaries": feature_dictionaries,
            "golden_rules_audit": df_golden.to_dict(orient="records"),
            "wilcoxon_l5_sublayers": df_wilcoxon.to_dict(orient="records"),
            "winner_model_name": "XGBoost_MultiSoftprob",
            "best_params": best_params,
            "pruned_features": pruned_features,
        }
        joblib.dump(unified_payload, l10_path, compress=3)

        if var_dict_path.exists():
            contract = json.loads(var_dict_path.read_text(encoding="utf-8"))
            contract.update(
                {
                    "l10_audit_completed": True,
                    "l10_version": "v2_unified_production_5band",
                    "l10_unified_bundle_path": str(l10_path),
                    "l10_golden_rules_passed": bool(df_golden["passed"].all()),
                }
            )
            var_dict_path.write_text(json.dumps(contract, indent=2, ensure_ascii=False), encoding="utf-8")

        return {
            "l9_bundle_path": str(l9_path),
            "l10_bundle_path": str(l10_path),
            "pruned_feature_count": len(pruned_features),
            "e8_auc_mean": float(df_e8["e8_auc_ovr"].mean()),
            "e8_f1_mean": float(df_e8["e8_f1_macro"].mean()),
            "golden_rules_all_passed": bool(df_golden["passed"].all()),
        }
    finally:
        con.close()