from __future__ import annotations

import dash_bootstrap_components as dbc
import numpy as np
import pandas as pd
import plotly.graph_objects as go
from dash import Input, Output, callback, dcc, html

from services.artifacts import DB_PATH
from services.duck_queries import (
    BAND_LABELS,
    VARIABLE_CATALOG,
    _connect_ro,
    _table_columns,
    _table_exists,
    fetch_multivariate_eda,
)


def _build_band_by_profile_fig(rows: list[dict]) -> go.Figure:
    fig = go.Figure()
    if not rows:
        fig.update_layout(
            template="plotly_dark",
            title="Ideological Bands by Systemic Archetype (No data)",
            height=450,
        )
        return fig

    df = pd.DataFrame(rows)
    pivot = df.pivot_table(
        index="profile",
        columns="band",
        values="count",
        aggfunc="sum",
        fill_value=0,
    )
    band_order = [BAND_LABELS[i] for i in sorted(BAND_LABELS.keys())]
    cols_present = [b for b in band_order if b in pivot.columns] + [
        c for c in pivot.columns if c not in band_order
    ]

    palette = ["#2563eb", "#38bdf8", "#eab308", "#f97316", "#ef4444", "#a855f7"]
    for idx, b_col in enumerate(cols_present):
        fig.add_trace(
            go.Bar(
                x=pivot.index.astype(str),
                y=pivot[b_col],
                name=str(b_col),
                marker_color=palette[idx % len(palette)],
            )
        )

    fig.update_layout(
        template="plotly_dark",
        barmode="stack",
        title="5-Band Ideological Distribution by Systemic Archetype (svc_sys_pred)",
        xaxis_title="Systemic Archetype",
        yaxis_title="Respondents (n)",
        height=450,
        margin=dict(l=55, r=30, t=55, b=55),
    )
    return fig


def _build_ecogroup_mean_fig(rows: list[dict]) -> go.Figure:
    fig = go.Figure()
    if not rows:
        fig.update_layout(
            template="plotly_dark",
            title="Mean lrscale by Economic Tier (No data)",
            height=450,
        )
        return fig

    df = pd.DataFrame(rows)
    tier_order = ["Poor", "Mid", "Rich"]
    if "eco" in df.columns:
        df["_ord"] = df["eco"].map({k: i for i, k in enumerate(tier_order)}).fillna(99)
        df = df.sort_values("_ord")

    fig.add_trace(
        go.Bar(
            x=df["eco"].astype(str) if "eco" in df.columns else df.iloc[:, 0].astype(str),
            y=pd.to_numeric(df["mean_lrscale"], errors="coerce"),
            marker_color="#10b981",
            name="Mean lrscale",
        )
    )
    fig.update_layout(
        template="plotly_dark",
        title="Weighted / Mean Left–Right Placement (lrscale) by Economic Tier",
        xaxis_title="Economic Tier (ecogroup)",
        yaxis_title="Mean lrscale (0–10)",
        height=450,
        margin=dict(l=55, r=30, t=55, b=55),
    )
    return fig


def _build_corr_heatmap(ecogroup: str, selected_vars: list[str]) -> go.Figure:
    fig = go.Figure()
    vars_clean = [v for v in (selected_vars or []) if v]
    if len(vars_clean) < 2 or not DB_PATH.exists():
        fig.update_layout(
            template="plotly_dark",
            title="Correlation Matrix (select at least 2 variables)",
            height=460,
        )
        return fig

    with _connect_ro() as con:
        if not _table_exists(con, "l8_ess11_semantic_fe"):
            fig.update_layout(
                template="plotly_dark",
                title="Table l8_ess11_semantic_fe not found",
                height=460,
            )
            return fig

        cols_map = _table_columns(con, "l8_ess11_semantic_fe")
        resolved = {v: cols_map[v.lower()] for v in vars_clean if v.lower() in cols_map}
        if len(resolved) < 2:
            fig.update_layout(
                template="plotly_dark",
                title="Insufficient matching columns in table",
                height=460,
            )
            return fig

        select_sql = ", ".join(f'"{c}" AS "{alias}"' for alias, c in resolved.items())
        where_sql = ""
        params: list = []
        if ecogroup and ecogroup != "ALL" and "ecogroup" in cols_map:
            where_sql = f'WHERE "{cols_map["ecogroup"]}" = ?'
            params.append(ecogroup)

        df_sub = con.execute(f"SELECT {select_sql} FROM l8_ess11_semantic_fe {where_sql}", params).df()

    num_df = df_sub.apply(pd.to_numeric, errors="coerce")
    corr = num_df.corr(method="spearman").dropna(how="all", axis=0).dropna(how="all", axis=1)
    if corr.empty:
        fig.update_layout(
            template="plotly_dark",
            title="No numeric overlap for correlation",
            height=460,
        )
        return fig

    fig.add_trace(
        go.Heatmap(
            z=corr.to_numpy(dtype=float),
            x=list(corr.columns),
            y=list(corr.index),
            colorscale="RdBu",
            zmin=-1.0,
            zmax=1.0,
            text=np.round(corr.to_numpy(dtype=float), 2),
            texttemplate="%{text}",
        )
    )
    fig.update_layout(
        template="plotly_dark",
        title=f"Spearman Correlation Matrix ({ecogroup or 'ALL'})",
        height=460,
        margin=dict(l=80, r=30, t=55, b=80),
    )
    return fig


def layout() -> html.Div:
    eda = fetch_multivariate_eda("ALL")
    panel_priority = [
        # Target & wellbeing
        "lrscale",
        "happy",
        # Systemic axes Z_sys
        "stfdem",
        "trstlgl",
        "lawobey",
        "vote",
        "pbldmn",
        "polintr",
        "psppsgva",
        "psppipla",
        "clsprty",
        "bctprd",
        "ipfrule",
        "ipcrtiv",
        "impdiff",
        # Attitudinal predictors _comp
        "stfgov",
        "trstprt",
        "imdfetn",
        "impcntr",
        "imbgeco",
        "imwbcnt",
        "gincdif",
        "lrnobed",
        "hmsacld",
        # Biographical & experiential anchors _triv
        "crmvct",
        "aesfdrk",
        "health",
        # Semantic composite scores
        "fake_neutral_score",
        "ceiling_desirability_score",
    ]
    catalog_names = {str(c.get("var_name", "")).strip() for c in VARIABLE_CATALOG}
    default_corr_vars = list(dict.fromkeys(v for v in panel_priority if v in catalog_names))

    all_var_opts = [
        {"label": f"{c['var_name']} — {c.get('label', c['var_name'])}", "value": c["var_name"]}
        for c in VARIABLE_CATALOG
    ]

    return html.Div([
        dbc.Card(
            dbc.CardBody([
                dbc.Row([
                    dbc.Col([
                        html.Label("Economic Tier Filter (ecogroup)", className="small fw-semibold"),
                        dcc.Dropdown(
                            id="p3-eco-dropdown",
                            options=[
                                {"label": "ALL Tiers", "value": "ALL"},
                                {"label": "Poor", "value": "Poor"},
                                {"label": "Mid", "value": "Mid"},
                                {"label": "Rich", "value": "Rich"},
                            ],
                            value="ALL",
                            clearable=False,
                            style={"color": "#0f172a"},
                        ),
                    ], md=4),
                    dbc.Col([
                        html.Label("Variables for Spearman Correlation", className="small fw-semibold"),
                        dcc.Dropdown(
                            id="p3-corr-vars",
                            options=all_var_opts,
                            value=default_corr_vars,
                            multi=True,
                            style={"color": "#0f172a"},
                        ),
                    ], md=8),
                ])
            ]),
            className="mb-4 border-secondary",
        ),
        dbc.Row([
            dbc.Col(
                dbc.Card(
                    dbc.CardBody([
                        dcc.Graph(
                            id="p3-band-profile-graph",
                            figure=_build_band_by_profile_fig(eda.get("band_by_profile", [])),
                            style={"width": "100%"},
                        )
                    ]),
                    className="border-secondary",
                ),
                md=12,
                className="mb-4",
            ),
            dbc.Col(
                dbc.Card(
                    dbc.CardBody([
                        dcc.Graph(
                            id="p3-ecogroup-graph",
                            figure=_build_ecogroup_mean_fig(eda.get("mean_by_ecogroup", [])),
                            style={"width": "100%"},
                        )
                    ]),
                    className="border-secondary",
                ),
                md=12,
                className="mb-4",
            ),
            dbc.Col(
                dbc.Card(
                    dbc.CardBody([
                        dcc.Graph(id="p3-corr-heatmap", style={"width": "100%"}),
                    ]),
                    className="border-secondary",
                ),
                md=12,
            ),
        ]),
    ])


@callback(
    Output("p3-band-profile-graph", "figure"),
    Output("p3-ecogroup-graph", "figure"),
    Output("p3-corr-heatmap", "figure"),
    Input("p3-eco-dropdown", "value"),
    Input("p3-corr-vars", "value"),
)
def update_multivariate_eda(ecogroup: str, corr_vars: list[str]):
    eco_clean = ecogroup or "ALL"
    eda = fetch_multivariate_eda(eco_clean)
    return (
        _build_band_by_profile_fig(eda.get("band_by_profile", [])),
        _build_ecogroup_mean_fig(eda.get("mean_by_ecogroup", [])),
        _build_corr_heatmap(eco_clean, corr_vars or []),
    )