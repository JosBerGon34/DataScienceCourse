# B) services/duck_queries.py (read_only=True queries on ess11.duckdb)
from __future__ import annotations

from typing import Any
import duckdb
import numpy as np
import pandas as pd
from scipy.stats import spearmanr

from .artifacts import DB_PATH

SYS_PROFILE_MAP = {
    0: "Prosistema_Plus",
    1: "Prosistema_Minus",
    2: "Nihilista",
    3: "Disruptor",
    4: "Anomalo_Indeterminado",
}

BAND_LABELS = {
    0: "0-2 (Left)",
    1: "3-4 (Center-Left)",
    2: "5 (Midpoint Refuge)",
    3: "6-7 (Center-Right)",
    4: "8-10 (Right)",
}

VARIABLE_CATALOG = [
    # Targets and Latent Axes
    {
        "name": "lrscale",
        "group": "Target",
        "label": "Left-Right Self-Placement (0-10)",
        "description": "In politics people sometimes talk of 'left' and 'right'. Where would you place yourself on this scale?",
        "min": 0,
        "max": 10,
        "min_label": "0 = Left",
        "max_label": "10 = Right",
    },
    {
        "name": "lrscale_band",
        "group": "Target",
        "label": "Ideological Macro-Band (0-4)",
        "description": "5-band ideological discretization isolating the exact midpoint refuge (Band 2 = score 5).",
        "min": 0,
        "max": 4,
        "min_label": "0 = 0–2 (Left)",
        "max_label": "4 = 8–10 (Right)",
    },
    {
        "name": "svc_sys_pred",
        "group": "Latent_SVC",
        "label": "Systemic Archetype (0-4)",
        "description": "Out-of-fold RBF-SVC systemic profile inferred strictly from Z_sys institutional & value axes.",
        "min": 0,
        "max": 4,
        "min_label": "0 = Prosistema_Plus",
        "max_label": "4 = Anomalo_Indeterminado",
    },
    # 9 Predictors _comp
    {
        "name": "stfgov",
        "group": "_comp",
        "label": "Satisfaction with National Government (0-10)",
        "description": "Now thinking about the national government, how satisfied are you with the way it is doing its job?",
        "min": 0,
        "max": 10,
        "min_label": "0 = Extremely dissatisfied",
        "max_label": "10 = Extremely satisfied",
    },
    {
        "name": "trstprt",
        "group": "_comp",
        "label": "Trust in Political Parties (0-10)",
        "description": "How much do you personally trust political parties?",
        "min": 0,
        "max": 10,
        "min_label": "0 = No trust at all",
        "max_label": "10 = Complete trust",
    },
    {
        "name": "imdfetn",
        "group": "_comp",
        "label": "Allow Immigrants of Different Race/Ethnic Group (1-4)",
        "description": "To what extent do you think your country should allow people of a different race or ethnic group to come and live here?",
        "min": 1,
        "max": 4,
        "min_label": "1 = Allow many to come and live here",
        "max_label": "4 = Allow none",
    },
    {
        "name": "impcntr",
        "group": "_comp",
        "label": "Allow Immigrants from Poorer Countries Outside Europe (1-4)",
        "description": "How about people from the poorer countries outside Europe?",
        "min": 1,
        "max": 4,
        "min_label": "1 = Allow many to come and live here",
        "max_label": "4 = Allow none",
    },
    {
        "name": "imbgeco",
        "group": "_comp",
        "label": "Immigration Good or Bad for Economy (0-10)",
        "description": "Would you say it is generally bad or good for your country's economy that people come to live here from other countries?",
        "min": 0,
        "max": 10,
        "min_label": "0 = Bad for the economy",
        "max_label": "10 = Good for the economy",
    },
    {
        "name": "imwbcnt",
        "group": "_comp",
        "label": "Immigrants Make Country Worse or Better Place (0-10)",
        "description": "Is your country made a worse or a better place to live by people coming to live here from other countries?",
        "min": 0,
        "max": 10,
        "min_label": "0 = Worse place to live",
        "max_label": "10 = Better place to live",
    },
    {
        "name": "gincdif",
        "group": "_comp",
        "label": "Government Should Reduce Income Differences (1-5)",
        "description": "The government should take measures to reduce differences in income levels.",
        "min": 1,
        "max": 5,
        "min_label": "1 = Agree strongly",
        "max_label": "5 = Disagree strongly",
    },
    {
        "name": "lrnobed",
        "group": "_comp",
        "label": "Obedience & Respect for Authority Important (1-5)",
        "description": "Obedience and respect for authority are the most important virtues children should learn.",
        "min": 1,
        "max": 5,
        "min_label": "1 = Agree strongly",
        "max_label": "5 = Disagree strongly",
    },
    {
        "name": "hmsacld",
        "group": "_comp",
        "label": "Gay & Lesbian Couples Right to Adopt Children (1-5)",
        "description": "Gay male and lesbian couples should have the same rights to adopt children as straight couples.",
        "min": 1,
        "max": 5,
        "min_label": "1 = Agree strongly",
        "max_label": "5 = Disagree strongly",
    },
    # 3 Triv Anchors
    {
        "name": "crmvct",
        "group": "_triv",
        "label": "Respondent/Household Victim of Burglary/Assault (1-2)",
        "description": "Have you or a member of your household been the victim of a burglary or assault in the last 5 years?",
        "min": 1,
        "max": 2,
        "min_label": "1 = Yes",
        "max_label": "2 = No",
    },
    {
        "name": "aesfdrk",
        "group": "_triv",
        "label": "Feeling of Safety Walking Alone After Dark (1-4)",
        "description": "How safe do you — or would you — feel walking alone in this area after dark?",
        "min": 1,
        "max": 4,
        "min_label": "1 = Very safe",
        "max_label": "4 = Very unsafe",
    },
    {
        "name": "health",
        "group": "_triv",
        "label": "Subjective General Health (1-5)",
        "description": "How is your health in general? Would you say it is...",
        "min": 1,
        "max": 5,
        "min_label": "1 = Very good",
        "max_label": "5 = Very bad",
    },
    # 11 Z_sys Variables
    {
        "name": "stfdem",
        "group": "Z_sys",
        "label": "Satisfaction with Democracy (0-10)",
        "description": "On the whole, how satisfied are you with the way democracy works in your country?",
        "min": 0,
        "max": 10,
        "min_label": "0 = Extremely dissatisfied",
        "max_label": "10 = Extremely satisfied",
    },
    {
        "name": "trstlgl",
        "group": "Z_sys",
        "label": "Trust in the Legal System (0-10)",
        "description": "How much do you personally trust the legal system?",
        "min": 0,
        "max": 10,
        "min_label": "0 = No trust at all",
        "max_label": "10 = Complete trust",
    },
    {
        "name": "psppsgva",
        "group": "Z_sys",
        "label": "Political System Allows People to Have a Say (1-5)",
        "description": "How much would you say the political system in your country allows people like you to have a say in what the government does?",
        "min": 1,
        "max": 5,
        "min_label": "1 = Not at all",
        "max_label": "5 = A great deal",
    },
    {
        "name": "psppipla",
        "group": "Z_sys",
        "label": "Political System Allows People to Influence Politics (1-5)",
        "description": "How much would you say that the political system in your country allows people like you to have an influence on politics?",
        "min": 1,
        "max": 5,
        "min_label": "1 = Not at all",
        "max_label": "5 = A great deal",
    },
    {
        "name": "vote",
        "group": "Z_sys",
        "label": "Voted Last National Election (1-3)",
        "description": "Did you vote in the last national election?",
        "min": 1,
        "max": 3,
        "min_label": "1 = Yes",
        "max_label": "3 = Not eligible (2 = No)",
    },
    {
        "name": "clsprty",
        "group": "Z_sys",
        "label": "Feel Closer to a Particular Party (1-2)",
        "description": "Is there a particular political party you feel closer to than all the other parties?",
        "min": 1,
        "max": 2,
        "min_label": "1 = Yes",
        "max_label": "2 = No",
    },
    {
        "name": "polintr",
        "group": "Z_sys",
        "label": "How Interested in Politics (1-4)",
        "description": "How interested would you say you are in politics?",
        "min": 1,
        "max": 4,
        "min_label": "1 = Very interested",
        "max_label": "4 = Not at all interested",
    },
    {
        "name": "bctprd",
        "group": "Z_sys",
        "label": "Boycotted Certain Products Last 12 Months (1-2)",
        "description": "During the last 12 months, have you boycotted certain products as a way of improving things or preventing things from going wrong?",
        "min": 1,
        "max": 2,
        "min_label": "1 = Yes",
        "max_label": "2 = No",
    },
    {
        "name": "ipfrule",
        "group": "Z_sys",
        "label": "Important to Follow Rules (1-6)",
        "description": "Schwartz PVQ: She/he believes that people should do what they're told and follow rules at all times, even when no-one is watching.",
        "min": 1,
        "max": 6,
        "min_label": "1 = Very much like me",
        "max_label": "6 = Not like me at all",
    },
    {
        "name": "ipcrtiv",
        "group": "Z_sys",
        "label": "Important to Think New Ideas & Being Creative (1-6)",
        "description": "Schwartz PVQ: Thinking up new ideas and being creative is important to her/him. She/he likes to do things in her/his own original way.",
        "min": 1,
        "max": 6,
        "min_label": "1 = Very much like me",
        "max_label": "6 = Not like me at all",
    },
    {
        "name": "impdiff",
        "group": "Z_sys",
        "label": "Important to Try New and Different Things (1-6)",
        "description": "Schwartz PVQ: She/he likes surprises and is always looking for new things to do. She/he thinks it is important to do lots of different things in life.",
        "min": 1,
        "max": 6,
        "min_label": "1 = Very much like me",
        "max_label": "6 = Not like me at all",
    },
    # Composite Semantic Scores
    {
        "name": "fake_neutral_score",
        "group": "Semantic_Score",
        "label": "Fake-Neutral Refuge Risk Score (0-1)",
        "description": "Composite score combining _comp midpoint pile-up with systemic legitimacy weight (high = suspicious centrist refuge).",
        "min": 0,
        "max": 1,
        "min_label": "0.0 = Genuine/Consistent",
        "max_label": "1.0 = High Fake-Neutral Risk",
    },
    {
        "name": "ceiling_desirability_score",
        "group": "Semantic_Score",
        "label": "Ceiling Social Desirability Score (0-1)",
        "description": "Detects Prosistema_Plus respondents reporting ceiling satisfaction despite adverse biographical anchors (_triv).",
        "min": 0,
        "max": 1,
        "min_label": "0.0 = Consistent",
        "max_label": "1.0 = High Ceiling Desirability",
    },
]

_ENGLISH_ROLE_MAP = {
    "E0": "H0 Bayesian Floor (5-Band Target) [L5.0]",
    "E1": "Raw Baseline (12 Core Feats, 5-Band Target) [L5.0]",
    "E2": "Imputation Ablation Gate (Hot-Deck vs. MICE) [L5.0]",
    "E3": "Ablation H1-A (Evasion & 6/66 Routing) [L5.1]",
    "E4": "Ablation H1-B (Archetype Systemic SVC + False-Neutral/Ceiling) [L5.2]",
    "E5": "Ablation H1-C (Domain Continuous Means) [L5.3]",
    "E6": "H1 Full Semantic FE + Reweighted (5-Band Target) [L5.3]",
    "E7": "Ablation H1-D (Archetype-Stratified cKDTree Synthetics) [L5.3]",
    "E8": "H1 Optimized Production Ceiling (Permutation Pruned + Tuned) [L5.3]",
}


def _normalize_ablation_records(records: list[dict[str, Any]]) -> list[dict[str, Any]]:
    """Ensures all ablation table column headers and role descriptions are strictly in English."""
    normalized = []
    for row in records:
        exp_id = str(row.get("ID_Exp") or row.get("Experiment_ID") or "").strip()
        raw_role = str(row.get("Hypothesis_Role") or row.get("Hipotesis_Rol") or "").strip()
        role_en = _ENGLISH_ROLE_MAP.get(exp_id, raw_role)
        normalized.append({
            "Experiment_ID": exp_id,
            "Hypothesis_Role": role_en,
            "Results": str(row.get("Results") or ""),
            "Interpretation": str(row.get("Interpretation") or ""),
        })
    return normalized


def _connect_ro() -> duckdb.DuckDBPyConnection:
    return duckdb.connect(str(DB_PATH), read_only=True)


def fetch_ablation_and_audits() -> dict[str, Any]:
    with _connect_ro() as con:
        tables = {r[0] for r in con.execute("SHOW TABLES").fetchall()}
        raw_ablation = (
            con.execute("SELECT * FROM l5_ablation_chart").df().fillna("").to_dict(orient="records")
            if "l5_ablation_chart" in tables
            else []
        )
        gr_audit = (
            con.execute("SELECT * FROM l10_golden_rules_audit").df().fillna("").to_dict(orient="records")
            if "l10_golden_rules_audit" in tables
            else []
        )
        wilcoxon = (
            con.execute("SELECT * FROM l10_wilcoxon_audit").df().fillna("").to_dict(orient="records")
            if "l10_wilcoxon_audit" in tables
            else []
        )
    return {
        "ablation_chart": _normalize_ablation_records(raw_ablation),
        "golden_rules": gr_audit,
        "wilcoxon_tests": wilcoxon,
    }


def fetch_univariate_stats(var_name: str, ecogroup: str = "ALL", cntry: str = "ALL") -> dict[str, Any]:
    z_sys_info: dict[str, dict[str, Any]] = {
        "stfdem": {"axis": "systemic_satisfaction", "label": "Satisfaction with democracy", "isolated_from_x": True},
        "trstlgl": {"axis": "institutional_trust", "label": "Trust in the legal system", "isolated_from_x": True},
        "lawobey": {"axis": "systemic_norm", "label": "Citizens should always obey laws", "isolated_from_x": True},
        "psppsgva": {"axis": "political_efficacy", "label": "Political system allows say in government", "isolated_from_x": True},
        "psppipla": {"axis": "political_efficacy", "label": "Political system allows influence on politics", "isolated_from_x": True},
        "vote": {"axis": "civic_participation", "label": "Voted in last national election", "isolated_from_x": True},
        "clsprty": {"axis": "partisan_attachment", "label": "Feel close to a particular party", "isolated_from_x": True},
        "polintr": {"axis": "political_engagement", "label": "How interested in politics", "isolated_from_x": True},
        "pbldmn": {"axis": "civic_action", "label": "Taken part in lawful public demonstration", "isolated_from_x": True},
        "bctprd": {"axis": "civic_action", "label": "Boycotted certain products last 12 months", "isolated_from_x": True},
        "sgnptit": {"axis": "civic_action", "label": "Signed petition last 12 months", "isolated_from_x": True},
        "pstplonl": {"axis": "civic_action", "label": "Posted/shared political content online", "isolated_from_x": True},
        "ipfrule": {"axis": "schwartz_values", "label": "Important to do what is told and follow rules", "isolated_from_x": True},
        "ipcrtiv": {"axis": "schwartz_values", "label": "Important to think new ideas and be creative", "isolated_from_x": True},
        "impdiff": {"axis": "schwartz_values", "label": "Important to try new and different things in life", "isolated_from_x": True},
    }

    fallback_tables = [
        "l8_ess11_semantic_fe",
        "l5_ess11_locked",
        "l4_ess11_screened",
        "l3_ess11_enriched",
    ]

    def _resolve_var_source(con: Any, target_var: str) -> tuple[str | None, str | None, dict[str, Any]]:
        existing_tables = {r[0] for r in con.execute("SHOW TABLES").fetchall()}
        target_low = target_var.strip().lower()

        chosen_table: str | None = None
        chosen_col: str | None = None

        for tbl in fallback_tables:
            if tbl not in existing_tables:
                continue
            cols = [str(r[0]) for r in con.execute(f'DESCRIBE "{tbl}"').fetchall()]
            col_map = {c.lower(): c for c in cols}
            if target_low in col_map:
                chosen_table = tbl
                chosen_col = col_map[target_low]
                break

        meta: dict[str, Any] = {}
        if "l0_valid_cols" in existing_tables and chosen_col is not None:
            row = con.execute(
                """
                SELECT sector, description, range_str, var_kind
                FROM l0_valid_cols
                WHERE LOWER(var_name) = LOWER(?)
                LIMIT 1
                """,
                [chosen_col],
            ).fetchone()
            if row:
                meta = {
                    "sector": row[0],
                    "description": row[1],
                    "range_str": row[2],
                    "var_kind": row[3],
                }

        z_meta = z_sys_info.get(target_low)
        if z_meta:
            meta = {
                **meta,
                "is_z_sys": True,
                "z_sys_axis": z_meta["axis"],
                "z_sys_label": z_meta["label"],
                "isolated_from_x": z_meta["isolated_from_x"],
            }
        else:
            meta = {
                **meta,
                "is_z_sys": False,
                "z_sys_axis": None,
                "z_sys_label": None,
                "isolated_from_x": False,
            }

        return chosen_table, chosen_col, meta

    with _connect_ro() as con:
        src_table, col_exact, var_meta = _resolve_var_source(con, var_name)
        if not src_table or not col_exact:
            raise ValueError(
                f"Variable '{var_name}' not found in available DuckDB tables ({', '.join(fallback_tables)})."
            )

        tbl_cols = {str(r[0]).lower() for r in con.execute(f'DESCRIBE "{src_table}"').fetchall()}
        weight_expr = "COALESCE(anweight, 1.0)" if "anweight" in tbl_cols else "1.0"

        where_clauses = [f'"{col_exact}" IS NOT NULL']
        params: list[Any] = []
        if ecogroup != "ALL" and "ecogroup" in tbl_cols:
            where_clauses.append("ecogroup = ?")
            params.append(ecogroup)
        if cntry != "ALL" and "cntry" in tbl_cols:
            where_clauses.append("UPPER(TRIM(cntry)) = ?")
            params.append(cntry.upper())

        sql = (
            f'SELECT "{col_exact}" AS val, {weight_expr} AS w '
            f'FROM "{src_table}" WHERE {" AND ".join(where_clauses)}'
        )
        df = con.execute(sql, params).df()

    if df.empty:
        return {
            "variable": var_name,
            "source_table": src_table,
            "meta": var_meta,
            "filters": {"ecogroup": ecogroup, "cntry": cntry},
            "n_valid": 0,
            "stats": {},
            "histogram": [],
        }

    x = pd.to_numeric(df["val"], errors="coerce").to_numpy(dtype=np.float64)
    w = pd.to_numeric(df["w"], errors="coerce").fillna(1.0).to_numpy(dtype=np.float64)
    valid = np.isfinite(x) & np.isfinite(w) & (w > 0)
    x, w = x[valid], w[valid]

    if len(x) == 0:
        return {
            "variable": var_name,
            "source_table": src_table,
            "meta": var_meta,
            "filters": {"ecogroup": ecogroup, "cntry": cntry},
            "n_valid": 0,
            "stats": {},
            "histogram": [],
        }

    w_norm = w / np.sum(w)

    order = np.argsort(x)
    q25, q50, q75 = np.interp([0.25, 0.50, 0.75], np.cumsum(w_norm[order]), x[order])
    w_mean = float(np.sum(w_norm * x))
    w_std = float(np.sqrt(np.sum(w_norm * (x - w_mean) ** 2)))

    if len(np.unique(x)) <= 15:
        vals, inv = np.unique(x, return_inverse=True)
        w_sums = np.bincount(inv, weights=w_norm)
        raw_counts = np.bincount(inv)
        hist = [
            {
                "bin": str(int(v)) if float(v).is_integer() else str(round(float(v), 2)),
                "weighted_pct": round(float(wp * 100), 2),
                "count": int(c),
            }
            for v, wp, c in zip(vals, w_sums, raw_counts)
        ]
    else:
        counts, edges = np.histogram(x, bins=10, weights=w_norm)
        raw_c, _ = np.histogram(x, bins=10)
        hist = [
            {
                "bin": f"{edges[i]:.2f}-{edges[i+1]:.2f}",
                "weighted_pct": round(float(counts[i] * 100), 2),
                "count": int(raw_c[i]),
            }
            for i in range(len(counts))
        ]

    return {
        "variable": var_name,
        "source_table": src_table,
        "meta": var_meta,
        "filters": {"ecogroup": ecogroup, "cntry": cntry},
        "n_valid": int(len(x)),
        "stats": {
            "weighted_mean": round(w_mean, 4),
            "weighted_std": round(w_std, 4),
            "q25": round(float(q25), 4),
            "median": round(float(q50), 4),
            "q75": round(float(q75), 4),
            "iqr": round(float(q75 - q25), 4),
            "min": round(float(np.min(x)), 4),
            "max": round(float(np.max(x)), 4),
        },
        "histogram": hist,
    }


def fetch_multivariate_eda() -> dict[str, Any]:
    focus_cols = [c["name"] for c in VARIABLE_CATALOG]
    with _connect_ro() as con:
        avail_cols = {r[0] for r in con.execute("DESCRIBE l8_ess11_semantic_fe").fetchall()}
        cols = [c for c in focus_cols if c in avail_cols]
        extra_cols = [c for c in ("cntry", "ecogroup", "macro_region", "macro_region_fc", "anweight") if c in avail_cols]
        select_str = ", ".join([f'"{c}"' for c in cols] + extra_cols)
        df = con.execute(f"SELECT {select_str} FROM l8_ess11_semantic_fe").df()

    w = pd.to_numeric(df["anweight"], errors="coerce").fillna(1.0)

    MACRO_REGION_NAMES = {0: "eastern", 1: "western", 2: "northern", 3: "southern"}
    if "macro_region" not in df.columns:
        if "macro_region_fc" in df.columns:
            df["macro_region"] = df["macro_region_fc"].map(MACRO_REGION_NAMES).fillna("unknown")
        else:
            df["macro_region"] = "unknown"
    if "ecogroup" not in df.columns:
        df["ecogroup"] = "unknown"

    ct = pd.crosstab(
        df["svc_sys_pred"].map(SYS_PROFILE_MAP),
        df["lrscale_band"].map(BAND_LABELS),
        values=w,
        aggfunc="sum",
        normalize="index",
    ).mul(100.0).round(2)

    by_eco = (
        df.groupby("ecogroup", as_index=False)
        .agg(
            n_respondents=("lrscale", "count"),
            mean_lrscale=("lrscale", "mean"),
            fake_neutral_avg=("fake_neutral_score", "mean"),
            ceiling_desirability_avg=("ceiling_desirability_score", "mean"),
        )
        .round(4)
        .to_dict(orient="records")
    )

    by_country = (
        df.groupby(["cntry", "ecogroup", "macro_region"], as_index=False)
        .agg(
            n_respondents=("lrscale", "count"),
            mean_lrscale=("lrscale", "mean"),
            midpoint5_pct=("lrscale", lambda s: float((s == 5).mean() * 100.0)),
            fake_neutral_avg=("fake_neutral_score", "mean"),
        )
        .round(3)
        .sort_values("mean_lrscale")
        .to_dict(orient="records")
    )

    corr_subset = [c for c in cols if c not in {"lrscale_band", "svc_sys_pred"} and df[c].nunique(dropna=True) > 1]
    rho_mat, _ = spearmanr(df[corr_subset].fillna(df[corr_subset].median()))

    return {
        "band_by_systemic_profile_pct": ct.to_dict(orient="index"),
        "by_ecogroup": by_eco,
        "by_country": by_country,
        "spearman_correlation": {
            "columns": corr_subset,
            "matrix": np.round(np.nan_to_num(rho_mat, nan=0.0), 3).tolist(),
        },
    }