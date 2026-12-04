from __future__ import annotations

import re

import dash_bootstrap_components as dbc
from dash import dcc, html

from services.artifacts import get_synthesis_sections
# src/apps_dash/project/pages/overview.py

def _clean_markdown(raw: str) -> str:
    txt = raw or ""
    txt = txt.replace("\\\\", "\\")
    txt = re.sub(r"<br\s*/?>", " · ", txt, flags=re.IGNORECASE)
    return txt.strip()


def layout() -> html.Div:
    sections = get_synthesis_sections()

    official_links = dbc.Card(
        dbc.CardBody([
            html.H5("Project & Official ESS11 References", className="text-info mb-3"),
            html.Ul([
                html.Li([
                    html.Strong("GitHub Repository: "),
                    html.A("JBG89Spain/DataScienceCourse", href="https://github.com/JBG89Spain", target="_blank"),
                ]),
                html.Li([
                    html.Strong("Hugging Face Serving Artifacts: "),
                    html.A(
                        "JBG89Spain/ESS11Project",
                        href="https://huggingface.co/datasets/JBG89Spain/ESS11Project",
                        target="_blank",
                    ),
                ]),
                html.Li([
                    html.Strong("ESS Round 11 Data & Documentation Portal: "),
                    html.A(
                        "europeansocialsurvey.org/data-portal",
                        href="https://www.europeansocialsurvey.org/data-portal",
                        target="_blank",
                    ),
                ]),
                html.Li([
                    html.Strong("ESS Weighting Guide (anweight): "),
                    html.A(
                        "ESS Weighting Methodology",
                        href="https://www.europeansocialsurvey.org/methodology/ess-methodology/data-processing-and-archiving/weighting",
                        target="_blank",
                    ),
                ]),
            ], className="mb-0"),
        ]),
        className="mb-4 border-secondary",
    )

    section_cards = [
        dbc.Card(
            dbc.CardBody([
                dcc.Markdown(
                    f"##### {_clean_markdown(sec['title'])}",
                    mathjax=True,
                    className="text-info mb-2",
                ),
                dcc.Markdown(_clean_markdown(sec["markdown"]), mathjax=True),
            ]),
            className="mb-3 border-secondary",
        )
        for sec in sections
    ]

    return html.Div([
        official_links,
        *(section_cards if section_cards else [
            dbc.Alert("Synthesis markdown not found yet; showing official project links.", color="secondary")
        ]),
    ])