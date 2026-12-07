# 🧭 Solution Sub-Index (`solution` for GitHub Pages `index.md`)

> **GitHub Pages Navigation:** This file acts as the **`solution` sub-index** referenced from `index.md`, complementing [`ProjectStatement.md`](../Statements/ProjectStatement.md) (the capstone problem statement) with direct links to each step Markdown in `./Corrections/`, the **`ProjectWrapper`** branch, Hugging Face artifact mirrors, and live **web deployments**.

---

## 🔗 Quick Navigation: Statement, Branches, Artifacts & Web Deployments

* **Capstone Problem Statement:** [`../Statements/ProjectStatement.md`](../Statements/ProjectStatement.md)
* **GitHub Repository (`Project`):** [`JosBerGon34/DataScienceCourse` (`Project`)](https://github.com/JosBerGon34/DataScienceCourse/tree/Project)
* **Wrapper Execution Branch (`ProjectWrapper`):** [`tree/ProjectWrapper`](https://github.com/JosBerGon34/DataScienceCourse/tree/ProjectWrapper) — self-contained runner (`src/paths.py` + `src/steps/ess11_pipeline.py`) that stages inputs, cooks `temp/ess11.duckdb` and `.joblib` bundles, and cleans raw staging files upon completion
* **Hugging Face Serving Artifacts (`ESS11Project`):** [`JBG89Spain/ESS11Project`](https://huggingface.co/datasets/JBG89Spain/ESS11Project) (`models/*.joblib`, `serving/ess11_serving.duckdb`, `serving/s5_l9_confusion_matrices_by_sys_profile.png`, `docs/S6.0_SYNTHESIS.md`)
* **Hugging Face Raw ESS Mirror (`ESSsurveys.sav`):** [`JBG89Spain/ESSsurveys.sav`](https://huggingface.co/datasets/JBG89Spain/ESSsurveys.sav) (`ESSCodebook.html`, `valid_cols.json`, `blacklist.json`, `ESSproject.csv`)
* **Web Deployments:**
  * **Plotly Dash Explorer:** [`https://jbgproject.plotly.app`](https://jbgproject.plotly.app) · Source: [`src/apps_dash/project`](https://github.com/JosBerGon34/DataScienceCourse/tree/Project/src/apps_dash/project)
  * **FastAPI Profile & Funnel Service (Render):** [`src/apps_fapi/project`](https://github.com/JosBerGon34/DataScienceCourse/tree/Project/src/apps_fapi/project)
  * **Flask REST API + React/Vite Frontend:** [`src/apps_flask/project`](https://github.com/JosBerGon34/DataScienceCourse/tree/Project/src/apps_flask/project)

---

## 🏗️ Sub-Block 1: Architectural Data Layers (`L0` – `L10`)

* **[`L0` — Metadata Dictionary & Semantic Schema](./S0.0_DATAEXTRACT_L0.md):** Parses ESS11 codebook rules into `valid_cols.json` and `blacklist.json`, scale bounds (`0–10`), routing (`6/66`), non-response (`7/8/9`), and `COALESCE` rules
* **[`L1` — DuckDB Pushdown & Initial Sanitization](./S0.1_PUSHDOWNCLEAN_L1.md):** Filters `essround == 11`, computes pre-cleaning evasion/midpoint diagnostics, recodes `7/8/9` to `NULL`, preserves `6/66` for routing analysis, applies `COALESCE`, and prunes high-null columns
* **[`L2` — European Macro-Regional Layer](./S1.0_MACRODATA_L2.md):** Maps countries to European macro-regions (`Northern`, `Western`, `Southern`, `Eastern`) while keeping `cntry` strictly as a grouping factor
* **[`L3` — Macroeconomic API Ingestion & Tri-Tier Clustering](./S1.1_ECOCLUSTER_L3.md):** Aligns macroeconomic indicator polarities, scales with `RobustScaler`, and segments countries into economic tiers (`Poor`, `Mid`, `Rich` / `ecogroupfc`)
* **[`L4` – `L5` — Signal Screening, `_comp` vs. `_triv` Taxonomy & Hypothesis Lock](./S2.0_SIGNALSCREEN_L4.md) · [`./S2.1_TAXONOMYLOCK_L5.md`](./S2.1_TAXONOMYLOCK_L5.md):** Isolates analytical roles (`Z_sys`, `_comp`, `_triv`), prunes collinearity, defines fake-neutral/ceiling rules, and locks `H0`/`H1` (`E0`–`E8`)
* **[`L6` – `L8` — Weighted EDA, Hot-Deck Imputation, Time Series & Archetype SVC](./S3.0_MULTILEVEL_EDA_L6.md) · [`./S3.1_IMPUTATION_BITMASK_L7.md`](./S3.1_IMPUTATION_BITMASK_L7.md) · [`./S3.2_EDA_TIMESERIES.md`](./S3.2_EDA_TIMESERIES.md) · [`./S4_SEMANTIC_FE_AND_SVC_L8.md`](./S4_SEMANTIC_FE_AND_SVC_L8.md):** Runs weighted EDA, fold-safe hot-deck imputation with `audit_flag`, longitudinal SARIMAX (`ESS1`–`ESS11`), semantic feature engineering, and the 5-class `ArchetypeSystemicSVC` on `Z_sys`
* **[`L9` – `L10` — Leak-Free GroupKFold Modeling, Audits & Production Bundle](./S5.0_MODELING_PRUNING_L9.md) · [`./S5.1_GOLDENRULES_SERIAL_L10.md`](./S5.1_GOLDENRULES_SERIAL_L10.md):** Trains and prunes `XGBoost_MultiSoftprob` under 9-fold `StratifiedGroupKFold` by `cntry`, runs `GR-01`–`GR-08` and Wilcoxon audits, and exports `l10_unified_production_bundle.joblib`

---

## 🚀 Sub-Block 2: Sequential Execution Steps (`Step 0` – `Step 7`)

| Sub-Block | Step Markdowns (in `./Corrections/`) | Scope & Output | External / Statement Links |
| :--- | :--- | :--- | :--- |
| **Step 0 (`L0`–`L1`)** | [`./S0.0_DATAEXTRACT_L0.md`](./S0.0_DATAEXTRACT_L0.md) · [`./S0.1_PUSHDOWNCLEAN_L1.md`](./S0.1_PUSHDOWNCLEAN_L1.md) | Codebook contract (`L0`) & DuckDB sanitization (`L1`) | [`../Statements/ProjectStatement.md`](../Statements/ProjectStatement.md) |
| **Step 1 (`L2`–`L3`)** | [`./S1.0_MACRODATA_L2.md`](./S1.0_MACRODATA_L2.md) · [`./S1.1_ECOCLUSTER_L3.md`](./S1.1_ECOCLUSTER_L3.md) | Macro-regions (`L2`) & tri-tier economic clustering (`L3`) | [`../Statements/ProjectStatement.md`](../Statements/ProjectStatement.md) |
| **Step 2 (`L4`–`L5`)** | [`./S2.0_SIGNALSCREEN_L4.md`](./S2.0_SIGNALSCREEN_L4.md) · [`./S2.1_TAXONOMYLOCK_L5.md`](./S2.1_TAXONOMYLOCK_L5.md) | Collinearity/rank screening, `_comp` vs. `_triv`, and `H0`/`H1` lock | [`../Statements/ProjectStatement.md`](../Statements/ProjectStatement.md) |
| **Step 3 (`L6`–`L7` + TS)** | [`./S3.0_MULTILEVEL_EDA_L6.md`](./S3.0_MULTILEVEL_EDA_L6.md) · [`./S3.1_IMPUTATION_BITMASK_L7.md`](./S3.1_IMPUTATION_BITMASK_L7.md) · [`./S3.2_EDA_TIMESERIES.md`](./S3.2_EDA_TIMESERIES.md) | Cross-level EDA, `FoldSafeHotDeckImputer`, `audit_flag`, & time series | [ESS11Project HF](https://huggingface.co/datasets/JBG89Spain/ESS11Project) |
| **Step 4 (`L8`)** | [`./S4_SEMANTIC_FE_AND_SVC_L8.md`](./S4_SEMANTIC_FE_AND_SVC_L8.md) | Block aggregates, fake-neutral/ceiling features, & `ArchetypeSystemicSVC` | [ESS11Project HF](https://huggingface.co/datasets/JBG89Spain/ESS11Project) |
| **Step 5 (`L9`–`L10`)** | [`./S5.0_MODELING_PRUNING_L9.md`](./S5.0_MODELING_PRUNING_L9.md) · [`./S5.1_GOLDENRULES_SERIAL_L10.md`](./S5.1_GOLDENRULES_SERIAL_L10.md) | 9-fold country-grouped modeling, Wilcoxon & `GR-01`–`GR-08` audits, `.joblib` bundle | [`../Statements/ProjectStatement.md`](../Statements/ProjectStatement.md) |
| **Step 6 (Synthesis & Wrapper)** | [`./S6.0_EXECUTIVE&SYNTHESIS_L11.md`](./S6.0_EXECUTIVE&SYNTHESIS_L11.md) · [`./S6.1_WRAPPER_OVERVIEW_L11.md`](./S6.1_WRAPPER_OVERVIEW_L11.md) | Synthesis report & end-to-end automated wrapper execution | [`ProjectWrapper` Branch](https://github.com/JosBerGon34/DataScienceCourse/tree/ProjectWrapper) |
| **Step 7 (Web Deploys)** | [`./S7.0_WEBDEPLOYDASH_L13.md`](./S7.0_WEBDEPLOYDASH_L13.md) · [`./S7.0_WEBDEPLOYFLASK_L12.md`](./S7.0_WEBDEPLOYFLASK_L12.md) · [`./S7.1_FASTAPI_L14.md`](./S7.1_FASTAPI_L14.md) | Interactive Dash app, Flask REST + React/Vite UI, & FastAPI funnel service | [Live Dash App](https://jbgproject.plotly.app) |

---

## 🧪 Sub-Block 3: `ProjectWrapper` Branch & Web Deployment Links

* **Automated Wrapper (`ProjectWrapper`):** Run `PYTHONPATH=src python src/steps/ess11_pipeline.py` from the repository root (`src/paths.py` anchors paths, downloads missing `ESSsurveys.sav` inputs into `./temp/` if needed, builds `temp/ess11.duckdb` and `persisted/models/*.joblib`, and removes heavy raw staging files afterward)
* **Plotly Dash (`src/apps_dash/project`):** Multi-tab explorer (`0. Introduction`, `1. Audit & Confusion Matrix`, `2. Univariate Profiling`, `3. Multivariate EDA`, `4. Time Series & SARIMAX`, `5. Simulator`) resolving artifacts from Hugging Face (`JBG89Spain/ESS11Project`) with local caching
* **Flask + React/Vite (`src/apps_flask/project`):** Backend REST API (`/api/health`, `/api/page0/overview`, `/api/page1/audit`, `/api/page2/*`, `/api/page3/multivariate`, `/api/page4/*`, `/api/page5/predict`) paired with the frontend views
* **FastAPI Service (`src/apps_fapi/project`):** Containerized service (`Dockerfile`, `app/main.py`, `app/schemas.py`, `app/funnel.py`, `app/catalogs.py`, `app/notifier.py`) deployed on Render for profile & funnel evaluation