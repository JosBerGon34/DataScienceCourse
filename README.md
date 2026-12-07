# 🚀 DataScienceCourse: Course Remodel & Applied Refactoring

> **Original Repository:** [https://github.com/JosBerGon34/4GA.DataScience](https://github.com/JosBerGon34/4GA.DataScience) · **Active Project Repository:** [https://github.com/JosBerGon34/DataScienceCourse](https://github.com/JosBerGon34/DataScienceCourse)

This repository contains a **comprehensive curriculum redesign (Remodel) and synthesis (Summary)** of the **4Geeks Academy** Data Science program. The primary objective is to reshape the learning journey by replacing traditional toy exercises with an **applied, rigorous, and progressive** approach using real-world datasets that directly feed into the **Final Capstone Project (`L0` → `L10`)**.

---

## 🎯 Remodeling Objectives

1. **Applied Learning with Real-World Datasets:**
   - **Eurostat & Macro APIs:** Macroeconomic and quantitative indicators (GDP per capita, Unemployment Rate, Public Debt, Inflation Rate, demography) harmonized to `EU27 = 100` PPS and clustered into economic tiers (`Poor`, `Mid`, `Rich`).
   - **European Social Survey (ESS):** Multi-round sociological survey microdata (`ESS1`–`ESS11`, with `ESS11` across 30 countries and $N = 42,627$ valid `lrscale` respondents) covering political ideology, systemic legitimacy, institutional trust, and biographical/experiential variables.
   - **Web Scraping & Relational Storage:** Country-level datasets scraped and persisted cleanly in relational stores (`DuckDB` / `SQLite`) with strict schema guards.

2. **Direct Alignment with the Capstone Pipeline (`L0` → `L10`):**
   - Every module—from native Python structures, calculus optimization, and SQL persistence to statistical profiling, leak-free imputation, and semantic feature engineering—builds the exact components used in the end-to-end `ESS11` ideology and systemic archetype pipeline.

3. **Methodological Rigor & Technical Best Practices:**
   - Eliminating common anti-patterns: preserving valid Likert scale boundaries (`0` and `10`), separating structural routing (`6/66`) from non-response (`7/8/9`), running fold-safe imputation and borderline synthetic augmentation strictly inside training folds, enforcing `StratifiedGroupKFold` grouped by `cntry` with zero country leakage, and validating feature contracts by name.

---

## 🎓 Final Capstone Overview (`L0` → `L10` & Web Deployments)

- **Disjoint Feature & Archetype Design:** Partitions `23` core items (`11 Z_sys` + `12 X_core`) into evaluative predictors (`_comp`), low-falsification biographical/experiential anchors (`_triv`), routing flags (`*_route66`), and a 5-class RBF-SVC (`ArchetypeSystemicSVC`) over `Z_sys` to address the ~32.3% midpoint-5 (`lrscale == 5`) refuge effect without direct target leakage.
- **Empirical ESS Ceiling & Production Winner:** Under strict country-grouped cross-validation (`StratifiedGroupKFold`, `n_splits=9`), cross-national ESS ideological modeling exhibits an empirical ceiling around **~0.70–0.72 ROC-AUC** when exact country IDs are withheld; the pruned `XGBoost_MultiSoftprob` production model improves over the `E0` Bayesian floor across **9/9 country folds** (Wilcoxon $p = 0.0020$) and passes all `GR-01`–`GR-08` zero-leakage Golden Rules.
- **Automated Wrapper & Serving:** `ProjectWrapper` (`src/paths.py` + `src/steps/ess11_pipeline.py`) automates staging, DuckDB/joblib generation, and raw CSV cleanup, while `JBG89Spain/ESS11Project` on Hugging Face hosts the serving bundles and `https://jbgproject.plotly.app` exposes the interactive Dash explorer alongside Flask and FastAPI services.

---

## 🗺️ Course Structure & Syllabus (`git checkout main`)

The curriculum is structured into progressive modules moving from foundational core concepts to production deployment and interactive dashboards:

| Module | Applied Focus & Statement | Branch Checkout |
| :--- | :--- | :--- |
| **🟢 MODULE 1** | **Native Python & Code Optimization:**<br>• **1.1:** Native Data Structures, Strict Typing & Eurostat Averages.<br>• **1.2:** Code Refactoring, Pipeline Optimization & Primality Testing. | `git checkout Module1.1`<br>`git checkout Module1.2` |
| **🟢 MODULE 2** | **Linear Algebra & Calculus for ML:**<br>• **2.1:** Calculus & Linear Algebra for Machine Learning.<br>• **2.2:** Partial Derivatives, Loss Functions & Gradient Optimization. | `git checkout Module2.1`<br>`git checkout Module2.2` |
| **🟢 MODULE 3** | **Git, Web Scraping & Relational Persistence:**<br>• **3.1:** Standard Version Control & Git Flow for Data Science.<br>• **3.2:** Modern Web Scraping for Data Science.<br>• **3.3:** Relational Persistence with SQLAlchemy Core & DuckDB-SQLite. | `git checkout Module3.1`<br>`git checkout Module3.2`<br>`git checkout Module3.3` |
| **🟢 MODULE 4** | **Probability & Bayesian Statistics:**<br>• **4.1:** Probability Fundamentals, Random Variables & Analytical CDF-PDF.<br>• **4.2:** Expectation, Variance & Bayesian Updating. | `git checkout Module4.1`<br>`git checkout Module4.2` |
| **🟢 MODULE 5** | **NumPy & Pandas:**<br>• **5.1:** High-Performance Data Ingestion, Merging & Reshaping. | `git checkout Module5.1` |
| **🟢 MODULE 6** | **Data Cleaning & Statistical Profiling:**<br>• **6.1:** Data Cleaning & Imputation — Advanced Survey Non-Response Codes (`77, 88, 99`) & Imputation Strategies.<br>• **6.2:** Statistical Profiling, Variable Typologies & Transformation Techniques. | `git checkout Module6.1`<br>`git checkout Module6.2` |
| **🟢 MODULE 7** | **Exploratory Data Analysis (EDA):**<br>• **7.1:** Exploratory Data Analysis (EDA), Stratified Distributions & Correlation Diagnostics. | `git checkout Module7.1` |
| **🟢 MODULE 8** | **Feature Engineering & Resampling:**<br>• **8.1:** Feature Engineering, PCA & Calibrated Resampling (SMOTE). | `git checkout Module8.1` |
| **🟢 MODULE 9** | **Predictive Modeling & Validation:**<br>• **9.1:** Predictive Modeling, Ablation Study & Country-Grouped Cross-Validation (`GroupKFold`). | `git checkout Module9.1` |
| **🟢 MODULE 10** | **Deployment, APIs & Interactive Dashboards:**<br>• **10.1:** Model Serialization, REST API Backend (Flask) and Standalone HTML/JS Client.<br>• **10.2:** Interactive Time Series EDA & Forecasting Dashboard (Plotly Dash). | `git checkout Module10.1`<br>`git checkout Module10.2` |
| **🎓 CAPSTONE** | **Final Capstone Project (`L0` → `L10`):** Multi-Level Modeling of European Sociopolitical & Attitudinal Outcomes, Archetype SVC, Automated Wrapper & Web Deployments. | `git checkout Project`<br>`git checkout ProjectWrapper` |

---

## 🛠️ Tech Stack & Tools

- **Language:** Python 3.10+ (Python 3.13 pipeline environment)
- **Data Processing & Databases:** NumPy, Pandas, SciPy, SQLAlchemy, DuckDB, PyArrow, SQLite
- **Data Visualization & Dashboards:** Matplotlib, Seaborn, Plotly Dash
- **Machine Learning & Statistics:** Scikit-Learn, Statsmodels, XGBoost, Imbalanced-Learn
- **Deployment & APIs:** Flask, FastAPI, Docker, Hugging Face Hub, GitHub Pages
- **Learning Environment:** Jupyter Notebooks, VS Code, NotebookLM
- **Instant Access:** Exported Markdown notebooks, the capstone problem statement (`docs/Statements/ProjectStatement.md`), and the solution sub-index (`docs/Corrections/Index_Readme.md`) are published in the `docs/` folder for GitHub Pages. Cheatsheets, setup scripts, and restructuring prompts are located in `Background/`.

---

## 📍 Related Repositories, Artifacts & Deployments

- 📂 **Original Repository (4GA.DataScience):** [JosBerGon34/4GA.DataScience](https://github.com/JosBerGon34/4GA.DataScience)
- 📂 **Remodeled Repository (DataScienceCourse):** [JosBerGon34/DataScienceCourse](https://github.com/JosBerGon34/DataScienceCourse) (Current repository)
- ⚙️ **Automated Wrapper Branch (`ProjectWrapper`):** [JosBerGon34/DataScienceCourse (`ProjectWrapper`)](https://github.com/JosBerGon34/DataScienceCourse/tree/ProjectWrapper)
- 🤗 **Hugging Face Serving Artifacts (`ESS11Project`):** [JBG89Spain/ESS11Project](https://huggingface.co/datasets/JBG89Spain/ESS11Project)
- 🤗 **Hugging Face Raw ESS Mirror (`ESSsurveys.sav`):** [JBG89Spain/ESSsurveys.sav](https://huggingface.co/datasets/JBG89Spain/ESSsurveys.sav)
- 🌐 **Plotly Dash Web App:** [https://jbgproject.plotly.app](https://jbgproject.plotly.app)

---

## 📖 DataScience Course Web Viewer

- [🗺️ Course Navigator Index](https://josbergon34.github.io/DataScienceCourse/)
- [📄 Capstone Problem Statement](https://josbergon34.github.io/DataScienceCourse/Statements/ProjectStatement.md)
- [🧭 Capstone Solution Sub-Index](https://josbergon34.github.io/DataScienceCourse/Corrections/Index_Readme.md)

*Maintained and refactored by [JosBerGon34](https://github.com/JosBerGon34).*