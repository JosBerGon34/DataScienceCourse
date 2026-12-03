# C) app.py (REST endpoints for the 6 pages + Live Prediction)
from __future__ import annotations

import numpy as np
import pandas as pd
from flask import Flask, jsonify, request, send_file
from flask_cors import CORS

from services.artifacts import CM_IMG_PATH, REGISTRY
from services.duck_queries import (
    BAND_LABELS,
    SYS_PROFILE_MAP,
    VARIABLE_CATALOG,
    fetch_ablation_and_audits,
    fetch_multivariate_eda,
    fetch_univariate_stats,
)

app = Flask(__name__)
CORS(app, resources={r"/api/*": {"origins": "*"}})

PROJECT_RESOURCES = {
    "repositories": [
        {
            "label": "GitHub Source Repository",
            "description": "Full reproducible L0–L10 pipeline, DuckDB ETL, scikit-learn / XGBoost modeling, and Flask + React web app.",
            "url": "https://github.com/JBG89Spain",
        },
        {
            "label": "Hugging Face Model & Serving Artifacts (JBG89Spain/ESS11Project)",
            "description": "Serialized production bundles (.joblib), serving DuckDB database, confusion matrices, and synthesis docs.",
            "url": "https://huggingface.co/datasets/JBG89Spain/ESS11Project",
        },
        {
            "label": "Hugging Face Raw ESS Survey Mirror (JBG89Spain/ESSsurveys.sav)",
            "description": "Multi-round European Social Survey (ESS1–ESS11) mirror and official HTML codebook used in Layer 0.",
            "url": "https://huggingface.co/datasets/JBG89Spain/ESSsurveys.sav",
        },
    ],
    "official_ess_docs": [
        {
            "label": "ESS Round 11 Data & Documentation Portal (2023/24)",
            "description": "Official European Social Survey Round 11 portal, questionnaires, country fieldwork reports, and sampling designs.",
            "url": "https://www.europeansocialsurvey.org/data-portal",
        },
        {
            "label": "ESS Weighting Guide — Design & Analysis Weights (anweight)",
            "description": "Official methodology explaining Horvitz–Thompson inclusion weights, post-stratification (pspwght), population size weights (pweight), and combined anweight.",
            "url": "https://www.europeansocialsurvey.org/methodology/ess-methodology/data-processing-and-archiving/weighting",
        },
        {
            "label": "ESS11 Source Questionnaire & Variable Codebook",
            "description": "Official ESS11 item definitions, response scales, and missing-value routing conventions (6/66 vs. 7/8/9).",
            "url": "https://ess.sikt.no/en/datafile/242aaa39-3bbb-40f5-98bf-bfb1ce53d8ef",
        },
    ],
    "methodological_highlights": [
        {
            "title": "Why 0.67–0.72 ROC-AUC is the Empirical Ceiling in Cross-National ESS Ideology",
            "body": "Cross-national survey literature on ESS left-right self-placement (lrscale) establishes an empirical discriminative ceiling around 0.70–0.72 ROC-AUC when geographic identifiers (cntry) are strictly withheld, because 'left' and 'right' carry distinct historical meanings across Western, Northern, Southern, and Post-Communist European party systems.",
        },
        {
            "title": "Disjoint Pool Architecture (11 Z_sys + 12 X_core = 23 Variables)",
            "body": "Systemic orientation variables (Z_sys: democratic satisfaction, legal trust, voting, boycotting, Schwartz values) are strictly isolated inside a 5-class RBF-SVC with fixed theoretical centroids so they never leak directly into the ideological classifier.",
        },
        {
            "title": "Breaking Midpoint-5 Modal Collapse",
            "body": "Because 32.3% of European respondents select exact score 5 on lrscale, standard classifiers collapse toward the center. Discretizing into 5 nested bands (0–2 | 3–4 | 5 | 6–7 | 8–10) and weighting midpoint pile-up by systemic archetype legitimacy rescues extreme-flank recall.",
        },
    ],
}


@app.get("/api/health")
def health_check():
    return jsonify({
        "status": "ok",
        "pipeline_loaded": REGISTRY.pipeline is not None,
        "timeseries_loaded": bool(REGISTRY.ts_dicts),
        "sarimax_loaded": bool(REGISTRY.sarimax_bundle),
    })


# ==============================================================================
# PAGE 0: PROJECT INTRODUCTION, METHODOLOGICAL SYNTHESIS & OFFICIAL ESS DOCS
# ==============================================================================
@app.get("/api/page0/overview")
def api_page0_overview():
    return jsonify({
        "sections": REGISTRY.get_synthesis_sections(),
        "resources": PROJECT_RESOURCES,
    })


# ==============================================================================
# PAGE 1: EXPERIMENTAL AUDIT, ABLATION LADDER, GOLDEN RULES & CONFUSION MATRIX
# ==============================================================================
@app.get("/api/page1/audit")
@app.get("/api/page1/intro")
def api_page1_audit():
    audits = fetch_ablation_and_audits()
    return jsonify({
        "sections": REGISTRY.get_synthesis_sections(),
        "ablation_chart": audits["ablation_chart"],
        "golden_rules": audits["golden_rules"],
        "wilcoxon_tests": audits["wilcoxon_tests"],
        "confusion_matrix_image_url": "/api/page1/confusion-matrix.png",
    })


@app.get("/api/page1/confusion-matrix.png")
def api_page1_confusion_matrix_png():
    if not CM_IMG_PATH.exists():
        return jsonify({"error": "Confusion matrix PNG not found"}), 404
    return send_file(CM_IMG_PATH, mimetype="image/png")


# ==============================================================================
# PAGE 2: UNIVARIATE DESCRIPTIVE ANALYSIS (WEIGHTED BY ANWEIGHT)
# ==============================================================================
@app.get("/api/page2/catalog")
def api_page2_catalog():
    return jsonify({"variables": VARIABLE_CATALOG})


@app.get("/api/page2/univariate")
def api_page2_univariate():
    var_name = request.args.get("var", "lrscale")
    ecogroup = request.args.get("ecogroup", "ALL")
    cntry = request.args.get("cntry", "ALL")
    try:
        return jsonify(fetch_univariate_stats(var_name=var_name, ecogroup=ecogroup, cntry=cntry))
    except ValueError as exc:
        return jsonify({"error": str(exc)}), 400


# ==============================================================================
# PAGE 3: MULTIVARIATE ANALYSIS & EDA (FALSE NEUTRAL, STRATA, AND SPEARMAN)
# ==============================================================================
@app.get("/api/page3/multivariate")
def api_page3_multivariate():
    return jsonify(fetch_multivariate_eda())


# ==============================================================================
# PAGE 4: TIME SERIES (ESS1–ESS11) AND MACRO SARIMAX SIMULATOR
# ==============================================================================
ADVERSE_EXOG_COLS = ["inflation", "unemploy", "govdebt", "ginicoef"]


def _orient_exog_for_sarimax(df_exog: pd.DataFrame, exog_cols: list[str], bundle: dict) -> pd.DataFrame:
    out = df_exog[exog_cols].copy().astype("float64")
    if bool(bundle.get("negative_adverse_exog", True)):
        adverse = set(bundle.get("adverse_exog_cols") or ADVERSE_EXOG_COLS)
        for col in exog_cols:
            if col in adverse and col in out.columns:
                out[col] = -out[col]
    return out


def _quarter_labels(idx: pd.Index, fallback_len: int) -> list[str]:
    if hasattr(idx, "to_period"):
        try:
            periods = idx.to_period("Q")
            return [f"{p.year}Q{p.quarter}" for p in periods]
        except Exception:
            pass
    try:
        dt_idx = pd.to_datetime(idx)
        return [f"{p.year}Q{p.quarter}" for p in dt_idx.to_period("Q")]
    except Exception:
        return [str(2021 + i // 4) + f"Q{(i % 4) + 1}" for i in range(fallback_len)]
        
@app.get("/api/page4/timeseries")
def api_page4_timeseries():
    return jsonify(REGISTRY.get_timeseries_payload())


@app.post("/api/page4/sarimax-simulate")
def api_page4_sarimax_simulate():
    payload = request.get_json(silent=True) or {}
    cntry = str(payload.get("cntry", "ES")).strip().upper()
    target = str(payload.get("target", "lrscale")).strip().lower()
    shocks = payload.get("shocks", {}) or {}

    bundle = REGISTRY.sarimax_bundle or {}
    countries_map = bundle.get("countries") or {}
    models_map = bundle.get("models") or {}
    exog_cols = bundle.get("exog_cols") or ["gdcapita", "inflation", "unemploy", "govdebt", "ginicoef"]
    available = sorted(countries_map.keys()) or sorted(models_map.keys())

    if cntry in countries_map and isinstance(countries_map[cntry], dict):
        country_entry = countries_map[cntry]
        model_key = "sarimax_happy" if target in ("happy", "happiness", "happy_wave") else "sarimax_lrscale"
        if model_key not in country_entry or country_entry[model_key] is None:
            return jsonify({
                "error": f"Target '{target}' not found for {cntry}. Available keys: {list(country_entry.keys())}"
            }), 404

        res_fit = country_entry[model_key]
        scaler = country_entry.get("exog_scaler")
        val_df = country_entry["val_df"].copy()

        for col in exog_cols:
            if col in shocks and col in val_df.columns:
                val_df[col] = pd.to_numeric(val_df[col], errors="coerce") + float(shocks[col] or 0.0)

        exog_oriented = _orient_exog_for_sarimax(val_df, exog_cols, bundle)
        exog_input = scaler.transform(exog_oriented) if scaler is not None else exog_oriented.to_numpy()

        fc = res_fit.get_forecast(steps=len(val_df), exog=exog_input)
        mean_fc = np.clip(np.asarray(fc.predicted_mean, dtype=float), 0.0, 10.0)
        ci = np.asarray(fc.conf_int(), dtype=float)
        ci_low = np.clip(ci[:, 0], 0.0, 10.0)
        ci_high = np.clip(ci[:, 1], 0.0, 10.0)

        periods = _quarter_labels(val_df.index, len(val_df))
        years = val_df.index.year.tolist() if hasattr(val_df.index, "year") else list(range(2021, 2021 + len(val_df)))

        return jsonify({
            "cntry": cntry,
            "target": target,
            "available_countries": available,
            "years": years,
            "periods": periods,
            "forecast_mean": np.round(mean_fc, 3).tolist(),
            "ci_lower": np.round(ci_low, 3).tolist(),
            "ci_upper": np.round(ci_high, 3).tolist(),
        })

    flat_key = f"{cntry}_{target}"
    if flat_key in models_map:
        entry = models_map[flat_key]
        res_fit = entry["fitted_result"]
        scaler = entry["exog_scaler"]
        e_cols = entry.get("exog_cols", exog_cols)
        base_future_exog = entry["val_exog_raw"].copy()

        for col in e_cols:
            if col in shocks and col in base_future_exog.columns:
                base_future_exog[col] = pd.to_numeric(base_future_exog[col], errors="coerce") + float(shocks[col] or 0.0)

        exog_oriented = _orient_exog_for_sarimax(base_future_exog, e_cols, bundle)
        exog_scaled = scaler.transform(exog_oriented)
        fc = res_fit.get_forecast(steps=len(base_future_exog), exog=exog_scaled)
        mean_fc = np.clip(np.asarray(fc.predicted_mean, dtype=float), 0.0, 10.0)
        ci = np.asarray(fc.conf_int(), dtype=float)
        ci_low = np.clip(ci[:, 0], 0.0, 10.0)
        ci_high = np.clip(ci[:, 1], 0.0, 10.0)

        periods = _quarter_labels(base_future_exog.index, len(base_future_exog))

        return jsonify({
            "cntry": cntry,
            "target": target,
            "available_countries": available,
            "years": entry.get("val_years", [2023]),
            "periods": periods,
            "forecast_mean": np.round(mean_fc, 3).tolist(),
            "ci_lower": np.round(ci_low, 3).tolist(),
            "ci_upper": np.round(ci_high, 3).tolist(),
        })

    return jsonify({
        "error": f"No SARIMAX model found for {cntry} ({target}). Available countries: {available}"
    }), 404


# ==============================================================================
# PAGE 5: LIVE PREDICTIVE SIMULATOR (LRSCALE 5 BANDS + ARCHETYPE SVC)
# ==============================================================================
@app.post("/api/page5/predict")
def api_page5_predict():
    if REGISTRY.pipeline is None:
        return jsonify({"error": "Production pipeline bundle not loaded."}), 500

    body = request.get_json(silent=True) or {}
    answers = body.get("answers", {})
    ecogroupfc = int(body.get("ecogroupfc", 1))  # 0=Poor, 1=Mid, 2=Rich

    l8_meta = REGISTRY.pipeline.l8_bundle
    expected_cols = l8_meta["x_base_core"] + l8_meta["z_sys_cols"]
    row = {col: answers.get(col, np.nan) for col in expected_cols}
    row["ecogroupfc"] = ecogroupfc
    df_user = pd.DataFrame([row])

    pred_df = REGISTRY.pipeline.predict_with_audit(df_user)
    rec = pred_df.iloc[0].to_dict()

    band_id = int(rec["pred_lrscale_band"])
    sys_id = int(rec["svc_sys_pred"])
    sys_name = str(rec.get("svc_sys_label") or SYS_PROFILE_MAP[sys_id])

    band_probs = [
        {"band_id": i, "label": BAND_LABELS[i], "probability": round(float(rec[f"prob_band_{i}"]) * 100.0, 2)}
        for i in range(5)
    ]

    multi_ref = fetch_multivariate_eda()
    cohort_band_dist = multi_ref["band_by_systemic_profile_pct"].get(sys_name, {})

    return jsonify({
        "prediction": {
            "lrscale_band_id": band_id,
            "lrscale_band_label": str(rec.get("pred_lrscale_label") or BAND_LABELS[band_id]),
            "expected_lrscale_0_10": round(float(rec["expected_band_score"]) * 2.5, 2),
            "band_probabilities_pct": band_probs,
        },
        "systemic_archetype": {
            "profile_id": sys_id,
            "profile_name": sys_name,
            "sys_fake_neutral_weight": round(float(rec["sys_fake_neutral_weight"]), 4),
            "fake_neutral_score": round(float(rec["fake_neutral_score"]), 4),
            "ceiling_desirability_score": round(float(rec["ceiling_desirability_score"]), 4),
        },
        "european_reference_frequencies": {
            "archetype_name": sys_name,
            "ideological_distribution_in_ess11_pct": cohort_band_dist,
        },
    })


if __name__ == "__main__":
    app.run(host="0.0.0.0", port=5000, debug=True)