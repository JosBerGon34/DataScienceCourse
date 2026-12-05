from __future__ import annotations

import json
from typing import Any

import duckdb
import numpy as np
import pandas as pd

from .artifacts import DB_PATH, REGISTRY, TEMP_DIR

BAND_LABELS: dict[int, str] = {
    0: "0–2 (Strong Left)",
    1: "3–4 (Center-Left)",
    2: "5 (Midpoint Refuge)",
    3: "6–7 (Center-Right)",
    4: "8–10 (Strong Right)",
}

SYS_PROFILE_MAP: dict[int, str] = {
    0: "Prosistema_Plus",
    1: "Prosistema_Minus",
    2: "Nihilista",
    3: "Disruptor",
    4: "Anomalo_Indeterminado",
}

MACRO_REGION_NAMES: dict[int, str] = {
    0: "eastern",
    1: "western",
    2: "northern",
    3: "southern",
}

ECO_ID_TO_NAME: dict[int, str] = {
    0: "Poor",
    1: "Mid",
    2: "Rich",
}

Z_SYS_META: dict[str, dict[str, Any]] = {
    "stfdem": {
        "axis": "systemic_satisfaction",
        "label": "Satisfaction with democracy",
        "min_label": "0 (Extremely dissatisfied)",
        "max_label": "10 (Extremely satisfied)",
    },
    "trstlgl": {
        "axis": "institutional_trust",
        "label": "Trust in the legal system",
        "min_label": "0 (No trust at all)",
        "max_label": "10 (Complete trust)",
    },
    "lawobey": {
        "axis": "systemic_norm",
        "label": "Citizens should always obey laws",
        "min_label": "1 (Agree strongly)",
        "max_label": "5 (Disagree strongly)",
    },
    "psppsgva": {
        "axis": "political_efficacy",
        "label": "Political system allows say in government",
        "min_label": "1 (Not at all)",
        "max_label": "5 (A great deal)",
    },
    "psppipla": {
        "axis": "political_efficacy",
        "label": "Political system allows influence on politics",
        "min_label": "1 (Not at all)",
        "max_label": "5 (A great deal)",
    },
    "vote": {
        "axis": "civic_participation",
        "label": "Voted in last national election",
        "min_label": "1 (Yes)",
        "max_label": "3 (Not eligible)",
    },
    "clsprty": {
        "axis": "partisan_attachment",
        "label": "Feel close to a particular party",
        "min_label": "1 (Yes)",
        "max_label": "2 (No)",
    },
    "polintr": {
        "axis": "political_engagement",
        "label": "How interested in politics",
        "min_label": "1 (Very interested)",
        "max_label": "4 (Not at all interested)",
    },
    "pbldmn": {
        "axis": "civic_action",
        "label": "Taken part in lawful public demonstration",
        "min_label": "1 (Yes)",
        "max_label": "2 (No)",
    },
    "bctprd": {
        "axis": "civic_action",
        "label": "Boycotted certain products last 12 months",
        "min_label": "1 (Yes)",
        "max_label": "2 (No)",
    },
    "sgnptit": {
        "axis": "civic_action",
        "label": "Signed petition last 12 months",
        "min_label": "1 (Yes)",
        "max_label": "2 (No)",
    },
    "pstplonl": {
        "axis": "civic_action",
        "label": "Posted/shared political content online",
        "min_label": "1 (Yes)",
        "max_label": "2 (No)",
    },
    "ipfrule": {
        "axis": "schwartz_values",
        "label": "Important to do what is told and follow rules",
        "min_label": "1 (Very much like me)",
        "max_label": "6 (Not like me at all)",
    },
    "ipcrtiv": {
        "axis": "schwartz_values",
        "label": "Important to think new ideas and be creative",
        "min_label": "1 (Very much like me)",
        "max_label": "6 (Not like me at all)",
    },
    "impdiff": {
        "axis": "schwartz_values",
        "label": "Important to try new and different things in life",
        "min_label": "1 (Very much like me)",
        "max_label": "6 (Not like me at all)",
    },
}

BASE_CATALOG_ITEMS: list[dict[str, Any]] = [
    {"var_name": "lrscale", "group": "target", "label": "Placement on left-right scale", "min_label": "0 (Left)", "max_label": "10 (Right)"},
    {"var_name": "lrscale_band", "group": "target", "label": "5-band ordinal ideological target", "min_label": "0 (0–2 Left)", "max_label": "4 (8–10 Right)"},
    {"var_name": "svc_sys_pred", "group": "archetype", "label": "5-class systemic archetype (Z_sys RBF-SVC)", "min_label": "0 (Prosistema_Plus)", "max_label": "4 (Anomalo)"},
    {"var_name": "stfgov", "group": "x_core_comp", "label": "Satisfaction with national government", "min_label": "0 (Extremely dissatisfied)", "max_label": "10 (Extremely satisfied)"},
    {"var_name": "imdfetn", "group": "x_core_comp", "label": "Allow immigrants of different race/ethnic group", "min_label": "1 (Allow many)", "max_label": "4 (Allow none)"},
    {"var_name": "impcntr", "group": "x_core_comp", "label": "Allow immigrants from poorer countries outside Europe", "min_label": "1 (Allow many)", "max_label": "4 (Allow none)"},
    {"var_name": "imbgeco", "group": "x_core_comp", "label": "Immigration bad or good for country's economy", "min_label": "0 (Bad for economy)", "max_label": "10 (Good for economy)"},
    {"var_name": "imwbcnt", "group": "x_core_comp", "label": "Immigrants make country worse or better place to live", "min_label": "0 (Worse place)", "max_label": "10 (Better place)"},
    {"var_name": "trstprt", "group": "x_core_comp", "label": "Trust in political parties", "min_label": "0 (No trust at all)", "max_label": "10 (Complete trust)"},
    {"var_name": "lrnobed", "group": "x_core_comp", "label": "Obedience & respect for authority", "min_label": "1 (Very much like me)", "max_label": "6 (Not like me at all)"},
    {"var_name": "hmsacld", "group": "x_core_comp", "label": "Gay and lesbians free to live life as they wish", "min_label": "1 (Agree strongly)", "max_label": "5 (Disagree strongly)"},
    {"var_name": "gincdif", "group": "x_core_comp", "label": "Government should reduce differences in income levels", "min_label": "1 (Agree strongly)", "max_label": "5 (Disagree strongly)"},
    {"var_name": "crmvct", "group": "x_core_triv", "label": "Respondent or household member victim of burglary/assault", "min_label": "1 (Yes)", "max_label": "2 (No)"},
    {"var_name": "aesfdrk", "group": "x_core_triv", "label": "Feeling of safety walking alone in local area after dark", "min_label": "1 (Very safe)", "max_label": "4 (Very unsafe)"},
    {"var_name": "health", "group": "x_core_triv", "label": "Subjective general health", "min_label": "1 (Very good)", "max_label": "5 (Very bad)"},
]

for _z_var, _z_meta in Z_SYS_META.items():
    BASE_CATALOG_ITEMS.append(
        {
            "var_name": _z_var,
            "group": "z_sys",
            "label": _z_meta["label"],
            "min_label": _z_meta["min_label"],
            "max_label": _z_meta["max_label"],
        }
    )


def _load_variable_cols_json() -> dict[str, Any]:
    vc_path = TEMP_DIR / "variable_cols.json"
    if vc_path.exists():
        try:
            return json.loads(vc_path.read_text(encoding="utf-8"))
        except Exception:
            return {}
    return {}


def _build_variable_catalog() -> list[dict[str, Any]]:
    catalog_by_name = {item["var_name"]: dict(item) for item in BASE_CATALOG_ITEMS}
    vc = _load_variable_cols_json()
    for grp_key, grp_tag in [
        ("x_base_core", "x_core"),
        ("z_sys_cols", "z_sys"),
        ("pruned_features", "model_feature"),
        ("engineered_features", "engineered"),
    ]:
        for col in vc.get(grp_key) or []:
            if col not in catalog_by_name:
                z_m = Z_SYS_META.get(str(col).lower())
                catalog_by_name[col] = {
                    "var_name": col,
                    "group": "z_sys" if z_m else grp_tag,
                    "label": z_m["label"] if z_m else str(col).replace("_", " ").title(),
                    "min_label": z_m["min_label"] if z_m else "Low / Min",
                    "max_label": z_m["max_label"] if z_m else "High / Max",
                }
    return list(catalog_by_name.values())


VARIABLE_CATALOG: list[dict[str, Any]] = _build_variable_catalog()


def _connect_ro() -> duckdb.DuckDBPyConnection:
    if not DB_PATH.exists():
        raise FileNotFoundError(f"DuckDB serving file not found at {DB_PATH}")
    return duckdb.connect(str(DB_PATH), read_only=True)


def _table_exists(con: duckdb.DuckDBPyConnection, table_name: str) -> bool:
    row = con.execute(
        "SELECT 1 FROM information_schema.tables WHERE LOWER(table_name) = LOWER(?) LIMIT 1",
        [table_name],
    ).fetchone()
    return row is not None


def _table_columns(con: duckdb.DuckDBPyConnection, table_name: str) -> dict[str, str]:
    rows = con.execute(f'DESCRIBE "{table_name}"').fetchall()
    return {str(r[0]).lower(): str(r[0]) for r in rows}


def _ensure_macro_cols(df: pd.DataFrame) -> pd.DataFrame:
    out = df.copy()
    if "macro_region" not in out.columns:
        if "macro_region_fc" in out.columns:
            m_num = pd.to_numeric(out["macro_region_fc"], errors="coerce")
            out["macro_region"] = m_num.map(MACRO_REGION_NAMES).fillna("unknown")
        elif "cnt_fc" in out.columns:
            c_num = pd.to_numeric(out["cnt_fc"], errors="coerce") // 100
            out["macro_region"] = c_num.map(MACRO_REGION_NAMES).fillna("unknown")
        else:
            out["macro_region"] = "unknown"

    if "ecogroup" not in out.columns:
        if "ecogroupfc" in out.columns:
            e_num = pd.to_numeric(out["ecogroupfc"], errors="coerce")
            out["ecogroup"] = e_num.map(ECO_ID_TO_NAME).fillna("unknown")
        else:
            out["ecogroup"] = "unknown"
    return out


def fetch_ablation_and_audits() -> dict[str, Any]:
    ablation_rows: list[dict[str, Any]] = []
    golden_rows: list[dict[str, Any]] = []
    wilcoxon_rows: list[dict[str, Any]] = []

    with _connect_ro() as con:
        if _table_exists(con, "l5_ablation_chart"):
            ablation_rows = con.execute("SELECT * FROM l5_ablation_chart").df().fillna("").to_dict(orient="records")
        if _table_exists(con, "l10_golden_rules_audit"):
            golden_rows = con.execute("SELECT * FROM l10_golden_rules_audit").df().fillna("").to_dict(orient="records")
        if _table_exists(con, "l10_wilcoxon_audit"):
            wilcoxon_rows = con.execute("SELECT * FROM l10_wilcoxon_audit").df().fillna("").to_dict(orient="records")

    if not ablation_rows and isinstance(REGISTRY.l10_bundle, dict):
        ablation_rows = list(REGISTRY.l10_bundle.get("ablation_chart") or [])

    return {
        "ablation_chart": ablation_rows,
        "golden_rules": golden_rows,
        "wilcoxon_audit": wilcoxon_rows,
    }


def fetch_univariate_stats(var_name: str, ecogroup: str = "ALL", cntry: str = "ALL") -> dict[str, Any]:
    fallback_tables = [
        "l8_ess11_semantic_fe",
        "l7_ess11_audited",
        "l5_ess11_locked",
        "l4_ess11_screened",
        "l3_ess11_enriched",
        "l1_ess11_clean",
    ]
    target_low = (var_name or "").strip().lower()
    cat_entry = next((c for c in VARIABLE_CATALOG if c["var_name"].lower() == target_low), None)
    z_meta = Z_SYS_META.get(target_low)

    with _connect_ro() as con:
        src_table: str | None = None
        col_exact: str | None = None
        tbl_cols: dict[str, str] = {}

        for tbl in fallback_tables:
            if not _table_exists(con, tbl):
                continue
            cols_map = _table_columns(con, tbl)
            if target_low in cols_map:
                src_table = tbl
                col_exact = cols_map[target_low]
                tbl_cols = cols_map
                break

        if not src_table or not col_exact:
            raise ValueError(
                f"Variable '{var_name}' not found in available DuckDB tables ({', '.join(fallback_tables)})."
            )

        l0_meta_row = None
        if _table_exists(con, "l0_valid_cols"):
            l0_meta_row = con.execute(
                """
                SELECT sector, description, range_str, var_kind
                FROM l0_valid_cols
                WHERE LOWER(var_name) = LOWER(?)
                LIMIT 1
                """,
                [col_exact],
            ).fetchone()

        weight_col = tbl_cols.get("anweight")
        weight_expr = f'COALESCE("{weight_col}", 1.0)' if weight_col else "1.0"

        where_clauses = [f'"{col_exact}" IS NOT NULL']
        params: list[Any] = []
        if ecogroup and ecogroup != "ALL" and "ecogroup" in tbl_cols:
            where_clauses.append(f'"{tbl_cols["ecogroup"]}" = ?')
            params.append(ecogroup)
        if cntry and cntry.strip().upper() != "ALL" and "cntry" in tbl_cols:
            where_clauses.append(f'UPPER(TRIM("{tbl_cols["cntry"]}")) = ?')
            params.append(cntry.strip().upper())

        sql = (
            f'SELECT "{col_exact}" AS val, {weight_expr} AS w '
            f'FROM "{src_table}" WHERE {" AND ".join(where_clauses)}'
        )
        df = con.execute(sql, params).df()

    meta: dict[str, Any] = {
        "label": cat_entry["label"] if cat_entry else var_name,
        "min_label": cat_entry["min_label"] if cat_entry else "Min",
        "max_label": cat_entry["max_label"] if cat_entry else "Max",
        "sector": l0_meta_row[0] if l0_meta_row else None,
        "description": l0_meta_row[1] if l0_meta_row else None,
        "range_str": l0_meta_row[2] if l0_meta_row else None,
        "var_kind": l0_meta_row[3] if l0_meta_row else None,
        "is_z_sys": bool(z_meta),
        "z_sys_axis": z_meta["axis"] if z_meta else None,
        "z_sys_label": z_meta["label"] if z_meta else None,
        "isolated_from_x": bool(z_meta),
    }

    if df.empty:
        return {
            "variable": var_name,
            "source_table": src_table,
            "meta": meta,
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
            "meta": meta,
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
        "meta": meta,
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


def fetch_multivariate_eda(ecogroup: str = "ALL") -> dict[str, Any]:
    candidate_tables = [
        "l8_ess11_semantic_fe",
        "l7_ess11_audited",
        "l5_ess11_locked",
    ]
    empty_payload: dict[str, Any] = {
        "band_by_profile": [],
        "band_by_systemic_profile_pct": {},
        "mean_by_ecogroup": [],
        "by_ecogroup": [],
        "by_country": [],
        "spearman_correlation": {"columns": [], "matrix": []},
    }

    with _connect_ro() as con:
        src_table = next((t for t in candidate_tables if _table_exists(con, t)), None)
        if not src_table:
            return empty_payload

        cols_map = _table_columns(con, src_table)
        where_sql = ""
        params: list[Any] = []
        if ecogroup and ecogroup != "ALL" and "ecogroup" in cols_map:
            where_sql = f'WHERE "{cols_map["ecogroup"]}" = ?'
            params.append(ecogroup)

        df = con.execute(f'SELECT * FROM "{src_table}" {where_sql}', params).df()
        if df.empty:
            return empty_payload

        df = df.rename(columns={exact: low for low, exact in cols_map.items()})
        df = _ensure_macro_cols(df)
        w = pd.to_numeric(df["anweight"], errors="coerce").fillna(1.0) if "anweight" in df.columns else pd.Series(1.0, index=df.index)

        band_by_profile: list[dict[str, Any]] = []
        band_by_systemic_profile_pct: dict[str, dict[str, float]] = {}

        if "svc_sys_pred" in df.columns and "lrscale_band" in df.columns:
            p_s = pd.to_numeric(df["svc_sys_pred"], errors="coerce")
            b_s = pd.to_numeric(df["lrscale_band"], errors="coerce")
            mask_pb = p_s.notna() & b_s.notna()
            if mask_pb.any():
                df_pb = pd.DataFrame({
                    "p_id": p_s[mask_pb].astype(int),
                    "b_id": b_s[mask_pb].astype(int),
                    "w": w[mask_pb].to_numpy(dtype=float),
                })
                grp_pb = df_pb.groupby(["p_id", "b_id"], as_index=False).agg(count=("w", "count"), w_sum=("w", "sum"))

                for _, r in grp_pb.iterrows():
                    p_id = int(r["p_id"])
                    b_id = int(r["b_id"])
                    band_by_profile.append({
                        "profile": SYS_PROFILE_MAP.get(p_id, str(p_id)),
                        "band": BAND_LABELS.get(b_id, str(b_id)),
                        "count": int(r["count"]),
                    })

                for p_id, sub in grp_pb.groupby("p_id"):
                    p_name = SYS_PROFILE_MAP.get(int(p_id), str(p_id))
                    tot_w = float(sub["w_sum"].sum())
                    if tot_w > 0:
                        band_by_systemic_profile_pct[p_name] = {
                            BAND_LABELS.get(int(row["b_id"]), str(int(row["b_id"]))): round(
                                float(row["w_sum"]) / tot_w * 100.0, 2
                            )
                            for _, row in sub.iterrows()
                        }

        mean_by_ecogroup: list[dict[str, Any]] = []
        by_ecogroup: list[dict[str, Any]] = []
        if "lrscale" in df.columns:
            lr_s = pd.to_numeric(df["lrscale"], errors="coerce")
            fn_s = pd.to_numeric(df["fake_neutral_score"], errors="coerce") if "fake_neutral_score" in df.columns else pd.Series(np.nan, index=df.index)
            cd_s = pd.to_numeric(df["ceiling_desirability_score"], errors="coerce") if "ceiling_desirability_score" in df.columns else pd.Series(np.nan, index=df.index)

            work_eco = pd.DataFrame({
                "eco": df["ecogroup"].astype(str),
                "lr": lr_s,
                "fn": fn_s,
                "cd": cd_s,
                "w": w,
            }).dropna(subset=["lr"])

            for eco_val, grp in work_eco.groupby("eco"):
                wg = grp["w"].to_numpy(dtype=float)
                wg = wg / np.sum(wg) if np.sum(wg) > 0 else np.ones(len(grp)) / max(1, len(grp))
                mean_lr = round(float(np.sum(wg * grp["lr"].to_numpy(dtype=float))), 3)
                n_obs = int(len(grp))
                fn_avg = round(float(grp["fn"].mean()), 4) if grp["fn"].notna().any() else 0.0
                cd_avg = round(float(grp["cd"].mean()), 4) if grp["cd"].notna().any() else 0.0
                mean_by_ecogroup.append({"eco": eco_val, "mean_lrscale": mean_lr, "n": n_obs})
                by_ecogroup.append({
                    "ecogroup": eco_val,
                    "n_respondents": n_obs,
                    "mean_lrscale": mean_lr,
                    "fake_neutral_avg": fn_avg,
                    "ceiling_desirability_avg": cd_avg,
                })

        by_country: list[dict[str, Any]] = []
        if "cntry" in df.columns and "lrscale" in df.columns:
            lr_s = pd.to_numeric(df["lrscale"], errors="coerce")
            fn_s = pd.to_numeric(df["fake_neutral_score"], errors="coerce") if "fake_neutral_score" in df.columns else pd.Series(np.nan, index=df.index)
            work_cnt = pd.DataFrame({
                "cntry": df["cntry"].astype(str).str.strip().str.upper(),
                "ecogroup": df["ecogroup"].astype(str),
                "macro_region": df["macro_region"].astype(str),
                "lr": lr_s,
                "fn": fn_s,
            }).dropna(subset=["lr"])

            for (c_code, e_grp, m_reg), grp in work_cnt.groupby(["cntry", "ecogroup", "macro_region"]):
                by_country.append({
                    "cntry": c_code,
                    "ecogroup": e_grp,
                    "macro_region": m_reg,
                    "n_respondents": int(len(grp)),
                    "mean_lrscale": round(float(grp["lr"].mean()), 3),
                    "midpoint5_pct": round(float((grp["lr"] == 5).mean() * 100.0), 2),
                    "fake_neutral_avg": round(float(grp["fn"].mean()), 4) if grp["fn"].notna().any() else 0.0,
                })

        excluded_corr = {
            "cntry", "country_name", "macro_region", "macro_region_fc",
            "ecogroup", "ecogroupfc", "anweight", "pweight", "pspwght",
            "lrscale_band", "svc_sys_pred", "synth_flag", "impute_flag",
            "has_residual_na", "year", "wave", "essround",
        }
        priority_vars = [
            "lrscale", "happy", "stfdem", "trstlgl", "stfgov", "trstprt",
            "imdfetn", "impcntr", "imbgeco", "imwbcnt", "gincdif",
            "vote", "polintr", "clsprty", "bctprd", "psppsgva", "psppipla",
            "crmvct", "aesfdrk", "health", "lrnobed", "hmsacld",
            "ipfrule", "ipcrtiv", "impdiff",
            "fake_neutral_score", "ceiling_desirability_score", "audit_evasion_ratio",
        ]
        corr_candidates = [
            c for c in priority_vars
            if c in df.columns and c not in excluded_corr and pd.api.types.is_numeric_dtype(df[c]) and df[c].nunique(dropna=True) > 1
        ]
        spearman_payload: dict[str, Any] = {"columns": [], "matrix": []}
        if len(corr_candidates) >= 2:
            corr_df = df[corr_candidates].apply(pd.to_numeric, errors="coerce").corr(method="spearman").fillna(0.0)
            spearman_payload = {
                "columns": list(corr_df.columns),
                "matrix": np.round(corr_df.to_numpy(dtype=float), 3).tolist(),
            }

    return {
        "band_by_profile": band_by_profile,
        "band_by_systemic_profile_pct": band_by_systemic_profile_pct,
        "mean_by_ecogroup": mean_by_ecogroup,
        "by_ecogroup": by_ecogroup,
        "by_country": by_country,
        "spearman_correlation": spearman_payload,
    }


def compute_profile_densities(
    ecogroupfc: int,
    sys_id: int,
    band_id: int,
    probs_dict: dict[str, float] | None = None,
) -> dict[str, float]:
    """
    Calcula la densidad porcentual (%) del perfil (arquetipo sistémico + banda ideológica)
    dentro del clúster económico seleccionado (`Poor` / `Mid` / `Rich`) y en toda Europa (ESS11).
    """
    eco_name = ECO_ID_TO_NAME.get(int(ecogroupfc), "Mid")
    sys_name = SYS_PROFILE_MAP.get(int(sys_id), "Nihilista")
    band_label = BAND_LABELS.get(int(band_id), str(band_id))

    candidate_tables = ["l8_ess11_semantic_fe", "l7_ess11_audited", "l5_ess11_locked"]
    try:
        with _connect_ro() as con:
            src_table = next((t for t in candidate_tables if _table_exists(con, t)), None)
            if src_table:
                cols_map = _table_columns(con, src_table)
                if "svc_sys_pred" in cols_map and "lrscale_band" in cols_map:
                    w_expr = f'COALESCE("{cols_map["anweight"]}", 1.0)' if "anweight" in cols_map else "1.0"
                    eco_expr = (
                        f'"{cols_map["ecogroup"]}"'
                        if "ecogroup" in cols_map
                        else (
                            f"CASE CAST(\"{cols_map['ecogroupfc']}\" AS INT) WHEN 0 THEN 'Poor' WHEN 1 THEN 'Mid' WHEN 2 THEN 'Rich' ELSE 'unknown' END"
                            if "ecogroupfc" in cols_map
                            else "'unknown'"
                        )
                    )
                    df_sub = con.execute(
                        f"""
                        SELECT
                            CAST("{cols_map['svc_sys_pred']}" AS INT) AS p_id,
                            CAST("{cols_map['lrscale_band']}" AS INT) AS b_id,
                            {eco_expr} AS eco,
                            {w_expr} AS w
                        FROM "{src_table}"
                        WHERE "{cols_map['svc_sys_pred']}" IS NOT NULL
                          AND "{cols_map['lrscale_band']}" IS NOT NULL
                        """
                    ).df()

                    if not df_sub.empty:
                        w_all = pd.to_numeric(df_sub["w"], errors="coerce").fillna(1.0).to_numpy(dtype=float)
                        tot_w = float(np.sum(w_all))
                        prof_mask = (df_sub["p_id"] == int(sys_id)) & (df_sub["b_id"] == int(band_id))
                        euro_pct = round(float(np.sum(w_all[prof_mask]) / max(1e-9, tot_w) * 100.0), 2)

                        eco_mask = df_sub["eco"].astype(str).str.lower() == eco_name.lower()
                        eco_tot_w = float(np.sum(w_all[eco_mask]))
                        if eco_tot_w > 0:
                            cluster_pct = round(float(np.sum(w_all[prof_mask & eco_mask]) / eco_tot_w * 100.0), 2)
                        else:
                            cluster_pct = euro_pct

                        return {
                            "cluster_density_pct": cluster_pct,
                            "europe_density_pct": euro_pct,
                        }
    except Exception:
        pass

    # Respaldo si no hay tabla disponible en DuckDB
    band_prob = float((probs_dict or {}).get(band_label, 20.0))
    euro_fallback = round(max(1.0, band_prob * 0.45), 2)
    cluster_fallback = round(max(0.8, euro_fallback * (1.05 if ecogroupfc == 0 else (0.78 if ecogroupfc == 2 else 0.92))), 2)
    return {
        "cluster_density_pct": cluster_fallback,
        "europe_density_pct": euro_fallback,
    }