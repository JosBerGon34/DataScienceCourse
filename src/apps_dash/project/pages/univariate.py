from __future__ import annotations

import dash_bootstrap_components as dbc
import plotly.graph_objects as go
from dash import Input, Output, State, callback, dcc, html

from services.duck_queries import VARIABLE_CATALOG, fetch_univariate_stats


def _build_variable_options() -> list[dict[str, str]]:
    seen: set[str] = set()
    opts: list[dict[str, str]] = []
    for item in VARIABLE_CATALOG:
        v_name = str(item.get("var_name", "")).strip()
        if not v_name or v_name in seen:
            continue
        seen.add(v_name)
        grp = str(item.get("group", "var")).upper()
        lbl = str(item.get("label", v_name))
        opts.append({"label": f"[{grp}] {v_name} — {lbl}", "value": v_name})
    return opts


VARIABLE_OPTIONS = _build_variable_options()


def layout() -> html.Div:
    return html.Div([
        dbc.Card(
            dbc.CardBody([
                dbc.Row([
                    dbc.Col([
                        html.Label("Variable (Target, Archetype, X_core, or Z_sys)", className="small fw-semibold"),
                        dcc.Dropdown(
                            id="p2-var-dropdown",
                            options=VARIABLE_OPTIONS,
                            value="lrscale",
                            clearable=False,
                            style={"color": "#0f172a"},
                        ),
                    ], md=5, className="mb-2"),
                    dbc.Col([
                        html.Label("Economic Tier (ecogroup)", className="small fw-semibold"),
                        dcc.Dropdown(
                            id="p2-eco-dropdown",
                            options=[
                                {"label": "ALL Tiers", "value": "ALL"},
                                {"label": "Poor (Tier 0)", "value": "Poor"},
                                {"label": "Mid (Tier 1)", "value": "Mid"},
                                {"label": "Rich (Tier 2)", "value": "Rich"},
                            ],
                            value="ALL",
                            clearable=False,
                            style={"color": "#0f172a"},
                        ),
                    ], md=3, className="mb-2"),
                    dbc.Col([
                        html.Label("Country ISO-2 (or ALL)", className="small fw-semibold"),
                        dbc.InputGroup([
                            dcc.Input(
                                id="p2-cntry-input",
                                type="text",
                                value="ALL",
                                placeholder="ALL, ES, DE, BG...",
                                debounce=True,
                                className="form-control",
                            ),
                            dbc.Button("Refresh", id="p2-refresh-btn", color="primary", n_clicks=0),
                        ]),
                    ], md=4, className="mb-2"),
                ]),
                html.Div(id="p2-var-meta-strip", className="mt-2"),
            ]),
            className="mb-4 border-secondary",
        ),
        html.Div(id="p2-kpi-row", className="mb-4"),
        dbc.Card(
            dbc.CardBody([
                dcc.Graph(id="p2-histogram-graph"),
            ]),
            className="border-secondary",
        ),
    ])


@callback(
    Output("p2-var-meta-strip", "children"),
    Output("p2-kpi-row", "children"),
    Output("p2-histogram-graph", "figure"),
    Input("p2-var-dropdown", "value"),
    Input("p2-eco-dropdown", "value"),
    Input("p2-cntry-input", "value"),
    Input("p2-refresh-btn", "n_clicks"),
    State("p2-cntry-input", "value"),
)
def update_univariate_view(
    var_name: str,
    ecogroup: str,
    cntry_debounced: str,
    _n_clicks: int,
    cntry_state: str,
):
    cntry_clean = (cntry_state or cntry_debounced or "ALL").strip().upper() or "ALL"
    eco_clean = ecogroup or "ALL"
    selected_var = var_name or "lrscale"

    try:
        res = fetch_univariate_stats(
            var_name=selected_var,
            ecogroup=eco_clean,
            cntry=cntry_clean,
        )
    except Exception as exc:
        empty_fig = go.Figure().update_layout(template="plotly_dark", height=380)
        err_banner = dbc.Alert(f"Could not load univariate stats for '{selected_var}': {exc}", color="danger")
        return err_banner, html.Div(), empty_fig

    meta = res.get("meta") or {}
    stats = res.get("stats") or {}
    hist = res.get("histogram") or []
    n_valid = int(res.get("n_valid", 0))
    src_table = str(res.get("source_table") or "")

    badges = [
        dbc.Badge(f"Source table: {src_table}", color="dark", className="border border-secondary me-2"),
        dbc.Badge(f"Scale: {meta.get('min_label', 'Min')}  ↔  {meta.get('max_label', 'Max')}", color="secondary", className="me-2"),
    ]
    if meta.get("is_z_sys"):
        badges.append(
            dbc.Badge(
                f"Z_sys Isolated Axis: {meta.get('z_sys_axis', 'systemic')} (isolated from X_core predictors)",
                color="info",
            )
        )

    meta_strip = html.Div([
        html.Div(meta.get("label", selected_var), className="fw-semibold text-light mb-1"),
        html.Div(badges, className="d-flex flex-wrap gap-1"),
    ])

    kpi_specs = [
        ("Valid N", f"{n_valid:,}"),
        ("Weighted Mean", f"{stats.get('weighted_mean', '—')}"),
        ("Median", f"{stats.get('median', '—')}"),
        ("IQR", f"{stats.get('iqr', '—')}"),
        ("Weighted Std", f"{stats.get('weighted_std', '—')}"),
    ]
    kpi_cols = [
        dbc.Col(
            dbc.Card(
                dbc.CardBody([
                    html.Small(k_title, className="text-muted d-block"),
                    html.H5(k_val, className="mb-0 text-info fw-bold"),
                ], className="py-2 px-3"),
                className="border-secondary bg-dark",
            ),
            xs=6,
            md=True,
            className="mb-2",
        )
        for k_title, k_val in kpi_specs
    ]
    kpi_row = dbc.Row(kpi_cols)

    fig = go.Figure()
    if hist:
        fig.add_trace(
            go.Bar(
                x=[str(h.get("bin", "")) for h in hist],
                y=[float(h.get("weighted_pct", 0.0)) for h in hist],
                marker_color="#6366f1",
                hovertemplate="Bin: %{x}<br>Weighted %: %{y:.2f}%<extra></extra>",
            )
        )
    fig.update_layout(
        template="plotly_dark",
        title=f"Weighted Distribution — {selected_var} ({eco_clean} | {cntry_clean})",
        xaxis_title=selected_var,
        yaxis_title="Weighted Share (%)",
        height=400,
        margin=dict(l=45, r=20, t=50, b=45),
    )

    return meta_strip, kpi_row, fig