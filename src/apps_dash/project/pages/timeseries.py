from __future__ import annotations

import dash_bootstrap_components as dbc
import numpy as np
import pandas as pd
import plotly.graph_objects as go
from dash import Input, Output, State, callback, dcc, html

from services.artifacts import REGISTRY

ADVERSE_EXOG_DEFAULT = {"inflation", "unemploy", "govdebt", "ginicoef"}

SHOCK_SLIDERS = [
    ("gdcapita", "GDP per capita (PPP)", -5000.0, 5000.0, 500.0),
    ("inflation", "Inflation (pp)", -10.0, 10.0, 0.5),
    ("unemploy", "Unemployment (pp)", -10.0, 10.0, 0.5),
    ("govdebt", "Government debt (% GDP)", -50.0, 50.0, 5.0),
    ("ginicoef", "Gini coefficient", -10.0, 10.0, 1.0),
]


def _quarter_labels(idx: pd.Index, fallback_len: int) -> list[str]:
    if hasattr(idx, "to_period"):
        try:
            return [f"{p.year}Q{p.quarter}" for p in idx.to_period("Q")]
        except Exception:
            pass
    try:
        dt_idx = pd.to_datetime(idx)
        return [f"{p.year}Q{p.quarter}" for p in dt_idx.to_period("Q")]
    except Exception:
        return [f"{2021 + i // 4}Q{(i % 4) + 1}" for i in range(fallback_len)]


def _build_historical_figure(ts_payload: dict, metric: str = "lrscale_wave") -> go.Figure:
    series_map = ts_payload.get("series") or {}
    fig = go.Figure()
    palette = {"DE": "#10b981", "ES": "#6366f1", "BG": "#f59e0b"}
    y_col = "happy_wave" if metric == "happy_wave" else "lrscale_wave"

    for code in ["DE", "ES", "BG"]:
        entry = series_map.get(code)
        if not entry:
            continue
        years = entry.get("years") or []
        vals = entry.get(y_col) or []
        patched = entry.get("is_patched") or [False] * len(years)
        name = entry.get("name") or code
        tier = entry.get("ecogroup") or ""
        label = f"{name} ({code} — {tier})".strip()

        fig.add_trace(
            go.Scatter(
                x=years,
                y=vals,
                mode="lines+markers",
                name=label,
                line=dict(color=palette.get(code, "#38bdf8"), width=2.5),
                marker=dict(size=7),
            )
        )

        # Resaltar observaciones cubiertas por el parche interanual de Bulgaria si existen
        p_years = [y for y, p in zip(years, patched) if p]
        p_vals = [v for v, p in zip(vals, patched) if p]
        if p_years:
            fig.add_trace(
                go.Scatter(
                    x=p_years,
                    y=p_vals,
                    mode="markers",
                    name=f"{code} Interannual Patch",
                    marker=dict(symbol="diamond", size=9, color="#f43f5e"),
                )
            )

    fig.update_layout(
        template="plotly_dark",
        title="Longitudinal Trajectories 2002–2023 (ESS1–ESS11)",
        xaxis_title="Survey Year",
        yaxis_title="Weighted Mean (0–10)",
        height=380,
        margin=dict(l=45, r=20, t=50, b=45),
    )
    return fig


def _build_spain_party_figure(ts_payload: dict) -> go.Figure | None:
    multibar = ts_payload.get("multibar_eda") or {}
    if not isinstance(multibar, dict) or not multibar:
        return None

    waves_order = ["ESS1 (2002)", "ESS6 (2012)", "ESS11 (2023)"]
    available_waves = [w for w in waves_order if w in multibar] or list(multibar.keys())
    all_parties: list[str] = []
    for w in available_waves:
        for p in (multibar[w] or {}).get("parties") or []:
            if p not in all_parties:
                all_parties.append(p)

    if not all_parties:
        return None

    fig = go.Figure()
    colors = ["#94a3b8", "#f59e0b", "#6366f1", "#10b981"]
    for idx, w_key in enumerate(available_waves):
        w_data = multibar[w_key] or {}
        p_list = w_data.get("parties") or []
        pct_list = w_data.get("vote_pct") or []
        pct_map = {str(p): float(pct) for p, pct in zip(p_list, pct_list)}
        fig.add_trace(
            go.Bar(
                x=all_parties,
                y=[pct_map.get(p, 0.0) for p in all_parties],
                name=w_key,
                marker_color=colors[idx % len(colors)],
            )
        )

    fig.update_layout(
        template="plotly_dark",
        barmode="group",
        title="Spain — Historical Party Vote Share (ESS1 / ESS6 / ESS11)",
        yaxis_title="Vote Share (%)",
        height=350,
        margin=dict(l=45, r=20, t=50, b=50),
    )
    return fig


def layout() -> html.Div:
    ts_payload = REGISTRY.get_timeseries_payload()
    party_fig = _build_spain_party_figure(ts_payload)

    slider_blocks = [
        html.Div(
            [
                html.Small(lbl, className="text-muted d-block mb-1"),
                dcc.Slider(
                    id=f"p4-shock-{key}",
                    min=mn,
                    max=mx,
                    step=st,
                    value=0.0,
                    marks=None,
                    tooltip={"placement": "bottom", "always_visible": True},
                ),
            ],
            className="mb-3",
        )
        for key, lbl, mn, mx, st in SHOCK_SLIDERS
    ]

    return html.Div([
        dbc.Card(
            dbc.CardBody([
                dbc.Row([
                    dbc.Col(html.H5("Historical Trajectories (2002–2023)", className="text-info mb-0"), md=8),
                    dbc.Col(
                        dcc.Dropdown(
                            id="p4-hist-metric",
                            options=[
                                {"label": "Left–Right Scale (lrscale_wave)", "value": "lrscale_wave"},
                                {"label": "Subjective Happiness (happy_wave)", "value": "happy_wave"},
                            ],
                            value="lrscale_wave",
                            clearable=False,
                            style={"color": "#0f172a"},
                        ),
                        md=4,
                    ),
                ], className="align-items-center mb-2"),
                dcc.Graph(id="p4-hist-graph", figure=_build_historical_figure(ts_payload, "lrscale_wave")),
            ]),
            className="mb-4 border-secondary",
        ),
        *(
            [
                dbc.Card(
                    dbc.CardBody([dcc.Graph(figure=party_fig)]),
                    className="mb-4 border-secondary",
                )
            ]
            if party_fig is not None
            else []
        ),
        dbc.Card(
            dbc.CardBody([
                html.H5(
                    "Macro shock simulator (SARIMAX) — 2023Q4 to 2024Q4 prediction",
                    className="text-info mb-1",
                ),
                html.P(
                    "Out-of-sample validation horizon (2021Q1–2024Q4, ESS11 2023–2024 window) trained on <=2020 with negative orientation on adverse macro variables before scaling.",
                    className="text-muted small mb-3",
                ),
                dbc.Row([
                    dbc.Col(
                        [
                            dbc.Row([
                                dbc.Col([
                                    html.Label("Country", className="small fw-semibold"),
                                    dcc.Dropdown(
                                        id="p4-cntry-dropdown",
                                        options=[
                                            {"label": "Germany (Rich)", "value": "DE"},
                                            {"label": "Spain (Mid)", "value": "ES"},
                                            {"label": "Bulgaria (Poor)", "value": "BG"},
                                        ],
                                        value="ES",
                                        clearable=False,
                                        style={"color": "#0f172a"},
                                    ),
                                ], md=6),
                                dbc.Col([
                                    html.Label("Target", className="small fw-semibold"),
                                    dcc.Dropdown(
                                        id="p4-target-dropdown",
                                        options=[
                                            {"label": "lrscale", "value": "lrscale"},
                                            {"label": "happy", "value": "happy"},
                                        ],
                                        value="lrscale",
                                        clearable=False,
                                        style={"color": "#0f172a"},
                                    ),
                                ], md=6),
                            ], className="mb-3"),
                            *slider_blocks,
                            dbc.Button("Zero Shocks", id="p4-zero-btn", color="secondary", outline=True, size="sm", n_clicks=0),
                        ],
                        md=4,
                        className="mb-3",
                    ),
                    dbc.Col(
                        dcc.Graph(id="p4-sarimax-graph"),
                        md=8,
                    ),
                ]),
            ]),
            className="border-secondary",
        ),
    ])


@callback(
    Output("p4-hist-graph", "figure"),
    Input("p4-hist-metric", "value"),
)
def update_historical_metric(metric: str):
    return _build_historical_figure(REGISTRY.get_timeseries_payload(), metric or "lrscale_wave")


@callback(
    Output("p4-shock-gdcapita", "value"),
    Output("p4-shock-inflation", "value"),
    Output("p4-shock-unemploy", "value"),
    Output("p4-shock-govdebt", "value"),
    Output("p4-shock-ginicoef", "value"),
    Input("p4-zero-btn", "n_clicks"),
    prevent_initial_call=True,
)
def reset_sarimax_shocks(_n_clicks: int):
    return 0.0, 0.0, 0.0, 0.0, 0.0


@callback(
    Output("p4-sarimax-graph", "figure"),
    Input("p4-cntry-dropdown", "value"),
    Input("p4-target-dropdown", "value"),
    Input("p4-shock-gdcapita", "value"),
    Input("p4-shock-inflation", "value"),
    Input("p4-shock-unemploy", "value"),
    Input("p4-shock-govdebt", "value"),
    Input("p4-shock-ginicoef", "value"),
)
def update_sarimax_forecast(
    cntry: str,
    target: str,
    s_gdp: float,
    s_inf: float,
    s_une: float,
    s_deb: float,
    s_gin: float,
):
    bundle = REGISTRY.sarimax_bundle or {}
    countries_map = bundle.get("countries") or {}
    cntry_code = (cntry or "ES").strip().upper()
    target_key = "happy" if (target or "lrscale").strip().lower() in ("happy", "happiness", "happy_wave") else "lrscale"

    fig = go.Figure()
    if cntry_code not in countries_map:
        fig.update_layout(
            template="plotly_dark",
            title=f"No SARIMAX bundle entry for {cntry_code}",
            height=400,
        )
        return fig

    c_entry = countries_map[cntry_code]
    exog_cols = bundle.get("exog_cols") or ["gdcapita", "inflation", "unemploy", "govdebt", "ginicoef"]
    adverse_cols = set(bundle.get("adverse_exog_cols") or ADVERSE_EXOG_DEFAULT)
    neg_adverse = bool(bundle.get("negative_adverse_exog", True))

    val_df: pd.DataFrame = c_entry["val_df"].copy()
    shocks = {
        "gdcapita": float(s_gdp or 0.0),
        "inflation": float(s_inf or 0.0),
        "unemploy": float(s_une or 0.0),
        "govdebt": float(s_deb or 0.0),
        "ginicoef": float(s_gin or 0.0),
    }

    for col in exog_cols:
        if col in val_df.columns:
            val_df[col] = pd.to_numeric(val_df[col], errors="coerce") + shocks.get(col, 0.0)

    exog_oriented = val_df[exog_cols].copy().astype("float64")
    if neg_adverse:
        for col in exog_cols:
            if col in adverse_cols and col in exog_oriented.columns:
                exog_oriented[col] = -exog_oriented[col]

    scaler = c_entry.get("exog_scaler")
    exog_scaled = scaler.transform(exog_oriented) if scaler is not None else exog_oriented.to_numpy()

    model_key = f"sarimax_{target_key}"
    res_fit = c_entry[model_key]
    fc = res_fit.get_forecast(steps=len(val_df), exog=exog_scaled)

    mean_fc = np.clip(np.asarray(fc.predicted_mean, dtype=float), 0.0, 10.0)
    ci = np.asarray(fc.conf_int(), dtype=float)
    ci_low = np.clip(ci[:, 0], 0.0, 10.0)
    ci_high = np.clip(ci[:, 1], 0.0, 10.0)
    periods = _quarter_labels(val_df.index, len(val_df))

    fig.add_trace(
        go.Scatter(
            x=periods,
            y=ci_high,
            mode="lines",
            line=dict(width=0),
            name="95% CI upper",
            showlegend=False,
        )
    )
    fig.add_trace(
        go.Scatter(
            x=periods,
            y=ci_low,
            mode="lines",
            line=dict(width=0),
            fill="tonexty",
            fillcolor="rgba(99, 102, 241, 0.18)",
            name="95% CI band",
        )
    )
    fig.add_trace(
        go.Scatter(
            x=periods,
            y=mean_fc,
            mode="lines+markers",
            line=dict(color="#6366f1", width=2.5),
            name="Forecast mean",
        )
    )
    fig.update_layout(
        template="plotly_dark",
        title=f"{c_entry.get('country_name', cntry_code)} ({cntry_code}) — SARIMAX ({target_key}) | 2023Q4–2024Q4",
        xaxis_title="Validation Quarter",
        yaxis_title=target_key,
        height=400,
        margin=dict(l=45, r=20, t=50, b=45),
    )
    return fig