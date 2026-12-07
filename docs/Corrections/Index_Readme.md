# 🧭 Solution Sub-Index (`solution` for GitHub Pages `index.md`)

> **GitHub Pages Navigation:** This file acts as the **`solution` sub-index** referenced from `index.md`, complementing [`ProjectStatement.md`](./ProjectStatement.md) (the professor's capstone problem statement) with direct anchor links to each architectural sub-block, the **`ProjectWrapper`** test/execution branch, Hugging Face artifact mirrors, and live **web deployments**.

---

## 🔗 Quick Navigation: Branches, Artifacts & Web Deployments

- **Professor's Problem Statement:** [`ProjectStatement.md`](./ProjectStatement.md).
- **GitHub Repository (`main` / `Project`):** [`JosBerGon34/DataScienceCourse`](https://github.com/JosBerGon34/DataScienceCourse/tree/Project).
- **Wrapper Execution Branch (`ProjectWrapper`):** [`tree/ProjectWrapper`](https://github.com/JosBerGon34/DataScienceCourse/tree/ProjectWrapper) — self-contained runner (`src/paths.py` + `src/steps/ess11_pipeline.py`) that stages inputs, cooks `temp/ess11.duckdb` and `.joblib` bundles, and cleans raw staging files upon completion.
- **Hugging Face Serving Artifacts (`ESS11Project`):** [`JBG89Spain/ESS11Project`](https://huggingface.co/datasets/JBG89Spain/ESS11Project) (`models/*.joblib`, `serving/ess11_serving.duckdb`, `serving/s5_l9_confusion_matrices_by_sys_profile.png`, `docs/S6.0_SYNTHESIS.md`).
- **Hugging Face Raw ESS Mirror (`ESSsurveys.sav`):** [`JBG89Spain/ESSsurveys.sav`](https://huggingface.co/datasets/JBG89Spain/ESSsurveys.sav) (`ESSproject.csv`, `ESSCodebook.html`, `valid_cols.json`, `blacklist.json`).
- **Web Deployments:**
  - **Plotly Dash Explorer:** [`https://jbgproject.plotly.app`](https://jbgproject.plotly.app) · Source: [`src/apps_dash/project`](https://github.com/JosBerGon34/DataScienceCourse/tree/Project/src/apps_dash/project).
  - **FastAPI Profile & Funnel Service (Render):** [`src/apps_fapi/project`](https://github.com/JosBerGon34/DataScienceCourse/tree/Project/src/apps_fapi/project).
  - **Flask REST API + React/Vite Frontend:** [`src/apps_flask/project`](https://github.com/JosBerGon34/DataScienceCourse/tree/Project/src/apps_flask/project).

---

## 🏗️ Sub-Block 1: Architectural Data Layers (`L0` – `L10`)

- [**`L0` — Metadata Dictionary & Semantic Schema**](#l0-metadata-dictionary--semantic-schema): Parses ESS11 codebook rules into `valid_cols.json` and `blacklist.json`, scale bounds (`0–10`), routing (`6/66`), non-response (`7/8/9`), and `COALESCE` rules.
- [**`L1` — DuckDB Pushdown & Initial Sanitization**](#l1-duckdb-pushdown--initial-sanitization): Filters `essround == 11`, computes pre-cleaning evasion/midpoint diagnostics, recodes `7/8/9` to `NULL`, preserves `6/66` for routing analysis, applies `COALESCE`, and prunes high-null columns.
- [**`L2` — European Macro-Regional Layer**](#l2-european-macro-regional-layer): Maps countries to European macro-regions (`Northern`, `Western`, `Southern`, `Eastern`) while keeping `cntry` strictly as a grouping factor.
- [**`L3` — Macroeconomic API Ingestion & Tri-Tier Clustering**](#l3-macroeconomic-api-ingestion--tri-tier-clustering): Aligns macroeconomic indicator polarities, scales with `RobustScaler`, and segments countries into economic tiers (`Poor`, `Mid`, `Rich` / `ecogroupfc`).
- [**`L4` – `L8` — Semantic Taxonomy (`_comp` vs. `_triv`), Disparity & Archetype SVC**](#l4--l8-semantic-taxonomy-_comp-vs-_triv-disparity--archetype-svc): Separates `_comp` and `_triv` variables, engineers block aggregations and fake-neutral/ceiling indicators, fits `ArchetypeSystemicSVC` on `Z_sys` (`11` variables), and builds time-series/SARIMAX artifacts.
- [**`L9` – `L10` — Leak-Free GroupKFold Modeling, Audits & Production Bundle**](#l9--l10-leak-free-groupkfold-modeling-audits--production-bundle): Trains and prunes the `XGBoost_MultiSoftprob` winner under 9-fold `StratifiedGroupKFold` by `cntry`, validates `GR-01`–`GR-08` and Wilcoxon tests, and exports `l10_unified_production_bundle.joblib`.

---

## 🚀 Sub-Block 2: Sequential Execution Steps (`Step 0` – `Step 7`)

| Sub-Block                                                               | Modules / Notebooks                                                                                    | Scope & Output                                                                        | Links                                                                                                   |
| :---------------------------------------------------------------------- | :----------------------------------------------------------------------------------------------------- | :------------------------------------------------------------------------------------ | :------------------------------------------------------------------------------------------------------ |
| **[Step 0](#step-0-dictionary--duckdb-ingestion-l0l1)**                 | `0.0`–`0.1` · `src/s0_screening.py` / `src/steps/s0_ingestion_l0_l1.py`                                | Codebook contract (`L0`) & DuckDB sanitization (`L1`).                                | [ProjectStatement §2](./ProjectStatement.md#2-pipeline-architecture--engineering-requirements-l0--l10). |
| **[Step 1](#step-1-macro-enrichment--clustering-l2l3)**                 | `1.0`–`1.1` · `src/s1_ingestion.py` / `src/steps/s1_0_macrodata_l2.py`, `s1_1_economic_clusters_l3.py` | Macro-regions (`L2`) & tri-tier economic clustering (`L3`               | [ProjectStatement §2](./ProjectStatement.md#2-pipeline-architecture--engineering-requirements-l0--l10). |
| **[Step 2](#step-2-screening-_comp-_triv--h0h1-design-l4l5)**           | `2.0`–`2.1` · `src/s2_cleaning.py` / `src/steps/s2_taxonomy_l4_l5.py`                                  | Collinearity/rank screening, `_comp` vs. `_triv`, and `H0`/`H1` lock.                 | [ProjectStatement §1–2](./ProjectStatement.md#1-problem-statement--multi-layered-hypothesis-framework). |
| **[Step 3](#step-3-multi-level-eda-imputation--time-series-l6l7)**      | `3.0`–`3.2` · `src/s3_eda.py` / `src/steps/s3_imputation_and_ts_l6_l7.py`                              | Cross-level EDA, `FoldSafeHotDeckImputer`, `audit_flag`, & time series.               | [ESS11Project HF](https://huggingface.co/datasets/JBG89Spain/ESS11Project).                             |
| **[Step 4](#step-4-semantic-fe--archetype-svc-l8)**                     | `4.0`–`4.1` · `src/s4_features.py` / `src/steps/s4_semantic_fe_l8.py`                                  | Block aggregates, fake-neutral/ceiling features, & `ArchetypeSystemicSVC`.            | [ESS11Project HF](https://huggingface.co/datasets/JBG89Spain/ESS11Project).                             |
| **[Step 5](#step-5-confirmatory-modeling-audits--serialization-l9l10)** | `5.0`–`5.1` · `src/s5_modeling.py` / `src/steps/s5_modeling_and_audit_l9_l10.py`                       | 9-fold country-grouped modeling, Wilcoxon & `GR-01`–`GR-08` audits, `.joblib` bundle. | [ProjectStatement §2](./ProjectStatement.md#2-pipeline-architecture--engineering-requirements-l0--l10). |
| **[Step 6](#step-6-synthesis--automated-wrapper-execution)**            | `6.0`–`6.1` · `src/steps/ess11_pipeline.py` (`ProjectWrapper`)                                         | End-to-end automated wrapper execution, synthesis & staging cleanup.                  | [`ProjectWrapper` Branch](https://github.com/JosBerGon34/DataScienceCourse/tree/ProjectWrapper).        |
| **[Step 7](#step-7-decoupled-web-deployments-dash-flask--fastapi)**     | `src/apps_dash`, `src/apps_flask`, `src/apps_fapi`                                                     | Interactive Dash app, Flask REST + React/Vite UI, & FastAPI funnel service.           | [Live Dash App](https://jbgproject.plotly.app.                                                          |

---

## 🧪 Sub-Block 3: `ProjectWrapper` Branch & Web Deployment Links

- **Automated Wrapper (`ProjectWrapper`):** Run `PYTHONPATH=src python src/steps/ess11_pipeline.py` from the repository root (`src/paths.py` anchors paths, downloads missing `ESSsurveys.sav` inputs into `./temp/` if needed, builds `temp/ess11.duckdb` and `persisted/models/*.joblib`, and removes heavy raw staging files afterward).
- **Plotly Dash (`src/apps_dash/project`):** Multi-tab explorer (`0. Introduction`, `1. Audit & Confusion Matrix`, `2. Univariate Profiling`, `3. Multivariate EDA`, `4. Time Series & SARIMAX`, `5. Simulator`) resolving artifacts from Hugging Face (`JBG89Spain/ESS11Project`) with local caching.
- **Flask + React/Vite (`src/apps_flask/project`):** Backend REST API (`/api/health`, `/api/page0/overview`, `/api/page1/audit`, `/api/page2/*`, `/api/page3/multivariate`, `/api/page4/*`, `/api/page5/predict`) paired with the frontend views.
- **FastAPI Service (`src/apps_fapi/project`):** Containerized service (`Dockerfile`, `app/main.py`, `app/schemas.py`, `app/funnel.py`, `app/catalogs.py`, `app/notifier.py`) deployed on Render for profile & funnel evaluation.