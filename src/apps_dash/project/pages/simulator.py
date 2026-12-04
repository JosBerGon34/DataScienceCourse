from __future__ import annotations

from typing import Any

import dash_bootstrap_components as dbc
import numpy as np
import pandas as pd
import plotly.graph_objects as go
from dash import ALL, Input, Output, State, callback, dcc, html

from services.artifacts import REGISTRY
from services.duck_queries import BAND_LABELS, SYS_PROFILE_MAP, VARIABLE_CATALOG

COMP_ITEMS: list[dict[str, Any]] = [
    {
        "name": "stfgov",
        "label": "Satisfaction with national government",
        "min": 0,
        "max": 10,
        "min_l": "0 = Extremely dissatisfied",
        "max_l": "10 = Extremely satisfied",
    },
    {
        "name": "trstprt",
        "label": "Trust in political parties",
        "min": 0,
        "max": 10,
        "min_l": "0 = No trust at all",
        "max_l": "10 = Complete trust",
    },
    {
        "name": "imdfetn",
        "label": "Allow immigrants of different race/ethnicity",
        "min": 1,
        "max": 4,
        "min_l": "1 = Allow many",
        "max_l": "4 = Allow none",
    },
    {
        "name": "impcntr",
        "label": "Allow immigrants from poorer countries",
        "min": 1,
        "max": 4,
        "min_l": "1 = Allow many",
        "max_l": "4 = Allow none",
    },
    {
        "name": "imbgeco",
        "label": "Immigration good/bad for economy",
        "min": 0,
        "max": 10,
        "min_l": "0 = Bad for economy",
        "max_l": "10 = Good for economy",
    },
    {
        "name": "imwbcnt",
        "label": "Immigrants make country worse/better",
        "min": 0,
        "max": 10,
        "min_l": "0 = Worse place",
        "max_l": "10 = Better place",
    },
    {
        "name": "gincdif",
        "label": "Gov should reduce income differences",
        "min": 1,
        "max": 5,
        "min_l": "1 = Agree strongly",
        "max_l": "5 = Disagree strongly",
    },
    {
        "name": "lrnobed",
        "label": "Obedience & respect for authority",
        "min": 1,
        "max": 6,
        "min_l": "1 = Very much like me",
        "max_l": "6 = Not like me at all",
    },
    {
        "name": "hmsacld",
        "label": "Gay & lesbian couples right to adopt",
        "min": 1,
        "max": 5,
        "min_l": "1 = Agree strongly",
        "max_l": "5 = Disagree strongly",
    },
]

TRIV_ITEMS: list[dict[str, Any]] = [
    {
        "name": "crmvct",
        "label": "Victim of burglary/assault",
        "min": 1,
        "max": 2,
        "min_l": "1 = Yes",
        "max_l": "2 = No",
    },
    {
        "name": "aesfdrk",
        "label": "Safety walking alone after dark",
        "min": 1,
        "max": 4,
        "min_l": "1 = Very safe",
        "max_l": "4 = Very unsafe",
    },
    {
        "name": "health",
        "label": "Subjective general health",
        "min": 1,
        "max": 5,
        "min_l": "1 = Very good",
        "max_l": "5 = Very bad",
    },
]

ZSYS_ITEMS: list[dict[str, Any]] = [
    {
        "name": "stfdem",
        "label": "Satisfaction with democracy",
        "min": 0,
        "max": 10,
        "min_l": "0 = Extremely dissatisfied",
        "max_l": "10 = Extremely satisfied",
    },
    {
        "name": "trstlgl",
        "label": "Trust in the legal system",
        "min": 0,
        "max": 10,
        "min_l": "0 = No trust at all",
        "max_l": "10 = Complete trust",
    },
    {
        "name": "psppsgva",
        "label": "System lets people have a say",
        "min": 1,
        "max": 5,
        "min_l": "1 = Not at all",
        "max_l": "5 = A great deal",
    },
    {
        "name": "psppipla",
        "label": "People can influence politics",
        "min": 1,
        "max": 5,
        "min_l": "1 = Not at all",
        "max_l": "5 = A great deal",
    },
    {
        "name": "vote",
        "label": "Voted last national election",
        "min": 1,
        "max": 3,
        "min_l": "1 = Yes",
        "max_l": "3 = Not eligible",
    },
    {
        "name": "clsprty",
        "label": "Feel closer to a party",
        "min": 1,
        "max": 2,
        "min_l": "1 = Yes",
        "max_l": "2 = No",
    },
    {
        "name": "polintr",
        "label": "Interest in politics",
        "min": 1,
        "max": 4,
        "min_l": "1 = Very interested",
        "max_l": "4 = Not at all interested",
    },
    {
        "name": "bctprd",
        "label": "Boycotted products (12m)",
        "min": 1,
        "max": 2,
        "min_l": "1 = Yes",
        "max_l": "2 = No",
    },
    {
        "name": "ipfrule",
        "label": "Important to follow rules",
        "min": 1,
        "max": 6,
        "min_l": "1 = Very much like me",
        "max_l": "6 = Not like me at all",
    },
    {
        "name": "ipcrtiv",
        "label": "Important to think new ideas",
        "min": 1,
        "max": 6,
        "min_l": "1 = Very much like me",
        "max_l": "6 = Not like me at all",
    },
    {
        "name": "impdiff",
        "label": "Important to try new things",
        "min": 1,
        "max": 6,
        "min_l": "1 = Very much like me",
        "max_l": "6 = Not like me at all",
    },
]

BIBLIOGRAPHY_CARD = dbc.Card(
    dbc.CardBody(
        [
            html.H5("Bibliography & ESS11 References", className="text-info mb-2"),
            html.Ul(
                [
                    html.Li(
                        "European Social Survey Round 11 (ESS11) — Survey design weights (anweight) and cross-national coding protocols."
                    ),
                    html.Li(
                        "Disjoint Z_sys (11 systemic variables) vs. X_core (9 _comp + 3 _triv) feature architecture and 5-class RBF-SVC archetypes."
                    ),
                    html.Li(
                        "9-fold country-grouped validation (StratifiedGroupKFold) and 5-band ideological inference (lrscale_band)."
                    ),
                ],
                className="small text-muted mb-0",
            ),
        ]
    ),
    className="mb-4 border-secondary",
)


def _default_val(item: dict[str, Any]) -> int:
    return int(round((item["min"] + item["max"]) / 2))


def _render_slider_items(
    items: list[dict[str, Any]],
    prefix: str,
    allow_skip: bool = False,
) -> list[html.Div]:
    cat_map = {c["var_name"]: c for c in VARIABLE_CATALOG}
    blocks: list[html.Div] = []
    for item in items:
        v = item["name"]
        m = cat_map.get(v, {})
        mn = int(item["min"])
        mx = int(item["max"])
        mid = _default_val(item)
        min_txt = m.get("min_label") or item["min_l"]
        max_txt = m.get("max_label") or item["max_l"]
        marks = (
            {k: str(k) for k in range(mn, mx + 1)}
            if (mx - mn) <= 10
            else {mn: str(mn), mid: str(mid), mx: str(mx)}
        )

        extra = []
        if allow_skip:
            extra.append(
                dbc.Checklist(
                    id={"type": f"sim-skip-{prefix}", "var": v},
                    options=[{"label": " Skip (live Hot-Deck / NaN)", "value": "skip"}],
                    value=[],
                    inline=True,
                    className="mt-2 small text-muted",
                )
            )

        blocks.append(
            html.Div(
                [
                    html.Div(
                        [
                            html.Strong(f"{v} — {item['label']}", className="text-info small"),
                        ],
                        className="mb-1",
                    ),
                    dcc.Slider(
                        id={"type": f"sim-slider-{prefix}", "var": v},
                        min=mn,
                        max=mx,
                        step=1,
                        value=mid,
                        marks=marks,
                        tooltip={"placement": "top", "always_visible": False},
                    ),
                    html.Div(
                        [
                            html.Small(min_txt, className="text-muted"),
                            html.Small(max_txt, className="text-muted"),
                        ],
                        className="d-flex justify-content-between mt-1",
                    ),
                    *extra,
                ],
                className="mb-3 p-3 border border-secondary rounded bg-dark",
            )
        )
    return blocks


def layout() -> html.Div:
    return html.Div(
        [
            dbc.Row(
                [
                    dbc.Col(
                        [
                            dbc.Card(
                                dbc.CardBody(
                                    [
                                        html.H5(
                                            "Economic Context (Radial Cluster Selector)",
                                            className="text-info mb-2",
                                        ),
                                        html.Small(
                                            "Select country economic tier (ecogroupfc):",
                                            className="text-muted d-block mb-2",
                                        ),
                                        dbc.RadioItems(
                                            id="sim-ecogroupfc-radio",
                                            options=[
                                                {"label": " Poor (0 — Lower-income tier)", "value": 0},
                                                {"label": " Mid (1 — Middle-income tier)", "value": 1},
                                                {"label": " Rich (2 — High-income tier)", "value": 2},
                                            ],
                                            value=1,
                                            inline=True,
                                            inputClassName="btn-check",
                                            labelClassName="btn btn-outline-info btn-sm me-2 mb-1",
                                            labelCheckedClassName="active",
                                        ),
                                    ]
                                ),
                                className="mb-4 border-secondary",
                            ),
                            dbc.Card(
                                dbc.CardBody(
                                    [
                                        html.H5(
                                            "Attitudinal Predictors (_comp)",
                                            className="text-info mb-3",
                                        ),
                                        *_render_slider_items(COMP_ITEMS, "comp", allow_skip=False),
                                    ]
                                ),
                                className="mb-4 border-secondary",
                            ),
                            BIBLIOGRAPHY_CARD,
                        ],
                        md=6,
                    ),
                    dbc.Col(
                        [
                            dbc.Card(
                                dbc.CardBody(
                                    [
                                        html.H5(
                                            "Biographical Anchors (_triv)",
                                            className="text-info mb-3",
                                        ),
                                        *_render_slider_items(TRIV_ITEMS, "triv", allow_skip=False),
                                    ]
                                ),
                                className="mb-4 border-secondary",
                            ),
                            dbc.Card(
                                dbc.CardBody(
                                    [
                                        html.H5("Systemic Axis (Z_sys)", className="text-info mb-3"),
                                        *_render_slider_items(ZSYS_ITEMS, "zsys", allow_skip=True),
                                        dbc.Button(
                                            "Run Prediction",
                                            id="sim-run-btn",
                                            color="primary",
                                            className="w-100 mt-2",
                                            n_clicks=0,
                                        ),
                                    ]
                                ),
                                className="mb-4 border-secondary",
                            ),
                            dbc.Card(
                                dbc.CardBody(
                                    [
                                        html.H5(
                                            "Prediction & Archetype Audit",
                                            className="text-info mb-3",
                                        ),
                                        html.Div(
                                            id="sim-result-panel",
                                            children=[
                                                html.P(
                                                    "Adjust the sliders and press Run Prediction.",
                                                    className="text-muted small mb-0",
                                                )
                                            ],
                                        ),
                                    ]
                                ),
                                className="border-secondary",
                            ),
                        ],
                        md=6,
                    ),
                ]
            ),
        ]
    )


@callback(
    Output("sim-result-panel", "children"),
    Input("sim-run-btn", "n_clicks"),
    State("sim-ecogroupfc-radio", "value"),
    State({"type": "sim-slider-comp", "var": ALL}, "value"),
    State({"type": "sim-slider-comp", "var": ALL}, "id"),
    State({"type": "sim-slider-triv", "var": ALL}, "value"),
    State({"type": "sim-slider-triv", "var": ALL}, "id"),
    State({"type": "sim-slider-zsys", "var": ALL}, "value"),
    State({"type": "sim-slider-zsys", "var": ALL}, "id"),
    State({"type": "sim-skip-zsys", "var": ALL}, "value"),
    prevent_initial_call=True,
)
def run_slider_simulation(
    _n_clicks: int,
    eco_val: int,
    comp_vals: list[Any],
    comp_ids: list[dict],
    triv_vals: list[Any],
    triv_ids: list[dict],
    zsys_vals: list[Any],
    zsys_ids: list[dict],
    zsys_skips: list[list[str]],
):
    row: dict[str, Any] = {"ecogroupfc": int(eco_val if eco_val is not None else 1)}
    for val, meta_id in zip(comp_vals or [], comp_ids or []):
        row[meta_id["var"]] = float(val) if val is not None else np.nan
    for val, meta_id in zip(triv_vals or [], triv_ids or []):
        row[meta_id["var"]] = float(val) if val is not None else np.nan

    skip_list = zsys_skips or [[] for _ in (zsys_ids or [])]
    for val, meta_id, sk in zip(zsys_vals or [], zsys_ids or [], skip_list):
        is_skipped = isinstance(sk, list) and ("skip" in sk)
        row[meta_id["var"]] = np.nan if (is_skipped or val is None) else float(val)

    df_in = pd.DataFrame([row])
    pipe = REGISTRY.pipeline

    if pipe is not None and hasattr(pipe, "predict_with_audit"):
        try:
            out = pipe.predict_with_audit(df_in)
            rec = (
                out.iloc[0].to_dict()
                if hasattr(out, "iloc")
                else (out[0] if isinstance(out, list) else dict(out))
            )
            pred_band = int(rec.get("pred_lrscale_band", rec.get("lrscale_band", 2)))
            band_label = str(
                rec.get("pred_lrscale_label") or BAND_LABELS.get(pred_band, str(pred_band))
            )
            expected_score = round(float(rec.get("expected_band_score", 2.0)) * 2.5, 2)
            sys_id = int(rec.get("svc_sys_pred", 2))
            arch_name = str(
                rec.get("svc_sys_label") or SYS_PROFILE_MAP.get(sys_id, "Nihilista")
            )

            probs_dict = {
                BAND_LABELS[i]: round(float(rec.get(f"prob_band_{i}", 0.0)) * 100.0, 2)
                for i in range(5)
                if f"prob_band_{i}" in rec
            }
            fig_probs = go.Figure()
            if probs_dict:
                fig_probs.add_trace(
                    go.Bar(
                        x=list(probs_dict.keys()),
                        y=list(probs_dict.values()),
                        marker_color="#6366f1",
                    )
                )
                fig_probs.update_layout(
                    template="plotly_dark",
                    title="Predicted Band Probabilities (%)",
                    yaxis_title="Probability (%)",
                    height=260,
                    margin=dict(l=40, r=15, t=40, b=40),
                )

            return html.Div(
                [
                    html.Div(
                        [
                            dbc.Badge(f"Band: {band_label}", color="primary", className="me-2 fs-6"),
                            dbc.Badge(f"Archetype: {arch_name}", color="info", className="fs-6"),
                        ],
                        className="mb-3",
                    ),
                    html.P(f"Estimated lrscale (0–10): {expected_score}", className="fw-bold mb-1"),
                    html.P(
                        f"Fake-neutral score: {rec.get('fake_neutral_score', '—')} · Ceiling desirability: {rec.get('ceiling_desirability_score', '—')}",
                        className="text-muted small mb-3",
                    ),
                    dcc.Graph(figure=fig_probs) if probs_dict else None,
                ]
            )
        except Exception as exc:
            return dbc.Alert(f"Prediction error: {exc}", color="danger")

    non_null = int(df_in.notna().sum(axis=1).iloc[0])
    return dbc.Alert(
        f"Pipeline bundle not loaded; prepared {non_null}/{len(df_in.columns)} active inputs.",
        color="secondary",
    )