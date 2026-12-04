from __future__ import annotations

import sys
from pathlib import Path

import dash
import dash_bootstrap_components as dbc
from dash import Input, Output, html

CURRENT_DIR = Path(__file__).resolve().parent
if str(CURRENT_DIR) not in sys.path:
    sys.path.insert(0, str(CURRENT_DIR))

from pages import audit, multivariate, overview, simulator, timeseries, univariate  # noqa: E402
from services.artifacts import REGISTRY  # noqa: E402

app = dash.Dash(
    __name__,
    external_stylesheets=[dbc.themes.SLATE],
    suppress_callback_exceptions=True,
    title="ESS11 Ideological & Systemic Archetype Explorer (Dash)",
)
server = app.server


def _status_badge(label: str, ok: bool) -> dbc.Badge:
    return dbc.Badge(
        f"{label}: {'OK' if ok else 'OFFLINE'}",
        color="success" if ok else "secondary",
        className="ms-2",
    )


navbar = dbc.Navbar(
    dbc.Container(
        [
            dbc.NavbarBrand(
                "ESS11 Ideological & Systemic Archetype Explorer · Dash",
                className="fw-bold text-info",
            ),
            html.Div(
                [
                    _status_badge("Pipeline", REGISTRY.pipeline is not None),
                    _status_badge("Timeseries", bool(REGISTRY.ts_dicts)),
                    _status_badge("SARIMAX", bool(REGISTRY.sarimax_bundle)),
                ],
                className="d-flex align-items-center flex-wrap gap-1",
            ),
        ],
        fluid=True,
    ),
    color="dark",
    dark=True,
    className="mb-3 border-bottom border-secondary",
)

app.layout = dbc.Container(
    [
        navbar,
        dbc.Tabs(
            id="dash-main-tabs",
            active_tab="overview",
            children=[
                dbc.Tab(label="0. Introduction", tab_id="overview"),
                dbc.Tab(label="1. Audit & Confusion Matrix", tab_id="audit"),
                dbc.Tab(label="2. Univariate Profiling", tab_id="univariate"),
                dbc.Tab(label="3. Multivariate EDA", tab_id="multivariate"),
                dbc.Tab(label="4. Time Series & SARIMAX", tab_id="timeseries"),
                dbc.Tab(label="5. Simulator", tab_id="simulator"),
            ],
            className="mb-4",
        ),
        html.Div(id="dash-tab-content"),
        html.Footer(
            "ESS11 Longitudinal & Ideological Archetype Explorer — Plotly Dash",
            className="py-4 text-center text-muted small",
        ),
    ],
    fluid=True,
)


@app.callback(
    Output("dash-tab-content", "children"),
    Input("dash-main-tabs", "active_tab"),
)
def render_selected_tab(active_tab: str):
    if active_tab == "audit":
        return audit.layout()
    if active_tab == "univariate":
        return univariate.layout() 
    if active_tab == "multivariate":
        return multivariate.layout()
    if active_tab == "timeseries":
        return timeseries.layout()
    if active_tab == "simulator":
        return simulator.layout()
    return overview.layout()


if __name__ == "__main__":
    app.run(host="0.0.0.0", port=8050, debug=True, use_reloader=False)