from __future__ import annotations

import json
import os
import re
from typing import Any
from urllib import error, request

import dash_bootstrap_components as dbc
import numpy as np
import pandas as pd
import plotly.graph_objects as go
from dash import ALL, Input, Output, State, callback, ctx, dcc, html

from services.artifacts import REGISTRY
from services.duck_queries import (
    BAND_LABELS,
    SYS_PROFILE_MAP,
    VARIABLE_CATALOG,
    compute_profile_densities,
)


def _resolve_fastapi_profile_url() -> str:
    explicit = os.getenv("FASTAPI_PROFILE_URL", "").strip()
    if explicit:
        # Toma solo hasta el primer salto de línea por si el entorno venía pegado
        first_line = explicit.splitlines()[0].strip().strip('"').strip("'")
        if first_line:
            return first_line.rstrip("/")
    port = os.getenv("APP_PORT", "8000").strip() or "8000"
    host = os.getenv("FASTAPI_HOST", "localhost").strip() or "localhost"
    if host == "0.0.0.0":
        host = "localhost"
    return f"http://{host}:{port}/api/v1/profile-package"


FASTAPI_PROFILE_URL: str = _resolve_fastapi_profile_url()

ECO_CLUSTERS: dict[int, dict[str, Any]] = {
    0: {
        "key": "Poor",
        "label": "Poor (0 — Lower-income tier)",
        "color": "#22c55e",
        "countries": ["BG", "EE", "GR", "HR", "HU", "LV", "ME", "PT", "RS", "UA"],
    },
    1: {
        "key": "Mid",
        "label": "Mid (1 — Middle-income tier)",
        "color": "#ef4444",
        "countries": ["CY", "ES", "FR", "GB", "IL", "IT", "LT", "PL", "SI", "SK"],
    },
    2: {
        "key": "Rich",
        "label": "Rich (2 — High-income tier)",
        "color": "#854d0e",
        "countries": ["AT", "BE", "CH", "DE", "FI", "IE", "IS", "NL", "NO", "SE"],
    },
}

ALL_ESS11_ISO2: list[str] = sorted(
    {c for info in ECO_CLUSTERS.values() for c in info["countries"]}
)

COUNTRY_TO_ECO: dict[str, int] = {
    c: eco_id
    for eco_id, info in ECO_CLUSTERS.items()
    for c in info["countries"]
}

ARCHETYPE_DESCRIPTIONS: dict[str, str] = {
    "Prosistema_Plus": "High institutional trust and system responsiveness; tends toward clearer ideological alignment.",
    "Prosistema_Minus": "Moderate institutional attachment with strong midpoint clustering and lower extreme tail recall.",
    "Nihilista": "Low systemic attachment/engagement; high propensity toward midpoint refuge (band 2) and neutral responses.",
    "Disruptor": "Anti-systemic or non-conformist profile with elevated ideological polarization toward outer bands.",
    "Anomalo_Indeterminado": "Low-confidence / borderline systemic classification (max posterior probability below threshold).",
}

EDUCATION_OPTIONS: list[dict[str, str]] = [
    {"label": "No Formal Education", "value": "no_studies"},
    {"label": "Lower Secondary (ESO)", "value": "eso"},
    {"label": "Intermediate Vocational", "value": "vocational_mid"},
    {"label": "Upper Secondary / High Vocational", "value": "bachiller_vocational_high"},
    {"label": "Bachelor / University Degree", "value": "degree"},
    {"label": "Doctorate (PhD)", "value": "doctorate"},
]

GENDER_OPTIONS: list[dict[str, str]] = [
    {"label": "Male", "value": "male"},
    {"label": "Female", "value": "female"},
]

TRIV_ITEMS: list[dict[str, Any]] = [
    {"name": "crmvct", "label": "Crime victim", "min": 1, "max": 2, "min_l": "1=Yes", "max_l": "2=No", "desc": "Burglary/assault anchor"},
    {"name": "aesfdrk", "label": "Safety after dark", "min": 1, "max": 4, "min_l": "1=Safe", "max_l": "4=Unsafe", "desc": "Street safety anchor"},
    {"name": "health", "label": "General health", "min": 1, "max": 5, "min_l": "1=Good", "max_l": "5=Bad", "desc": "Subjective health anchor"},
]

COMP_ITEMS: list[dict[str, Any]] = [
    {"name": "stfgov", "label": "Gov satisfaction", "min": 0, "max": 10, "min_l": "0=Low", "max_l": "10=High", "desc": "National gov satisfaction"},
    {"name": "trstprt", "label": "Trust parties", "min": 0, "max": 10, "min_l": "0=None", "max_l": "10=Full", "desc": "Trust in political parties"},
    {"name": "imdfetn", "label": "Ethnic immig", "min": 1, "max": 4, "min_l": "1=Many", "max_l": "4=None", "desc": "Different race/ethnicity"},
    {"name": "impcntr", "label": "Poorer immig", "min": 1, "max": 4, "min_l": "1=Many", "max_l": "4=None", "desc": "Poorer countries outside EU"},
    {"name": "imbgeco", "label": "Immig economy", "min": 0, "max": 10, "min_l": "0=Bad", "max_l": "10=Good", "desc": "Economic impact of immig"},
    {"name": "imwbcnt", "label": "Immig place", "min": 0, "max": 10, "min_l": "0=Worse", "max_l": "10=Better", "desc": "Country place impact"},
    {"name": "gincdif", "label": "Income gap", "min": 1, "max": 5, "min_l": "1=Agree", "max_l": "5=Disagree", "desc": "Reduce income inequality"},
    {"name": "lrnobed", "label": "Obey authority", "min": 1, "max": 6, "min_l": "1=Like me", "max_l": "6=Unlike", "desc": "Respect for authority"},
    {"name": "hmsacld", "label": "Same-sex adopt", "min": 1, "max": 5, "min_l": "1=Agree", "max_l": "5=Disagree", "desc": "Adoption rights for couples"},
]

ZSYS_ITEMS: list[dict[str, Any]] = [
    {"name": "stfdem", "label": "Democracy sat", "min": 0, "max": 10, "min_l": "0=Low", "max_l": "10=High", "desc": "Satisfaction with democracy"},
    {"name": "trstlgl", "label": "Trust legal", "min": 0, "max": 10, "min_l": "0=None", "max_l": "10=Full", "desc": "Trust in legal system"},
    {"name": "psppsgva", "label": "System say", "min": 1, "max": 5, "min_l": "1=None", "max_l": "5=A lot", "desc": "System lets people have say"},
    {"name": "psppipla", "label": "Influence pol", "min": 1, "max": 5, "min_l": "1=None", "max_l": "5=A lot", "desc": "People can influence politics"},
    {"name": "vote", "label": "Voted last", "min": 1, "max": 3, "min_l": "1=Yes", "max_l": "3=No elig", "desc": "Last national election vote"},
    {"name": "clsprty", "label": "Close to party", "min": 1, "max": 2, "min_l": "1=Yes", "max_l": "2=No", "desc": "Partisan closeness"},
    {"name": "polintr", "label": "Pol interest", "min": 1, "max": 4, "min_l": "1=High", "max_l": "4=None", "desc": "Interest in politics"},
    {"name": "bctprd", "label": "Boycott prod", "min": 1, "max": 2, "min_l": "1=Yes", "max_l": "2=No", "desc": "Boycotted products (12m)"},
    {"name": "ipfrule", "label": "Follow rules", "min": 1, "max": 6, "min_l": "1=Like me", "max_l": "6=Unlike", "desc": "PVQ follow rules"},
    {"name": "ipcrtiv", "label": "New ideas", "min": 1, "max": 6, "min_l": "1=Like me", "max_l": "6=Unlike", "desc": "PVQ think new ideas"},
    {"name": "impdiff", "label": "Try new things", "min": 1, "max": 6, "min_l": "1=Like me", "max_l": "6=Unlike", "desc": "PVQ try new things"},
]

RED_TO_BLUE = ["#ef4444", "#f97316", "#eab308", "#10b981", "#06b6d4", "#0ea5e9", "#2563eb"]


def _default_val(item: dict[str, Any]) -> int:
    return int(round((item["min"] + item["max"]) / 2))


def _static_var_color(idx: int, total: int, is_nan: bool) -> str:
    if is_nan:
        return "#64748b"
    if total <= 1:
        return RED_TO_BLUE[0]
    ratio = float(idx) / float(total - 1)
    palette_idx = min(len(RED_TO_BLUE) - 1, int(round(ratio * (len(RED_TO_BLUE) - 1))))
    return RED_TO_BLUE[palette_idx]


def _enrich(items: list[dict[str, Any]]) -> list[dict[str, Any]]:
    cat_map = {c["var_name"]: c for c in VARIABLE_CATALOG}
    out: list[dict[str, Any]] = []
    for it in items:
        m = cat_map.get(it["name"], {})
        out.append({
            **it,
            "min_l": str(m.get("min_label") or it["min_l"]),
            "max_l": str(m.get("max_label") or it["max_l"]),
            "desc": str(m.get("description") or it.get("desc") or it["label"]),
        })
    return out


TRIV_ITEMS = _enrich(TRIV_ITEMS)
COMP_ITEMS = _enrich(COMP_ITEMS)
ZSYS_ITEMS = _enrich(ZSYS_ITEMS)


def _normalize_iso2(raw: str | None) -> str | None:
    if not raw:
        return None
    cleaned = re.sub(r"[^A-Za-z]", "", raw).upper()[:2]
    if len(cleaned) != 2:
        return None
    return cleaned


def _anon_chk(chk_id: str, default_anon: bool = True) -> dbc.Checklist:
    return dbc.Checklist(
        id=chk_id,
        options=[{"label": " Anon", "value": "anon"}],
        value=["anon"] if default_anon else [],
        input_style={"cursor": "pointer", "marginRight": "3px"},
        label_style={"fontSize": "10px", "color": "#cbd5e1", "cursor": "pointer"},
        className="mb-0 ms-1",
    )


def _build_study_payload(
    share_data: bool,
    eco_int: int,
    pred_summary: dict[str, Any] | None,
    answers: dict[str, int | None],
    nan_vars: list[str],
    name_val: str | None,
    name_anon: list[str] | None,
    age_val: int | float | None,
    age_anon: list[str] | None,
    gender_val: str | None,
    gender_anon: list[str] | None,
    cntry_val: str | None,
    cntry_anon: list[str] | None,
    city_val: str | None,
    edu_val: str | None,
    edu_anon: list[str] | None,
    income_val: int | float | None,
    income_anon: list[str] | None,
    email_val: str | None,
) -> dict[str, Any]:
    is_name_anon = bool(name_anon and "anon" in name_anon)
    is_age_anon = bool(age_anon and "anon" in age_anon)
    is_gender_anon = bool(gender_anon and "anon" in gender_anon)
    is_cntry_anon = bool(cntry_anon and "anon" in cntry_anon)
    is_edu_anon = bool(edu_anon and "anon" in edu_anon)
    is_income_anon = bool(income_anon and "anon" in income_anon)

    clean_city = city_val.strip() if (isinstance(city_val, str) and city_val.strip()) else None
    clean_email = email_val.strip() if (isinstance(email_val, str) and email_val.strip()) else None
    clean_iso2 = _normalize_iso2(cntry_val)

    return {
        "source_page": os.getenv("DASH_SOURCE_PAGE", "https://jbgproject.plotly.app/5.simulator"),
        "share_for_study": share_data,
        "prediction": {
            "ecogroupfc": eco_int,
            "lrscale_band_argmax": (pred_summary or {}).get("band_label"),
            "lrscale_expected_0_10": (pred_summary or {}).get("expected_score"),
            "archetype_label": (pred_summary or {}).get("shown_arch"),
            "nan_variables": nan_vars,
            "answers": answers,
        },
        "demographics": {
            "name": {
                "value": None if is_name_anon else (name_val.strip() if isinstance(name_val, str) and name_val.strip() else None),
                "is_anon": is_name_anon,
            },
            "age": {
                "value": None if is_age_anon or age_val is None else int(age_val),
                "is_anon": is_age_anon,
            },
            "gender": {
                "value": None if is_gender_anon else gender_val,
                "is_anon": is_gender_anon,
            },
            "country_iso2": {
                "value": None if is_cntry_anon else clean_iso2,
                "is_anon": is_cntry_anon,
            },
            "city": None if is_cntry_anon else clean_city,
            "education": {
                "value": None if is_edu_anon else edu_val,
                "is_anon": is_edu_anon,
            },
            "gross_income_eur": {
                "value": None if is_income_anon or income_val is None else float(income_val),
                "is_anon": is_income_anon,
            },
            "email": clean_email,
        },
    }


def build_eco_donut(eco_val: int = 1) -> go.Figure:
    ids = [0, 1, 2]
    fig = go.Figure(
        go.Pie(
            labels=[ECO_CLUSTERS[i]["key"] for i in ids],
            values=[1, 1, 1],
            customdata=ids,
            hole=0.52,
            pull=[0.06 if i == eco_val else 0.0 for i in ids],
            sort=False,
            textinfo="label",
            textposition="inside",
            textfont=dict(color="#f8fafc", size=11),
            marker=dict(
                colors=[ECO_CLUSTERS[i]["color"] for i in ids],
                line=dict(color="#0f172a", width=2),
            ),
            hovertemplate="<b>%{label}</b> (ecogroupfc=%{customdata})<extra></extra>",
        )
    )
    fig.update_layout(
        template="plotly_dark",
        showlegend=False,
        margin=dict(l=8, r=8, t=8, b=8),
        height=175,
        paper_bgcolor="rgba(0,0,0,0)",
        annotations=[
            dict(
                text=f"<b>{ECO_CLUSTERS[eco_val]['key']}</b>",
                x=0.5,
                y=0.5,
                font=dict(size=12, color="#f8fafc"),
                showarrow=False,
            )
        ],
    )
    return fig


def _eco_legend(eco_val: int = 1) -> list[html.Div]:
    return [
        html.Div(
            [
                html.Span(
                    style={
                        "display": "inline-block",
                        "width": "10px",
                        "height": "10px",
                        "borderRadius": "50%",
                        "backgroundColor": ECO_CLUSTERS[k]["color"],
                        "marginRight": "6px",
                    }
                ),
                html.Strong(f"{ECO_CLUSTERS[k]['label']}: ", className="small text-light"),
                html.Span(" · ".join(ECO_CLUSTERS[k]["countries"]), className="font-monospace small text-muted"),
            ],
            className=(
                "px-2 py-1 mb-1 rounded border "
                + ("border-warning bg-secondary bg-opacity-25" if k == eco_val else "border-secondary")
            ),
        )
        for k in (0, 1, 2)
    ]


def build_family_bar_imputer(
    family_name: str,
    items: list[dict[str, Any]],
    vals_map: dict[str, int],
    nan_set: set[str],
) -> tuple[go.Figure, dict[str, str]]:
    names: list[str] = []
    heights: list[float] = []
    colors: list[str] = []
    texts: list[str] = []
    color_map: dict[str, str] = {}
    total = len(items)

    for idx, it in enumerate(items):
        vn = it["name"]
        vmax = int(it["max"])
        is_nan = vn in nan_set
        val = int(vals_map.get(vn, _default_val(it)))
        col = _static_var_color(idx, total, is_nan=is_nan)
        color_map[vn] = col

        h = 0.0 if is_nan else round((val / max(1, vmax)) * 10.0, 2)
        names.append(vn)
        heights.append(h)
        colors.append(col)
        texts.append("NaN" if is_nan else f"{val}/{vmax}")

    fig = go.Figure(
        go.Bar(
            x=names,
            y=heights,
            text=texts,
            textposition="outside",
            marker=dict(color=colors, line=dict(color="#0f172a", width=1.4)),
            hovertemplate="<b>%{x}</b> (%{text})<extra></extra>",
        )
    )
    fig.update_layout(
        template="plotly_dark",
        title=dict(text=f"{family_name} — Red-to-Blue Static Variable Order", font=dict(size=12)),
        yaxis=dict(range=[0, 11.5], title="Var Max (0–10)", tickfont=dict(size=10)),
        xaxis=dict(title="Variable Name", tickfont=dict(size=10)),
        height=205,
        margin=dict(l=42, r=14, t=34, b=36),
        paper_bgcolor="#374151",
        plot_bgcolor="#4b5563",
    )
    return fig, color_map


def _render_per_var_controls_and_legend(
    family_name: str,
    prefix: str,
    items: list[dict[str, Any]],
    vals_map: dict[str, int],
    nan_set: set[str],
    color_map: dict[str, str],
) -> html.Div:
    cards: list[html.Div] = []
    legend_rows: list[html.Div] = []

    for it in items:
        vn = it["name"]
        vmin, vmax = int(it["min"]), int(it["max"])
        val = int(vals_map.get(vn, _default_val(it)))
        is_nan = vn in nan_set
        col = color_map.get(vn, "#2563eb")

        cards.append(
            html.Div(
                [
                    html.Div(
                        [
                            html.Span(
                                style={
                                    "display": "inline-block",
                                    "width": "10px",
                                    "height": "10px",
                                    "backgroundColor": col,
                                    "border": "1px solid #0f172a",
                                    "marginRight": "5px",
                                    "flexShrink": "0",
                                }
                            ),
                            html.Span(
                                vn,
                                style={"color": "#0f172a", "fontWeight": "800", "fontSize": "11px"},
                            ),
                        ],
                        className="d-flex align-items-center mb-1",
                    ),
                    html.Div(
                        [
                            dcc.Input(
                                id={"type": f"sim-num-{prefix}", "var": vn},
                                type="number",
                                min=vmin,
                                max=vmax,
                                step=1,
                                value=val,
                                disabled=is_nan,
                                style={
                                    "width": "46px",
                                    "height": "24px",
                                    "fontSize": "11px",
                                    "fontWeight": "700",
                                    "padding": "0 4px",
                                    "textAlign": "center",
                                    "color": "#0f172a",
                                    "backgroundColor": "#e2e8f0" if is_nan else "#ffffff",
                                    "border": "1.5px solid #475569",
                                    "borderRadius": "3px",
                                },
                            ),
                            html.Div(
                                [
                                    html.Button(
                                        "▲",
                                        id={"type": f"sim-up-{prefix}", "var": vn},
                                        n_clicks=0,
                                        disabled=is_nan,
                                        style={
                                            "height": "12px",
                                            "lineHeight": "10px",
                                            "fontSize": "8px",
                                            "padding": "0 3px",
                                            "display": "block",
                                        },
                                    ),
                                    html.Button(
                                        "▼",
                                        id={"type": f"sim-dn-{prefix}", "var": vn},
                                        n_clicks=0,
                                        disabled=is_nan,
                                        style={
                                            "height": "12px",
                                            "lineHeight": "10px",
                                            "fontSize": "8px",
                                            "padding": "0 3px",
                                            "display": "block",
                                        },
                                    ),
                                ],
                                className="ms-1",
                            ),
                            dbc.Checklist(
                                id={"type": f"sim-nan-{prefix}", "var": vn},
                                options=[{"label": " NaN", "value": "nan"}],
                                value=["nan"] if is_nan else [],
                                input_style={
                                    "width": "14px",
                                    "height": "14px",
                                    "border": "2px solid #0f172a",
                                    "backgroundColor": "#ffffff",
                                    "accentColor": "#dc2626",
                                    "cursor": "pointer",
                                    "marginRight": "4px",
                                    "opacity": "1",
                                },
                                label_style={
                                    "color": "#0f172a",
                                    "fontWeight": "800",
                                    "fontSize": "10px",
                                    "cursor": "pointer",
                                    "display": "inline-flex",
                                    "alignItems": "center",
                                },
                                style={
                                    "backgroundColor": "#e2e8f0",
                                    "border": "1.5px solid #475569",
                                    "borderRadius": "4px",
                                    "padding": "1px 5px",
                                    "opacity": "1",
                                },
                                className="ms-1 mb-0",
                            ),
                        ],
                        className="d-flex align-items-center",
                    ),
                ],
                style={
                    "backgroundColor": "#f1f5f9",
                    "border": "1px solid #94a3b8",
                    "borderRadius": "5px",
                    "padding": "5px 6px",
                    "minWidth": "112px",
                },
            )
        )

        legend_rows.append(
            html.Div(
                [
                    html.Span(
                        style={
                            "display": "inline-block",
                            "width": "11px",
                            "height": "11px",
                            "backgroundColor": col,
                            "border": "1.5px solid #0f172a",
                            "marginRight": "7px",
                            "flexShrink": "0",
                        }
                    ),
                    html.Span(
                        f"{vn} ({'NaN' if is_nan else val} | {vmin}..{vmax})",
                        style={"color": "#0f172a", "fontWeight": "700"},
                        className="small",
                    ),
                    html.Span(
                        f" — {it['desc']} [{it['min_l']} / {it['max_l']}]",
                        style={"color": "#1e293b", "fontWeight": "600"},
                        className="small ms-1",
                    ),
                ],
                className="d-flex flex-wrap align-items-center py-1 border-bottom border-secondary-subtle",
            )
        )

    return html.Div(
        [
            html.Div(
                f"Independent Imputation — {family_name}",
                style={"color": "#0f172a", "fontWeight": "800"},
                className="small mb-1",
            ),
            html.Div(cards, className="d-flex flex-wrap gap-2 mb-2"),
            html.Div(
                f"Legend — {family_name}",
                style={"color": "#0f172a", "fontWeight": "800"},
                className="small mb-1",
            ),
            html.Div(legend_rows, style={"maxHeight": "140px", "overflowY": "auto"}),
        ],
        style={"backgroundColor": "#f8fafc", "opacity": "1"},
        className="mt-2 p-2 rounded border border-dark",
    )


def _sample_biased_for_archetype(rng: np.random.Generator, meta: dict[str, Any], arch_name: str | None) -> int:
    vmin, vmax = int(meta["min"]), int(meta["max"])
    if arch_name == "Prosistema_Plus":
        high_bias = float(rng.beta(2.4, 1.4))
        return int(np.clip(round(vmin + high_bias * (vmax - vmin)), vmin, vmax))
    if arch_name == "Nihilista":
        mid_norm = float(np.clip(rng.normal(0.5, 0.14), 0.0, 1.0))
        return int(np.clip(round(vmin + mid_norm * (vmax - vmin)), vmin, vmax))
    if arch_name == "Disruptor":
        u = float(rng.random())
        ext = 0.12 if u < 0.5 else 0.88
        jitter = float(np.clip(rng.normal(ext, 0.10), 0.0, 1.0))
        return int(np.clip(round(vmin + jitter * (vmax - vmin)), vmin, vmax))
    if arch_name == "Prosistema_Minus":
        u = float(np.clip(rng.normal(0.45, 0.22), 0.0, 1.0))
        return int(np.clip(round(vmin + u * (vmax - vmin)), vmin, vmax))
    if arch_name == "Anomalo_Indeterminado":
        u = float(np.clip(rng.beta(1.1, 1.1), 0.0, 1.0))
        return int(np.clip(round(vmin + u * (vmax - vmin)), vmin, vmax))
    return int(rng.integers(vmin, vmax + 1))


def layout() -> html.Div:
    init_vals = {it["name"]: _default_val(it) for it in (TRIV_ITEMS + COMP_ITEMS + ZSYS_ITEMS)}
    init_nan: set[str] = set()

    fig_triv, c_triv = build_family_bar_imputer("Biographical (_triv)", TRIV_ITEMS, init_vals, init_nan)
    fig_comp, c_comp = build_family_bar_imputer("Attitudinal (_comp)", COMP_ITEMS, init_vals, init_nan)
    fig_zsys, c_zsys = build_family_bar_imputer("Systemic (Z_sys)", ZSYS_ITEMS, init_vals, init_nan)

    arch_options = [
        {"label": f" {SYS_PROFILE_MAP[k]}", "value": SYS_PROFILE_MAP[k]}
        for k in sorted(SYS_PROFILE_MAP.keys())
    ]

    return html.Div(
        [
            dcc.Store(id="sim-eco-store", data=1),
            dcc.Store(id="sim-last-mode-store", data={"mode": "manual", "target_archetype": None, "iso2": None, "allow_nan": True}),
            dcc.Store(id="sim-last-pred-store", data=None),
            dcc.Download(id="sim-json-download"),
            dbc.Row(
                [
                    dbc.Col(
                        [
                            dbc.Card(
                                dbc.CardBody(
                                    [
                                        html.H6("Economic Context", className="text-info mb-2"),
                                        dcc.Graph(
                                            id="sim-eco-pizza",
                                            figure=build_eco_donut(1),
                                            config={"displayModeBar": False},
                                        ),
                                        html.Div(id="sim-eco-legend", children=_eco_legend(1)),
                                    ]
                                ),
                                className="mb-3 border-secondary",
                            ),
                            dbc.Card(
                                dbc.CardBody(
                                    [
                                        html.H6("Prediction & Profile Density", className="text-info mb-2"),
                                        dbc.Row(
                                            [
                                                dbc.Col(
                                                    dbc.Button(
                                                        "Predict",
                                                        id="sim-run-btn",
                                                        color="warning",
                                                        size="sm",
                                                        className="w-100 fw-bold",
                                                        n_clicks=0,
                                                    ),
                                                    xs=6,
                                                ),
                                                dbc.Col(
                                                    dbc.Button(
                                                        "Random predict",
                                                        id="sim-random-btn",
                                                        color="info",
                                                        outline=True,
                                                        size="sm",
                                                        className="w-100 fw-bold",
                                                        n_clicks=0,
                                                    ),
                                                    xs=6,
                                                ),
                                            ],
                                            className="g-2 mb-2",
                                        ),
                                        html.Div(
                                            [
                                                dbc.Checklist(
                                                    id="sim-rand-cntry-chk",
                                                    options=[{"label": " Use ISO2 country code (Predict & Random)", "value": "on"}],
                                                    value=[],
                                                    input_style={"cursor": "pointer", "marginRight": "5px"},
                                                    label_style={"fontSize": "11px", "color": "#e2e8f0", "cursor": "pointer"},
                                                    className="mb-1",
                                                ),
                                                dbc.Input(
                                                    id="sim-rand-cntry-input",
                                                    type="text",
                                                    placeholder="ISO2 (e.g. ES, FR, DE)",
                                                    maxLength=2,
                                                    disabled=True,
                                                    style={
                                                        "textTransform": "uppercase",
                                                        "fontSize": "12px",
                                                        "fontWeight": "700",
                                                        "letterSpacing": "1px",
                                                    },
                                                    className="mb-1 form-control-sm",
                                                ),
                                            ],
                                            className="p-2 mb-2 rounded border border-secondary bg-dark bg-opacity-50",
                                        ),
                                        html.Div(
                                            [
                                                html.Div(
                                                    "Random Predict Options",
                                                    className="small fw-bold text-info mb-1",
                                                ),
                                                dbc.Checklist(
                                                    id="sim-rand-allow-nan-chk",
                                                    options=[{"label": " Allow NaNs in random draws", "value": "allow_nan"}],
                                                    value=["allow_nan"],
                                                    input_style={"cursor": "pointer", "marginRight": "5px"},
                                                    label_style={"fontSize": "11px", "color": "#e2e8f0", "cursor": "pointer"},
                                                    className="mb-2",
                                                ),
                                                html.Div(
                                                    "Target Archetype (optional — predicts lrscale_band only):",
                                                    className="small text-muted mb-1",
                                                    style={"fontSize": "11px"},
                                                ),
                                                dbc.Checklist(
                                                    id="sim-rand-arch-chk",
                                                    options=arch_options,
                                                    value=[],
                                                    input_style={"cursor": "pointer", "marginRight": "5px"},
                                                    label_style={"fontSize": "11px", "color": "#e2e8f0", "cursor": "pointer"},
                                                    className="mb-1",
                                                ),
                                            ],
                                            className="p-2 mb-2 rounded border border-secondary bg-dark bg-opacity-50",
                                        ),
                                        dbc.Checklist(
                                            id="sim-share-study-chk",
                                            options=[{"label": " Share your data for study (fast api download)", "value": "share"}],
                                            value=[],
                                            input_style={
                                                "width": "14px",
                                                "height": "14px",
                                                "border": "2px solid #cbd5e1",
                                                "backgroundColor": "#1e293b",
                                                "accentColor": "#eab308",
                                                "cursor": "pointer",
                                                "marginRight": "6px",
                                            },
                                            label_style={"fontSize": "12px", "color": "#e2e8f0", "cursor": "pointer"},
                                            className="mb-2",
                                        ),
                                        dbc.Collapse(
                                            id="sim-study-form-collapse",
                                            is_open=False,
                                            children=html.Div(
                                                [
                                                    html.Div(
                                                        "Study Telemetry & Funnel Profile",
                                                        className="small fw-bold text-warning mb-1",
                                                    ),
                                                    html.Div(
                                                        "Funnel service: Remote endpoint configured via environment",
                                                        className="text-muted mb-2 font-monospace",
                                                        style={"fontSize": "10px", "wordBreak": "break-all"},
                                                    ),
                                                    html.Div(
                                                        [
                                                            html.Div(
                                                                [
                                                                    html.Span("Name", className="small text-light"),
                                                                    _anon_chk("sim-anon-name", default_anon=True),
                                                                ],
                                                                className="d-flex justify-content-between align-items-center mb-1",
                                                            ),
                                                            dbc.Input(
                                                                id="sim-demo-name",
                                                                type="text",
                                                                placeholder="Name or alias",
                                                                disabled=True,
                                                                className="form-control-sm mb-2",
                                                            ),
                                                        ]
                                                    ),
                                                    html.Div(
                                                        [
                                                            html.Div(
                                                                [
                                                                    html.Span("Age", className="small text-light"),
                                                                    _anon_chk("sim-anon-age", default_anon=True),
                                                                ],
                                                                className="d-flex justify-content-between align-items-center mb-1",
                                                            ),
                                                            dbc.Input(
                                                                id="sim-demo-age",
                                                                type="number",
                                                                min=14,
                                                                max=110,
                                                                placeholder="XX",
                                                                disabled=True,
                                                                className="form-control-sm mb-2",
                                                            ),
                                                        ]
                                                    ),
                                                    html.Div(
                                                        [
                                                            html.Div(
                                                                [
                                                                    html.Span("Gender", className="small text-light"),
                                                                    _anon_chk("sim-anon-gender", default_anon=True),
                                                                ],
                                                                className="d-flex justify-content-between align-items-center mb-1",
                                                            ),
                                                            dbc.Select(
                                                                id="sim-demo-gender",
                                                                options=GENDER_OPTIONS,
                                                                value="male",
                                                                disabled=True,
                                                                className="form-select-sm mb-2",
                                                            ),
                                                        ]
                                                    ),
                                                    html.Div(
                                                        [
                                                            html.Div(
                                                                [
                                                                    html.Span("Country (ISO2)", className="small text-light"),
                                                                    _anon_chk("sim-anon-cntry", default_anon=True),
                                                                ],
                                                                className="d-flex justify-content-between align-items-center mb-1",
                                                            ),
                                                            dbc.Input(
                                                                id="sim-demo-cntry",
                                                                type="text",
                                                                placeholder="ES, FR, DE...",
                                                                maxLength=2,
                                                                disabled=True,
                                                                style={"textTransform": "uppercase"},
                                                                className="form-control-sm mb-2",
                                                            ),
                                                        ]
                                                    ),
                                                    html.Div(
                                                        [
                                                            html.Label("City", className="small text-light mb-1"),
                                                            dbc.Input(
                                                                id="sim-demo-city",
                                                                type="text",
                                                                placeholder="City (e.g. Madrid, Lyon)",
                                                                className="form-control-sm mb-2",
                                                            ),
                                                        ]
                                                    ),
                                                    html.Div(
                                                        [
                                                            html.Div(
                                                                [
                                                                    html.Span("Highest Education", className="small text-light"),
                                                                    _anon_chk("sim-anon-edu", default_anon=True),
                                                                ],
                                                                className="d-flex justify-content-between align-items-center mb-1",
                                                            ),
                                                            dbc.Select(
                                                                id="sim-demo-edu",
                                                                options=EDUCATION_OPTIONS,
                                                                value="degree",
                                                                disabled=True,
                                                                className="form-select-sm mb-2",
                                                            ),
                                                        ]
                                                    ),
                                                    html.Div(
                                                        [
                                                            html.Div(
                                                                [
                                                                    html.Span("Gross Income (€/year)", className="small text-light"),
                                                                    _anon_chk("sim-anon-income", default_anon=True),
                                                                ],
                                                                className="d-flex justify-content-between align-items-center mb-1",
                                                            ),
                                                            dbc.Input(
                                                                id="sim-demo-income",
                                                                type="number",
                                                                min=0,
                                                                max=1000000,
                                                                step=500,
                                                                placeholder="e.g. 28000",
                                                                disabled=True,
                                                                className="form-control-sm mb-2",
                                                            ),
                                                        ]
                                                    ),
                                                    html.Div(
                                                        [
                                                            html.Label("Email (optional — copy of matching services & circles)", className="small text-light mb-1"),
                                                            dbc.Input(
                                                                id="sim-demo-email",
                                                                type="email",
                                                                placeholder="user@example.com",
                                                                className="form-control-sm mb-2",
                                                            ),
                                                        ]
                                                    ),
                                                    dbc.Row(
                                                        [
                                                            dbc.Col(
                                                                dbc.Button(
                                                                    "Download JSON",
                                                                    id="sim-dl-json-btn",
                                                                    color="secondary",
                                                                    outline=True,
                                                                    size="sm",
                                                                    className="w-100 fw-bold",
                                                                    n_clicks=0,
                                                                ),
                                                                xs=6,
                                                            ),
                                                            dbc.Col(
                                                                dbc.Button(
                                                                    "Send to FastAPI",
                                                                    id="sim-send-api-btn",
                                                                    color="success",
                                                                    size="sm",
                                                                    className="w-100 fw-bold",
                                                                    n_clicks=0,
                                                                ),
                                                                xs=6,
                                                            ),
                                                        ],
                                                        className="g-2 mb-2",
                                                    ),
                                                    html.Div(id="sim-api-feedback", className="small mb-2"),
                                                    html.Details(
                                                        [
                                                            html.Summary(
                                                                "Structured JSON payload preview",
                                                                className="small text-info fw-bold",
                                                                style={"cursor": "pointer"},
                                                            ),
                                                            html.Pre(
                                                                id="sim-payload-preview",
                                                                style={
                                                                    "maxHeight": "180px",
                                                                    "overflowY": "auto",
                                                                    "fontSize": "10px",
                                                                    "backgroundColor": "#0f172a",
                                                                    "color": "#e2e8f0",
                                                                    "padding": "6px",
                                                                    "borderRadius": "4px",
                                                                    "marginTop": "6px",
                                                                },
                                                            ),
                                                        ]
                                                    ),
                                                ],
                                                className="p-2 mb-2 rounded border border-warning bg-dark bg-opacity-75",
                                            ),
                                        ),
                                        html.Div(
                                            id="sim-result-panel",
                                            children=[
                                                html.P("Adjust inputs or click Random predict.", className="text-muted small mb-0")
                                            ],
                                        ),
                                    ]
                                ),
                                className="border-secondary",
                            ),
                        ],
                        md=4,
                    ),
                    dbc.Col(
                        [
                            dbc.Card(
                                dbc.CardBody(
                                    [
                                        dcc.Graph(id="sim-bar-triv", figure=fig_triv, config={"displayModeBar": False}),
                                        html.Div(
                                            id="sim-panel-triv",
                                            children=_render_per_var_controls_and_legend("Biographical (_triv)", "triv", TRIV_ITEMS, init_vals, init_nan, c_triv),
                                        ),
                                    ]
                                ),
                                className="mb-3 border-secondary",
                            ),
                            dbc.Card(
                                dbc.CardBody(
                                    [
                                        dcc.Graph(id="sim-bar-comp", figure=fig_comp, config={"displayModeBar": False}),
                                        html.Div(
                                            id="sim-panel-comp",
                                            children=_render_per_var_controls_and_legend("Attitudinal (_comp)", "comp", COMP_ITEMS, init_vals, init_nan, c_comp),
                                        ),
                                    ]
                                ),
                                className="mb-3 border-secondary",
                            ),
                            dbc.Card(
                                dbc.CardBody(
                                    [
                                        dcc.Graph(id="sim-bar-zsys", figure=fig_zsys, config={"displayModeBar": False}),
                                        html.Div(
                                            id="sim-panel-zsys",
                                            children=_render_per_var_controls_and_legend("Systemic (Z_sys)", "zsys", ZSYS_ITEMS, init_vals, init_nan, c_zsys),
                                        ),
                                    ]
                                ),
                                className="mb-3 border-secondary",
                            ),
                        ],
                        md=8,
                    ),
                ]
            ),
        ]
    )


@callback(
    Output("sim-study-form-collapse", "is_open"),
    Input("sim-share-study-chk", "value"),
    prevent_initial_call=True,
)
def toggle_study_form(share_val: list[str] | None):
    return bool(share_val and "share" in share_val)


@callback(
    Output("sim-demo-name", "disabled"),
    Output("sim-demo-age", "disabled"),
    Output("sim-demo-gender", "disabled"),
    Output("sim-demo-cntry", "disabled"),
    Output("sim-demo-edu", "disabled"),
    Output("sim-demo-income", "disabled"),
    Input("sim-anon-name", "value"),
    Input("sim-anon-age", "value"),
    Input("sim-anon-gender", "value"),
    Input("sim-anon-cntry", "value"),
    Input("sim-anon-edu", "value"),
    Input("sim-anon-income", "value"),
    prevent_initial_call=True,
)
def toggle_anon_fields(name_a, age_a, gender_a, cntry_a, edu_a, income_a):
    return (
        bool(name_a and "anon" in name_a),
        bool(age_a and "anon" in age_a),
        bool(gender_a and "anon" in gender_a),
        bool(cntry_a and "anon" in cntry_a),
        bool(edu_a and "anon" in edu_a),
        bool(income_a and "anon" in income_a),
    )


@callback(
    Output("sim-rand-cntry-input", "disabled"),
    Output("sim-rand-cntry-input", "value"),
    Input("sim-rand-cntry-chk", "value"),
    State("sim-rand-cntry-input", "value"),
    prevent_initial_call=True,
)
def toggle_iso2_input(chk_val: list[str] | None, cur_txt: str | None):
    enabled = bool(chk_val and "on" in chk_val)
    if not enabled:
        return True, ""
    norm = _normalize_iso2(cur_txt) or ""
    return False, norm


@callback(
    Output("sim-eco-store", "data", allow_duplicate=True),
    Output("sim-eco-pizza", "figure", allow_duplicate=True),
    Output("sim-eco-legend", "children", allow_duplicate=True),
    Input("sim-rand-cntry-input", "value"),
    State("sim-rand-cntry-chk", "value"),
    State("sim-eco-store", "data"),
    prevent_initial_call=True,
)
def sync_eco_from_iso2(raw_iso2: str | None, cntry_chk: list[str] | None, cur_eco: int | None):
    eco_cur = int(cur_eco if cur_eco is not None else 1)
    if not (cntry_chk and "on" in cntry_chk):
        return eco_cur, build_eco_donut(eco_cur), _eco_legend(eco_cur)
    norm = _normalize_iso2(raw_iso2)
    if norm and norm in COUNTRY_TO_ECO:
        eco_new = COUNTRY_TO_ECO[norm]
        return eco_new, build_eco_donut(eco_new), _eco_legend(eco_new)
    return eco_cur, build_eco_donut(eco_cur), _eco_legend(eco_cur)


@callback(
    Output("sim-rand-arch-chk", "value"),
    Input("sim-rand-arch-chk", "value"),
    prevent_initial_call=True,
)
def enforce_single_or_none_archetype(selected: list[str] | None):
    if not selected:
        return []
    return [selected[-1]]


@callback(
    Output("sim-eco-store", "data"),
    Output("sim-eco-pizza", "figure"),
    Output("sim-eco-legend", "children"),
    Input("sim-eco-pizza", "clickData"),
    State("sim-eco-store", "data"),
    prevent_initial_call=True,
)
def on_eco_click(click_data: dict[str, Any] | None, cur_eco: int | None):
    eco = int(cur_eco if cur_eco is not None else 1)
    if click_data and click_data.get("points"):
        raw = click_data["points"][0].get("customdata")
        if raw is not None:
            eco = int(raw)
    return eco, build_eco_donut(eco), _eco_legend(eco)


def _bind_per_var_family(family_name: str, prefix: str, items: list[dict[str, Any]]) -> None:
    item_map = {it["name"]: it for it in items}

    @callback(
        Output(f"sim-bar-{prefix}", "figure"),
        Output(f"sim-panel-{prefix}", "children"),
        Input({"type": f"sim-num-{prefix}", "var": ALL}, "value"),
        Input({"type": f"sim-up-{prefix}", "var": ALL}, "n_clicks"),
        Input({"type": f"sim-dn-{prefix}", "var": ALL}, "n_clicks"),
        Input({"type": f"sim-nan-{prefix}", "var": ALL}, "value"),
        State({"type": f"sim-num-{prefix}", "var": ALL}, "id"),
        prevent_initial_call=True,
    )
    def _on_var_change(
        num_vals: list[int | float | None],
        _up_in: list[int | None],
        _dn_in: list[int | None],
        nan_lists: list[list[str] | None],
        ids: list[dict[str, str]],
    ):
        vals_map: dict[str, int] = {}
        for idx, id_obj in enumerate(ids or []):
            vn = id_obj["var"]
            meta = item_map[vn]
            vmin, vmax = int(meta["min"]), int(meta["max"])
            raw_v = num_vals[idx] if (num_vals and idx < len(num_vals) and num_vals[idx] is not None) else _default_val(meta)
            vals_map[vn] = int(np.clip(int(raw_v), vmin, vmax))

        nan_set: set[str] = set()
        for idx, id_obj in enumerate(ids or []):
            if nan_lists and idx < len(nan_lists) and isinstance(nan_lists[idx], list) and "nan" in nan_lists[idx]:
                nan_set.add(id_obj["var"])

        trig = ctx.triggered_id
        if isinstance(trig, dict) and "var" in trig and "type" in trig:
            target_var = trig["var"]
            if target_var in item_map and target_var not in nan_set:
                meta = item_map[target_var]
                vmin, vmax = int(meta["min"]), int(meta["max"])
                if trig["type"] == f"sim-up-{prefix}":
                    vals_map[target_var] = int(np.clip(vals_map[target_var] + 1, vmin, vmax))
                elif trig["type"] == f"sim-dn-{prefix}":
                    vals_map[target_var] = int(np.clip(vals_map[target_var] - 1, vmin, vmax))

        fig, col_map = build_family_bar_imputer(family_name, items, vals_map, nan_set)
        panel = _render_per_var_controls_and_legend(family_name, prefix, items, vals_map, nan_set, col_map)
        return fig, panel


_bind_per_var_family("Biographical (_triv)", "triv", TRIV_ITEMS)
_bind_per_var_family("Attitudinal (_comp)", "comp", COMP_ITEMS)
_bind_per_var_family("Systemic (Z_sys)", "zsys", ZSYS_ITEMS)


@callback(
    Output({"type": "sim-num-triv", "var": ALL}, "value"),
    Output({"type": "sim-nan-triv", "var": ALL}, "value"),
    Output({"type": "sim-num-comp", "var": ALL}, "value"),
    Output({"type": "sim-nan-comp", "var": ALL}, "value"),
    Output({"type": "sim-num-zsys", "var": ALL}, "value"),
    Output({"type": "sim-nan-zsys", "var": ALL}, "value"),
    Output("sim-eco-store", "data", allow_duplicate=True),
    Output("sim-eco-pizza", "figure", allow_duplicate=True),
    Output("sim-eco-legend", "children", allow_duplicate=True),
    Output("sim-rand-cntry-input", "value", allow_duplicate=True),
    Output("sim-last-mode-store", "data", allow_duplicate=True),
    Input("sim-random-btn", "n_clicks"),
    State("sim-rand-cntry-chk", "value"),
    State("sim-rand-cntry-input", "value"),
    State("sim-rand-allow-nan-chk", "value"),
    State("sim-rand-arch-chk", "value"),
    State("sim-eco-store", "data"),
    State({"type": "sim-num-triv", "var": ALL}, "id"),
    State({"type": "sim-num-comp", "var": ALL}, "id"),
    State({"type": "sim-num-zsys", "var": ALL}, "id"),
    prevent_initial_call=True,
)
def randomize_inputs(
    _n_clicks: int,
    cntry_chk: list[str] | None,
    cntry_raw: str | None,
    allow_nan_chk: list[str] | None,
    arch_chk: list[str] | None,
    cur_eco: int | None,
    triv_ids,
    comp_ids,
    zsys_ids,
):
    rng = np.random.default_rng()
    meta_all = {it["name"]: it for it in (TRIV_ITEMS + COMP_ITEMS + ZSYS_ITEMS)}
    allow_nan = bool(allow_nan_chk and "allow_nan" in allow_nan_chk)
    selected_arch = arch_chk[0] if arch_chk else None

    cntry_enabled = bool(cntry_chk and "on" in cntry_chk)
    iso2_val: str | None = None
    eco_rand = int(cur_eco if cur_eco is not None else 1)

    if cntry_enabled:
        iso2_val = _normalize_iso2(cntry_raw) or str(rng.choice(ALL_ESS11_ISO2))
        if iso2_val in COUNTRY_TO_ECO:
            eco_rand = COUNTRY_TO_ECO[iso2_val]
    else:
        eco_rand = int(rng.integers(0, 3))

    def _gen_group(group_ids):
        vals_out = []
        nans_out = []
        for id_obj in group_ids or []:
            meta = meta_all[id_obj["var"]]
            r_val = _sample_biased_for_archetype(rng, meta, selected_arch)
            is_nan = bool(allow_nan and (rng.random() < 0.15))
            vals_out.append(r_val)
            nans_out.append(["nan"] if is_nan else [])
        return vals_out, nans_out

    t_v, t_n = _gen_group(triv_ids)
    c_v, c_n = _gen_group(comp_ids)
    z_v, z_n = _gen_group(zsys_ids)

    mode_payload = {
        "mode": "random",
        "target_archetype": selected_arch,
        "iso2": iso2_val if cntry_enabled else None,
        "allow_nan": allow_nan,
    }

    return (
        t_v,
        t_n,
        c_v,
        c_n,
        z_v,
        z_n,
        eco_rand,
        build_eco_donut(eco_rand),
        _eco_legend(eco_rand),
        iso2_val or "",
        mode_payload,
    )


@callback(
    Output("sim-last-mode-store", "data", allow_duplicate=True),
    Input("sim-run-btn", "n_clicks"),
    State("sim-rand-cntry-chk", "value"),
    State("sim-rand-cntry-input", "value"),
    prevent_initial_call=True,
)
def set_manual_mode(_n_clicks: int, cntry_chk: list[str] | None, cntry_raw: str | None):
    iso2_manual = _normalize_iso2(cntry_raw) if (cntry_chk and "on" in cntry_chk) else None
    return {"mode": "manual", "target_archetype": None, "iso2": iso2_manual, "allow_nan": True}


@callback(
    Output("sim-result-panel", "children"),
    Output("sim-last-pred-store", "data"),
    Input("sim-run-btn", "n_clicks"),
    Input("sim-random-btn", "n_clicks"),
    State("sim-last-mode-store", "data"),
    State("sim-share-study-chk", "value"),
    State("sim-eco-store", "data"),
    State("sim-rand-cntry-chk", "value"),
    State("sim-rand-cntry-input", "value"),
    State("sim-rand-arch-chk", "value"),
    State({"type": "sim-num-triv", "var": ALL}, "value"),
    State({"type": "sim-num-triv", "var": ALL}, "id"),
    State({"type": "sim-nan-triv", "var": ALL}, "value"),
    State({"type": "sim-num-comp", "var": ALL}, "value"),
    State({"type": "sim-num-comp", "var": ALL}, "id"),
    State({"type": "sim-nan-comp", "var": ALL}, "value"),
    State({"type": "sim-num-zsys", "var": ALL}, "value"),
    State({"type": "sim-num-zsys", "var": ALL}, "id"),
    State({"type": "sim-nan-zsys", "var": ALL}, "value"),
    prevent_initial_call=True,
)
def run_compact_simulation(
    _n_run: int,
    _n_rand: int,
    mode_store: dict[str, Any] | None,
    share_val: list[str] | None,
    eco_val: int | None,
    cntry_chk: list[str] | None,
    cntry_raw: str | None,
    arch_chk: list[str] | None,
    triv_vals: list[int | float | None],
    triv_ids: list[dict[str, str]],
    triv_nans: list[list[str] | None],
    comp_vals: list[int | float | None],
    comp_ids: list[dict[str, str]],
    comp_nans: list[list[str] | None],
    zsys_vals: list[int | float | None],
    zsys_ids: list[dict[str, str]],
    zsys_nans: list[list[str] | None],
):
    share_data = bool(share_val and "share" in share_val)
    iso2_active = _normalize_iso2(cntry_raw) if (cntry_chk and "on" in cntry_chk) else None
    eco_int = COUNTRY_TO_ECO[iso2_active] if (iso2_active and iso2_active in COUNTRY_TO_ECO) else int(eco_val if eco_val is not None else 1)

    trig_id = ctx.triggered_id
    is_random_draw = (trig_id == "sim-random-btn") or (
        isinstance(mode_store, dict) and mode_store.get("mode") == "random" and trig_id != "sim-run-btn"
    )
    target_arch = (arch_chk[0] if (is_random_draw and arch_chk) else None)

    answers: dict[str, int | None] = {}
    nan_vars: list[str] = []
    row: dict[str, Any] = {"ecogroupfc": eco_int}
    if iso2_active:
        row["cntry"] = iso2_active

    for g_vals, g_ids, g_nans in [
        (triv_vals, triv_ids, triv_nans),
        (comp_vals, comp_ids, comp_nans),
        (zsys_vals, zsys_ids, zsys_nans),
    ]:
        n_list = g_nans or [[] for _ in (g_ids or [])]
        for idx, meta_id in enumerate(g_ids or []):
            vn = meta_id["var"]
            is_nan = idx < len(n_list) and isinstance(n_list[idx], list) and ("nan" in n_list[idx])
            v = g_vals[idx] if (g_vals and idx < len(g_vals)) else None
            if is_nan or v is None:
                answers[vn] = None
                nan_vars.append(vn)
                row[vn] = np.nan
            else:
                answers[vn] = int(v)
                row[vn] = float(v)

    df_in = pd.DataFrame([row])
    pipe = REGISTRY.pipeline

    if pipe is None or not hasattr(pipe, "predict_with_audit"):
        non_null = int(df_in.notna().sum(axis=1).iloc[0])
        return dbc.Alert(f"Pipeline unavailable ({non_null}/{len(df_in.columns)} active).", color="secondary"), None

    try:
        out = pipe.predict_with_audit(df_in)
        rec = (
            out.iloc[0].to_dict()
            if hasattr(out, "iloc")
            else (out[0] if isinstance(out, list) else dict(out))
        )
        pred_band = int(rec.get("pred_lrscale_band", rec.get("lrscale_band", 2)))
        band_label = str(rec.get("pred_lrscale_label") or BAND_LABELS.get(pred_band, str(pred_band)))
        expected_score = round(float(rec.get("expected_band_score", 2.0)) * 2.5, 2)
        sys_id = int(rec.get("svc_sys_pred", 2))
        arch_name = str(rec.get("svc_sys_label") or SYS_PROFILE_MAP.get(sys_id, "Nihilista"))

        shown_arch = target_arch if target_arch else arch_name
        arch_desc = ARCHETYPE_DESCRIPTIONS.get(
            shown_arch,
            "Systemic profile derived from out-of-fold SVC probabilities over Z_sys.",
        )

        probs_dict = {
            BAND_LABELS[i]: round(float(rec.get(f"prob_band_{i}", 0.0)) * 100.0, 2)
            for i in range(5)
            if f"prob_band_{i}" in rec
        }
        dens = compute_profile_densities(eco_int, sys_id, pred_band, probs_dict=probs_dict)

        pred_store_payload = {
            "ecogroupfc": eco_int,
            "band_label": band_label,
            "expected_score": expected_score,
            "shown_arch": shown_arch,
            "nan_vars": nan_vars,
            "answers": answers,
        }

        fig_probs = go.Figure()
        if probs_dict:
            fig_probs.add_trace(
                go.Bar(
                    x=list(probs_dict.keys()),
                    y=list(probs_dict.values()),
                    marker_color=["#22c55e" if lbl == band_label else "#6366f1" for lbl in probs_dict.keys()],
                )
            )
            fig_probs.update_layout(
                template="plotly_dark",
                title=dict(text="5-Band Probability Distribution (%)", font=dict(size=11)),
                height=190,
                margin=dict(l=30, r=10, t=28, b=30),
            )

        badges = [
            dbc.Badge(f"Modal band (argmax): {band_label}", color="success" if target_arch else "primary", className="me-1"),
        ]
        if target_arch:
            badges.append(dbc.Badge(f"Random Archetype Filter: {target_arch} (Band Only)", color="warning", text_color="dark", className="me-1"))
        else:
            badges.append(dbc.Badge(f"Archetype: {arch_name}", color="info", className="me-1"))

        if iso2_active:
            badges.append(dbc.Badge(f"ISO2: {iso2_active}", color="dark", className="border border-light me-1"))

        badges.append(
            dbc.Badge("Study Opt-In: ON" if share_data else "Study Opt-In: OFF", color="success" if share_data else "secondary")
        )

        panel = html.Div(
            [
                html.Div(badges, className="mb-1"),
                html.P(
                    arch_desc,
                    style={"fontWeight": "600"},
                    className="text-light small mb-2 p-2 rounded bg-dark border border-secondary",
                ),
                html.Div(
                    [
                        html.Div(
                            f"Modal lrscale_band (argmax): {band_label}",
                            className="fw-bold small text-light",
                        ),
                        html.Div(
                            f"Expected lrscale (0–10, probability-weighted): {expected_score}",
                            className="fw-bold small text-info",
                        ),
                        html.Div(
                            "Note: argmax selects the single highest-probability band; expected lrscale (0–10) weights the full 5-band probability distribution.",
                            className="text-muted mt-1",
                            style={"fontSize": "11px"},
                        ),
                    ],
                    className="mb-2 p-2 rounded bg-dark border border-secondary",
                ),
                dbc.Row(
                    [
                        dbc.Col(
                            [
                                html.Small(f"Cluster ({ECO_CLUSTERS[eco_int]['key']})", className="text-muted d-block"),
                                html.Strong(f"{dens['cluster_density_pct']:.2f}%", className="text-success"),
                            ],
                            xs=6,
                        ),
                        dbc.Col(
                            [
                                html.Small("All Europe", className="text-muted d-block"),
                                html.Strong(f"{dens['europe_density_pct']:.2f}%", className="text-info"),
                            ],
                            xs=6,
                        ),
                    ],
                    className="g-1 mb-2 p-2 rounded bg-dark border border-secondary",
                ),
                dcc.Graph(figure=fig_probs, config={"displayModeBar": False}) if probs_dict else None,
            ]
        )
        return panel, pred_store_payload
    except Exception as exc:
        return dbc.Alert(f"Prediction error: {exc}", color="danger"), None


@callback(
    Output("sim-payload-preview", "children"),
    Input("sim-share-study-chk", "value"),
    Input("sim-last-pred-store", "data"),
    Input("sim-eco-store", "data"),
    Input("sim-demo-name", "value"),
    Input("sim-anon-name", "value"),
    Input("sim-demo-age", "value"),
    Input("sim-anon-age", "value"),
    Input("sim-demo-gender", "value"),
    Input("sim-anon-gender", "value"),
    Input("sim-demo-cntry", "value"),
    Input("sim-anon-cntry", "value"),
    Input("sim-demo-city", "value"),
    Input("sim-demo-edu", "value"),
    Input("sim-anon-edu", "value"),
    Input("sim-demo-income", "value"),
    Input("sim-anon-income", "value"),
    Input("sim-demo-email", "value"),
    State({"type": "sim-num-triv", "var": ALL}, "value"),
    State({"type": "sim-num-triv", "var": ALL}, "id"),
    State({"type": "sim-nan-triv", "var": ALL}, "value"),
    State({"type": "sim-num-comp", "var": ALL}, "value"),
    State({"type": "sim-num-comp", "var": ALL}, "id"),
    State({"type": "sim-nan-comp", "var": ALL}, "value"),
    State({"type": "sim-num-zsys", "var": ALL}, "value"),
    State({"type": "sim-num-zsys", "var": ALL}, "id"),
    State({"type": "sim-nan-zsys", "var": ALL}, "value"),
)
def refresh_payload_preview(
    share_val,
    pred_store,
    eco_val,
    name_val, name_anon,
    age_val, age_anon,
    gender_val, gender_anon,
    cntry_val, cntry_anon,
    city_val,
    edu_val, edu_anon,
    income_val, income_anon,
    email_val,
    triv_vals, triv_ids, triv_nans,
    comp_vals, comp_ids, comp_nans,
    zsys_vals, zsys_ids, zsys_nans,
):
    share_data = bool(share_val and "share" in share_val)
    eco_int = int(eco_val if eco_val is not None else 1)

    answers: dict[str, int | None] = {}
    nan_vars: list[str] = []
    for g_vals, g_ids, g_nans in [
        (triv_vals, triv_ids, triv_nans),
        (comp_vals, comp_ids, comp_nans),
        (zsys_vals, zsys_ids, zsys_nans),
    ]:
        n_list = g_nans or [[] for _ in (g_ids or [])]
        for idx, meta_id in enumerate(g_ids or []):
            vn = meta_id["var"]
            is_nan = idx < len(n_list) and isinstance(n_list[idx], list) and ("nan" in n_list[idx])
            v = g_vals[idx] if (g_vals and idx < len(g_vals)) else None
            if is_nan or v is None:
                answers[vn] = None
                nan_vars.append(vn)
            else:
                answers[vn] = int(v)

    payload = _build_study_payload(
        share_data=share_data,
        eco_int=eco_int,
        pred_summary=pred_store,
        answers=answers,
        nan_vars=nan_vars,
        name_val=name_val, name_anon=name_anon,
        age_val=age_val, age_anon=age_anon,
        gender_val=gender_val, gender_anon=gender_anon,
        cntry_val=cntry_val, cntry_anon=cntry_anon,
        city_val=city_val,
        edu_val=edu_val, edu_anon=edu_anon,
        income_val=income_val, income_anon=income_anon,
        email_val=email_val,
    )
    return json.dumps(payload, indent=2, ensure_ascii=False)


@callback(
    Output("sim-json-download", "data"),
    Input("sim-dl-json-btn", "n_clicks"),
    State("sim-payload-preview", "children"),
    prevent_initial_call=True,
)
def download_payload_json(_n_clicks: int, preview_txt: str | None):
    if not preview_txt:
        return None
    return dict(content=preview_txt, filename="ess11_study_profile_payload.json")


@callback(
    Output("sim-api-feedback", "children"),
    Input("sim-send-api-btn", "n_clicks"),
    State("sim-payload-preview", "children"),
    prevent_initial_call=True,
)
def send_payload_to_fastapi(_n_clicks: int, preview_txt: str | None):
    if not preview_txt:
        return dbc.Alert("No payload generated yet.", color="warning", className="py-1 px-2 mb-0")

    def _health_reachable(timeout_sec: float = 4.0) -> bool:
        base_url = FASTAPI_PROFILE_URL.rsplit("/api/v1/profile-package", 1)[0].rstrip("/")
        health_url = f"{base_url}/health"
        try:
            h_req = request.Request(health_url, method="GET")
            with request.urlopen(h_req, timeout=timeout_sec) as h_resp:
                return 200 <= h_resp.status < 300
        except Exception:
            return False

    try:
        req = request.Request(
            FASTAPI_PROFILE_URL,
            data=preview_txt.encode("utf-8"),
            headers={"Content-Type": "application/json"},
            method="POST",
        )
        with request.urlopen(req, timeout=15) as resp:
            if 200 <= resp.status < 300:
                return dbc.Alert(
                    f"Sent ({resp.status}) — Connectivity confirmed.",
                    color="success",
                    className="py-1 px-2 mb-0",
                )
            reachable = _health_reachable()
            msg = (
                f"POST returned {resp.status}, but /health is reachable. Retry sending JSON."
                if reachable
                else f"POST returned {resp.status}; /health unreachable — wait Render API (~15s) and retry."
            )
            return dbc.Alert(msg, color="warning", className="py-1 px-2 mb-0")
    except Exception:
        reachable = _health_reachable()
        if reachable:
            return dbc.Alert(
                "API is awake (/health OK), but POST timed out/failed. Retry sending (JSON ready).",
                color="info",
                className="py-1 px-2 mb-0",
            )
        return dbc.Alert(
            "API unreachable (/health down) — wait Render API (~15s) and retry. JSON ready for download.",
            color="secondary",
            className="py-1 px-2 mb-0",
        )
    except Exception:
        return dbc.Alert(
            "Wait Render API (~15s) and retry. JSON ready for download.",
            color="danger",
            className="py-1 px-2 mb-0",
        )
    except Exception as exc:
        return dbc.Alert(f"Send error: {exc}", color="danger", className="py-1 px-2 mb-0")
