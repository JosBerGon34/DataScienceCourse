from __future__ import annotations

import dash_bootstrap_components as dbc
import pandas as pd
import plotly.graph_objects as go
from dash import html
from PIL import Image

from services.artifacts import CM_IMG_PATH
from services.duck_queries import fetch_ablation_and_audits

_CM_PIL_IMAGE = Image.open(CM_IMG_PATH) if CM_IMG_PATH.exists() else None


def layout() -> html.Div:
    audits = fetch_ablation_and_audits()
    ablation_rows = audits.get("ablation_chart", [])
    golden_rows = audits.get("golden_rules", [])
    wilcoxon_rows = audits.get("wilcoxon_audit", [])

    df_abl = pd.DataFrame(ablation_rows)
    if not df_abl.empty:
        df_abl = df_abl.rename(columns=lambda c: str(c).replace("_", " "))

    fig_abl = go.Figure()
    if not df_abl.empty:
        exp_col = next(
            (c for c in ["Exp ID", "Experiment ID", "ID Exp", "stage", "experiment", "id"] if c in df_abl.columns),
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