from __future__ import annotations

import re
from typing import Any

import dash_bootstrap_components as dbc
import pandas as pd
import plotly.graph_objects as go
from dash import dcc, html
from PIL import Image

from services.artifacts import CM_IMG_PATH
from services.duck_queries import fetch_ablation_and_audits

_CM_PIL_IMAGE = Image.open(CM_IMG_PATH) if CM_IMG_PATH.exists() else None

ABLATION_COL_MAP_ES_TO_EN: dict[str, str] = {
    "ID_Exp": "Exp_ID",
    "Hipotesis_Rol": "Hypothesis_Role",
    "Imputacion_train_idx": "Imputation_train_idx",
    "Matriz_Features": "Feature_Matrix",
    "Balanceo_Geometria_train_idx": "Balancing_Geometry_train_idx",
    "Estimador_Ajuste": "Estimator_Tuning",
    "Metricas_Contraste_Validacion": "Validation_Contrast_Metrics",
    "Results": "Results",
    "Interpretation": "Interpretation",
}


def _norm_ws(text: str) -> str:
    return re.sub(r"\s+", " ", text).strip()


_RAW_EXACT_ES_TO_EN: dict[str, str] = {
    # Hypothesis_Role
    "H0 Bayesiana (Suelo probabilístico) [L5.0]": "Bayesian H0 (Probabilistic Floor) [L5.0]",
    "Baseline Crudo (Referencia sin FE) [L5.0]": "Raw Baseline (No-FE Reference) [L5.0]",
    "Ablación Imputación (Control calidad datos) [L5.0]": "Imputation Ablation (Data Quality Control) [L5.0]",
    "Ablación H1-A (Señal de evasión y routing) [L5.1]": "H1-A Ablation (Evasion & Routing Signal) [L5.1]",
    "Ablación H1-B (Disonancia + SVC Z_sys + Falso-Refugio) [L5.2]": "H1-B Ablation (Dissonance + Z_sys SVC + Fake-Refuge) [L5.2]",
    "Ablación H1-C (Agregación continua y umbrales ordinales) [L5.3]": "H1-C Ablation (Continuous Aggregation & Ordinal Thresholds) [L5.3]",
    "H1 Semántico Completo (Validación pura del FE) [L5.3]": "Full Semantic H1 (Pure FE Validation) [L5.3]",
    "Ablación Geométrica (Oversampling + Topología) [L5.3]": "Geometric Ablation (Oversampling + Topology) [L5.3]",
    "H1 Optimizado (Techo de producción dual) [L5.3]": "Optimized H1 (Dual Production Ceiling) [L5.3]",
    # Imputation_train_idx
    "1 (Marginal ponderada rngpond / mediana por bloque)": "1 (Weighted marginal rngpond / block median)",
    "2 (Hot-Deck estratificado por ecogroupfc + perfil)": "2 (Hot-Deck stratified by ecogroupfc + profile)",
    "3 (MICE / IterativeImputer) vs. 2 (Hot-Deck)": "3 (MICE / IterativeImputer) vs. 2 (Hot-Deck)",
    "Ganador de E2 (2 o 3)": "Winner of E2 (2 or 3)",
    # Feature_Matrix
    "Crudas base (_comp + _triv seleccionadas) tras pasar 66/77/88/99 a NaN": "Raw base (_comp + _triv selected) after mapping 66/77/88/99 to NaN",
    "Crudas base (idénticas a E0)": "Raw base (identical to E0)",
    "Crudas base (idénticas a E1)": "Raw base (identical to E1)",
    "Crudas base + Contadores No-Respuesta (*_in) + Banderas (*_route66)": "Raw base + Non-Response Counters (*_in) + Flags (*_route66)",
    "E3 + Disparidad (*_gr) + Probabilidades SVC 5-clases Z_sys + Riesgo Falso-Refugio (_comp vs _triv)": "E3 + Disparity (*_gr) + 5-Class Z_sys SVC Probabilities + Fake-Refuge Risk (_comp vs _triv)",
    "E4 + Medias continuas (*_mean) + Ordinal 3 niveles (*_ord: 0-4, 5, 6-10) + ecogroupfc": "E4 + Continuous Means (*_mean) + 3-Tier Ordinal (*_ord: 0-4, 5, 6-10) + ecogroupfc",
    "Crudas + Full FE Semántico ganador (E3-E5)": "Raw + Winning Full Semantic FE (E3-E5)",
    "Full FE Semántico (E6 escalado con RobustScaler en continuas)": "Full Semantic FE (E6 scaled with RobustScaler on continuous vars)",
    "Set ganador de E6/E7 (poda con Permutation Importance <= 0)": "Winning set from E6/E7 (pruned with Permutation Importance <= 0)",
    # Balancing_Geometry_train_idx
    "0 (Ninguno - distribución natural intacta)": "0 (None - intact natural distribution)",
    "0 (Ninguno)": "0 (None)",
    "2 (SMOTE) vs. 6 (SMOTE +2 + cKDTree +4)": "2 (SMOTE) vs. 6 (SMOTE +2 + cKDTree +4)",
    "Ganador de E7 (0, 2 o 6)": "Winner of E7 (0, 2 or 6)",
    # Estimator_Tuning
    "CategoricalNB / GaussianNB (suelo de verosimilitud)": "CategoricalNB / GaussianNB (likelihood floor)",
    "Estimador Base (LightGBM / RandomForest sin tuning)": "Base Estimator (untuned LightGBM / RandomForest)",
    "Estimador Base (sin tuning)": "Base Estimator (untuned)",
    "Estimador Base + RBF-SVC(Z_sys) ajustado en train_idx": "Base Estimator + RBF-SVC(Z_sys) fitted on train_idx",
    "Estimador Tuneado (Optuna: Clasificador calibrado + Regresor continuo Huber/Ordinal)": "Tuned Estimator (Optuna: Calibrated Classifier + Huber/Ordinal Continuous Regressor)",
    # Validation_Contrast_Metrics
    "Fija Log-Loss, Brier Score y ROC-AUC OVR base sin interacciones.": "Sets baseline Log-Loss, Brier Score, and ROC-AUC OVR without interactions.",
    "Fija F1-Macro, Balanced Accuracy, ROC-AUC OVR y E[y] MAE de referencia.": "Sets reference F1-Macro, Balanced Accuracy, ROC-AUC OVR, and E[y] MAE.",
    "Compara E2 vs E1 (Wilcoxon pareado); el ganador fija impute_flag para E3-E8.": "Compares E2 vs E1 (paired Wilcoxon); winner locks impute_flag for E3-E8.",
    "Evalúa si contar evasiones (7/8/9) y routing (6/66) mejora F1-Macro/AUC frente a E2.": "Evaluates whether counting evasions (7/8/9) and routing (6/66) improves F1-Macro/AUC over E2.",
    "Comprueba si la disonancia interna y el perfil sistémico rompen empates del punto neutro 5.": "Tests whether internal dissonance and systemic profile break midpoint-5 ties.",
    "Verifica el aporte no lineal de aislar el 5 exacto y el contexto macro-económico.": "Verifies the non-linear contribution of isolating exact midpoint 5 and macro-economic context.",
    "Prueba formal de H1: Wilcoxon pareado (p < 0.05) en GroupKFold entre E6 y E1.": "Formal H1 test: paired Wilcoxon (p < 0.05) in GroupKFold between E6 and E1.",
    "Mide en test real (synth_flag == 0) si cKDTree limpia fronteras sintéticas sin sobreajustar.": "Measures on real test rows (synth_flag == 0) whether cKDTree cleans synthetic boundaries without overfitting.",
    "Separa ganancia del algoritmo (E8 - E7) vs ganancia de ingeniería de datos (E7 - E1).": "Separates algorithm gain (E8 - E7) vs. feature engineering gain (E7 - E1).",
}

ABLATION_EXACT_ES_TO_EN: dict[str, str] = {
    _norm_ws(k): v for k, v in _RAW_EXACT_ES_TO_EN.items()
}

# Reemplazos de fragmentos frecuentes en español cuando la frase varía ligeramente
_FRAGMENT_REPLACEMENTS: list[tuple[re.Pattern[str], str]] = [
    (re.compile(r"\bGanador de E2\b", re.IGNORECASE), "Winner of E2"),
    (re.compile(r"\bGanador de E7\b", re.IGNORECASE), "Winner of E7"),
    (re.compile(r"\bCrudas base\b", re.IGNORECASE), "Raw base"),
    (re.compile(r"\bidénticas a\b", re.IGNORECASE), "identical to"),
    (re.compile(r"\bEstimador Base\b", re.IGNORECASE), "Base Estimator"),
    (re.compile(r"\bEstimador Tuneado\b", re.IGNORECASE), "Tuned Estimator"),
    (re.compile(r"\bsin tuning\b", re.IGNORECASE), "untuned"),
    (re.compile(r"\bNinguno\b", re.IGNORECASE), "None"),
    (re.compile(r"\bSuelo probabilístico\b", re.IGNORECASE), "Probabilistic Floor"),
    (re.compile(r"\bBaseline Crudo\b", re.IGNORECASE), "Raw Baseline"),
    (re.compile(r"\bReferencia sin FE\b", re.IGNORECASE), "No-FE Reference"),
    (re.compile(r"\bAblación\b", re.IGNORECASE), "Ablation"),
    (re.compile(r"\bImputación\b", re.IGNORECASE), "Imputation"),
    (re.compile(r"\bSemántico\b", re.IGNORECASE), "Semantic"),
    (re.compile(r"\bGeométrica\b", re.IGNORECASE), "Geometric"),
    (re.compile(r"\bOptimizado\b", re.IGNORECASE), "Optimized"),
    (re.compile(r"\bWilcoxon pareado\b", re.IGNORECASE), "paired Wilcoxon"),
]


def _translate_cell_to_en(val: Any) -> Any:
    if not isinstance(val, str):
        return val
    s = _norm_ws(val)
    if not s:
        return val

    # 1. Coincidencia exacta normalizada
    if s in ABLATION_EXACT_ES_TO_EN:
        return ABLATION_EXACT_ES_TO_EN[s]

    # 2. Reemplazo de fragmentos en español si hubo variación menor
    out = s
    changed = False
    for pattern, repl in _FRAGMENT_REPLACEMENTS:
        new_out, n_subs = pattern.subn(repl, out)
        if n_subs > 0:
            out = new_out
            changed = True

    return _norm_ws(out) if changed else s


def _localize_ablation_df(df: pd.DataFrame) -> pd.DataFrame:
    if df.empty:
        return df
    out = df.copy()
    for col in out.columns:
        if out[col].dtype == object or pd.api.types.is_string_dtype(out[col]):
            out[col] = out[col].map(_translate_cell_to_en)
    return out.rename(columns={k: v for k, v in ABLATION_COL_MAP_ES_TO_EN.items() if k in out.columns})


def layout() -> html.Div:
    audits = fetch_ablation_and_audits()
    ablation_rows = audits.get("ablation_chart", [])
    golden_rows = audits.get("golden_rules", [])
    wilcoxon_rows = audits.get("wilcoxon_audit", [])

    df_abl = _localize_ablation_df(pd.DataFrame(ablation_rows))
    fig_abl = go.Figure()
    if not df_abl.empty:
        exp_col = next(
            (c for c in ["Exp_ID", "Experiment_ID", "ID_Exp", "stage", "experiment", "id"] if c in df_abl.columns),
            df_abl.columns[0],
        )
        metric_col = next(
            (c for c in df_abl.columns if any(k in c.lower() for k in ("auc", "f1", "acc", "score"))),
            None,
        )
        if metric_col:
            y_vals = pd.to_numeric(df_abl[metric_col], errors="coerce")
            if y_vals.notna().any():
                fig_abl.add_trace(
                    go.Bar(
                        x=df_abl[exp_col].astype(str),
                        y=y_vals,
                        marker_color="#6366f1",
                        name=metric_col,
                    )
                )
    fig_abl.update_layout(
        template="plotly_dark",
        title="Ablation Ladder Progression (E0 → E8)",
        height=340,
        margin=dict(l=40, r=20, t=45, b=40),
    )

    ablation_table = (
        dbc.Table.from_dataframe(
            df_abl,
            striped=True,
            bordered=True,
            hover=True,
            responsive=True,
            className="table-dark table-sm align-middle mb-0",
        )
        if not df_abl.empty
        else dbc.Alert("No ablation rows found in DuckDB.", color="secondary")
    )

    golden_items = []
    for idx, g in enumerate(golden_rows):
        rule_id = str(g.get("rule_id") or g.get("ID_Rule") or f"GR-{idx + 1:02d}")
        status_txt = str(g.get("status") or "PASS")
        is_pass = status_txt.strip().upper().startswith(("PASS", "OK", "TRUE"))
        detail = " · ".join(
            f"{k}: {v}"
            for k, v in g.items()
            if k not in {"rule_id", "ID_Rule", "status"} and v not in (None, "")
        )
        golden_items.append(
            dbc.ListGroupItem(
                [
                    html.Div(
                        [
                            html.Span(rule_id, className="font-monospace fw-bold me-2"),
                            dbc.Badge(status_txt, color="success" if is_pass else "danger"),
                        ],
                        className="d-flex justify-content-between align-items-center",
                    ),
                    html.Small(detail, className="text-muted d-block mt-1") if detail else None,
                ],
                className="bg-dark text-light border-secondary",
            )
        )

    wilcoxon_items = []
    for idx, w in enumerate(wilcoxon_rows):
        label = str(w.get("contrast") or w.get("l5_sublayer") or f"Test #{idx + 1}")
        summary = " · ".join(
            f"{k}: {v}"
            for k, v in w.items()
            if k not in {"contrast", "l5_sublayer"} and v not in (None, "")
        )
        wilcoxon_items.append(
            dbc.ListGroupItem(
                [
                    html.Div(label, className="fw-semibold small"),
                    html.Small(summary, className="text-muted d-block mt-1") if summary else None,
                ],
                className="bg-dark text-light border-secondary",
            )
        )

    return html.Div([
        dbc.Card(
            dbc.CardBody([
                html.H5("Ablation Ladder (E0 → E8)", className="text-info mb-3"),
                ablation_table,
            ]),
            className="mb-4 border-secondary",
        ),
        dbc.Card(
            dbc.CardBody([
                html.H5("Certified Out-of-Fold Confusion Matrices (5-Band Ideology × Systemic Archetype)", className="text-info mb-2"),
                html.P(
                    "Rendered directly from PIL image artifact; inspect full resolution if needed.",
                    className="text-muted small mb-3",
                ),
                html.Img(
                    src=_CM_PIL_IMAGE,
                    style={"width": "100%", "height": "auto", "borderRadius": "8px"},
                )
                if _CM_PIL_IMAGE is not None
                else dbc.Alert("Confusion matrix PNG not found on disk.", color="danger"),
            ]),
            className="mb-4 border-secondary",
        ),
        dbc.Row([
            dbc.Col(
                dbc.Card(
                    dbc.CardBody([
                        html.H5("Golden Rules Audit (GR-01 .. GR-08)", className="text-info mb-3"),
                        dbc.ListGroup(golden_items, flush=True)
                        if golden_items
                        else html.P("No golden rule checks persisted.", className="text-muted small mb-0"),
                    ])
                ),
                md=6,
                className="mb-3",
            ),
            dbc.Col(
                dbc.Card(
                    dbc.CardBody([
                        html.H5("Wilcoxon Signed-Rank Tests (n = 9 Folds)", className="text-info mb-3"),
                        dbc.ListGroup(wilcoxon_items, flush=True)
                        if wilcoxon_items
                        else html.P("No Wilcoxon audit records persisted.", className="text-muted small mb-0"),
                    ])
                ),
                md=6,
                className="mb-3",
            ),
        ]),
    ])
