# 🎓 Final Capstone Project: Multi-Level Modeling of European Sociopolitical & Attitudinal Outcomes (`L0` → `L10` End-to-End Pipeline)

> **GitHub Pages Role:** This document serves as the **Capstone Problem Statement & Technical Specification** on GitHub Pages, paired with [`Index_Readme.md`](./Index_Readme.md) as the **`solution` sub-index** linked from `index.md`.

---

## 1. Problem Statement & Multi-Layered Hypothesis Framework

The objective of this capstone is to design, audit, serialize, and deploy an end-to-end Data Science & MLOps pipeline evaluating how macroeconomic regimes, response-pattern diagnostics, latent systemic archetypes, and individual micro-attitudinal/biographical variables relate to political self-placement (`lrscale` and 5-band `lrscale_band`) across **30 European countries ($N = 42,627$ valid respondents)** in **European Social Survey Round 11 (`ESS11`)**.

### Target & Disjoint Predictor Architecture
- **Primary Target (`Y`):** Political left–right self-placement (`lrscale`, `0–10`) modeled both continuously/ordinally and as **5 nested ideological bands** (`0–2`, `3–4`, `5 [Midpoint Refuge]`, `6–7`, `8–10`), addressing the **~32.3% midpoint-5 concentration** and modal collapse.
- **Disjoint Feature Pools (`23` core items: `11 Z_sys + 12 X_core`):**
  - **Systemic Subspace (`Z_sys`):** Democratic satisfaction (`stfdem`), legal/institutional trust (`trstlgl`), law obedience (`lawobey`), voting/civic engagement (`vote`, `pbldmn`, `bctprd`), political interest/efficacy (`polintr`, `psppsgva`, `psppipla`, `clsprty`), and Schwartz value items (`ipfrule`, `ipcrtiv`, `impdiff`), isolated inside a 5-class RBF-SVC (`ArchetypeSystemicSVC`) to prevent direct leakage into the ideological classifier.
  - **Evaluative / Composite Predictors (`_comp`):** Attitudes and social/economic perceptions (`stfgov`, `trstprt`, `imdfetn`, `impcntr`, `imbgeco`, `imwbcnt`, `gincdif`, `lrnobed`, `hmsacld`) plus engineered block aggregations and dissonance/authenticity scores (`fake_neutral_score`, `ceiling_desirability_score`).
  - **Low-Falsification Biographical / Experiential Anchors (`_triv`):** Baseline demographic/experiential controls (`crmvct`, `aesfdrk`, `health`, routing/structural controls) used without distorting the attitudinal space.

### Multi-Layered Hypotheses ($H_0$ vs. $H_1$)
- **Null Hypothesis ($H_0$):** Baseline micro-covariates (`_triv`) and standard Bayesian/linear floors (`E0`–`E1`) do not capture structured cross-national and systemic-archetype variation in `lrscale` under country-grouped validation.
- **Alternative Hypothesis ($H_1$ — Layered & Disjoint Architecture):**
  - **Layer 1 (`L2`–`L3` — Macro-Regional & Economic Regime):** Mapping countries to European macro-regions and clustering macroeconomic indicators (`ecogroupfc`: `0 = Poor`, `1 = Mid`, `2 = Rich`) captures structural baseline shifts.
  - **Layer 2 (`L4`–`L8` — Semantic Taxonomy, Disparity & Systemic Archetypes):** Separating `_comp` vs. `_triv`, computing intra-subject/block disparities and refuge/ceiling diagnostics, and projecting `Z_sys` into 5 systemic archetypes improves out-of-sample generalization.
  - **Layer 3 (`L9`–`L10` — Pruned Multi-Class Production & Audit):** A pruned `XGBoost_MultiSoftprob` production classifier (`32–35` features) outperforms the `E0` Bayesian floor (`0.6223` ROC-AUC) across **9/9 country folds** (Wilcoxon signed-rank test $p = 0.0020$) while passing all `GR-01`–`GR-08` zero-leakage Golden Rules.

### Methodological Scope & Empirical Ceiling
- **Correlational & Predictive Only:** All findings are **correlational and predictive, not causal**, due to unobserved historical, institutional, and cultural confounders across European party systems.
- **Empirical ESS Ceiling (~0.70–0.72 ROC-AUC):** When exact country identifiers (`cntry`) are withheld to prevent memorization and ~32.3% of respondents cluster at midpoint `5`, cross-national ESS ideology modeling exhibits an empirical ceiling around **~0.70–0.72 ROC-AUC**.

---

## 2. Pipeline Architecture & Engineering Requirements (`L0` → `L10`)

1. **Workspace & Path Hygiene (`src/paths.py`):** Anchor working paths dynamically using `pathlib.Path` (`ROOT_DIR`, `TEMP_DIR`, `PRST_MOD_DIR`, `DOCS_DIR`, `NOTEBOOKS_DIR`, `DSH_DIR`, `FSK_DIR`, `API_DIR`) without hardcoded OS paths.
2. **Codebook & DuckDB Sanitization (`L0`–`L1`):** Parse ESS11 HTML/XML codebook rules (`valid_cols.json`, `blacklist.json`), filter `essround == 11`, preserve valid Likert boundaries (`0` and `10`), separate structural routing (`6/66`) from non-response (`7/8/9`), and persist tables in `temp/ess11.duckdb` (`read_only=True` during serving).
3. **Macro Enrichment & Tri-Tier Clustering (`L2`–`L3`):** Map European macro-regions, ingest macroeconomic indicators with defensive guards, scale via `RobustScaler`, and fit anchored 3-tier K-Means (`Poor`, `Mid`, `Rich`.
4. **Fold-Safe Imputation, Semantic FE & Archetype SVC (`L4`–`L8`):** Execute `FoldSafeHotDeckImputer`, `ArchetypeSystemicSVC`, and `FoldSafeSemanticProjector` strictly inside training folds, plus time-series/SARIMAX artifacts (`l8_timeseries_dicts.joblib`, `l8_sarimax_tri_tier.joblib`).
5. **Leak-Free Country-Grouped Validation (`L9`–`L10`):** Use **`StratifiedGroupKFold` (`n_splits=9`) grouped by `cntry`** so respondents from the same country never cross train/validation boundaries; benchmark order-aware, linear/Bayesian, and gradient-boosted models, run Wilcoxon & Golden Rules (`GR-01`–`GR-08`) audits, and serialize `l10_unified_production_bundle.joblib`[.
6. **Automated Wrapper & Multi-Stack Serving (`ProjectWrapper` & Web Deploys):** Support reproducible end-to-end execution via `src/steps/ess11_pipeline.py` on the `ProjectWrapper` branch, and serve results through decoupled web applications (**Plotly Dash**, **Flask + React/Vite**, and **FastAPI**) resolving artifacts locally and/or from Hugging Face.

---

## 3. Expected Deliverables & Official References

- **Repository & Branch Structure:**
  - GitHub Repository: `https://github.com/JosBerGon34/DataScienceCourse` (`main`, `Project`, `ProjectWrapper`).
  - Hugging Face Serving Artifacts: `https://huggingface.co/datasets/JBG89Spain/ESS11Project`.
  - Hugging Face Raw ESS Mirror: `https://huggingface.co/datasets/JBG89Spain/ESSsurveys.sav`.
- **Official Methodological Documentation:**
  - ESS Round 11 Data & Documentation Portal: `https://www.europeansocialsurvey.org/data-portal`.
  - ESS Weighting Guide (`anweight`): `https://www.europeansocialsurvey.org/methodology/ess-methodology/data-processing-and-archiving/weighting`.
  - ESS11 Data File & Codebook (`ess.sikt.no`): `https://ess.sikt.no/en/datafile/242aaa39-3bbb-40f5-98bf-bfb1ce53d8ef`.
  - Scikit-Learn Grouped Cross-Validation: `https://scikit-learn.org/stable/modules/cross_validation.html#group-cv`.
  - Statsmodels Ordinal Regression (`OrderedModel`): `https://statsmodels.org/stable/examples/notebooks/generated/ordinal_regression.html`.