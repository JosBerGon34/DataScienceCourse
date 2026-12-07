# 🚀 DataScienceCourse: Course Remodel & Applied Refactoring

> **Original Repository:** [https://github.com/JosBerGon34/4GA.DataScience](https://github.com/JosBerGon34/4GA.DataScience) · **Active Project Repository:** [https://github.com/JosBerGon34/DataScienceCourse](https://github.com/JosBerGon34/DataScienceCourse)

This repository contains a **comprehensive curriculum redesign (Remodel) and synthesis (Summary)** of the **4Geeks Academy** Data Science program, culminating in the **ESS11 Capstone Project (`L0` → `L10`)** over European Social Survey Round 11 and macroeconomic indicators.

---

## 🎓 Final Capstone Project (`L0` → `L10`): Statement & Solution Sub-Index

* **Capstone Problem Statement (Enunciado):** [Statements/ProjectStatement.md](Statements/ProjectStatement.md) — Objectives, multi-layered hypotheses ($H_0$ vs. $H_1$), engineering rules, and the ~0.70–0.72 ESS ROC-AUC empirical ceiling.
* **Solution Sub-Index (`solution`):** [Corrections/Index_Readme.md](Corrections/Index_Readme.md) — Sub-index linking architectural layers (`L0`–`L10`), sequential steps (`S0.0`–`S7.1`), the `ProjectWrapper` branch, Hugging Face artifact mirrors, and web deployments.
* **Live Dash Explorer:** [https://jbgproject.plotly.app](https://jbgproject.plotly.app) · **Hugging Face Artifacts:** [JBG89Spain/ESS11Project](https://huggingface.co/datasets/JBG89Spain/ESS11Project)

---

## 🎯 Remodeling Objectives

1. **Applied Learning with Real-World Datasets:**
   - **Eurostat & Macro APIs:** Macroeconomic and quantitative data (GDP, Unemployment Rate, Public Debt, Inflation Rate).
   - **European Social Survey (ESS):** Sociological survey microdata (ordinal variables covering public attitudes, institutional trust, and political ideology).
   - **Web Scraping & Categorical Data:** Cultural, sports, and socio-relational preference datasets scraped by country.

2. **Direct Alignment with the Capstone Pipeline:**
   - Every module actively builds the tools, sanitization contracts, validation splits, and deployment patterns used in the capstone pipeline.

3. **Methodological Rigor & Technical Best Practices:**
   - Eliminating common anti-patterns (proper missing data handling, country-grouped splits to prevent data leakage, and leak-free feature/model pipelines).

---

## 📚 Curriculum Matrix: Statements & Exercises

> Navigate directly through each module's statement and its corresponding Python/Jupyter implementation and correction.

| Module | Applied Focus & Description | Statement (Enunciado) | Correction / Exercise |
| :---: | :--- | :---: | :---: |
| **1.1** | **Native Data Structures & Eurostat Averages** | [View Statement](Statements/Module_1.1_Native_Data_Structures.md) | [View Solution](Corrections/Ex1.1.md) |
| **1.2** | **Code Refactoring, Pipeline & Primality Testing** | [View Statement](Statements/Module_1.2_Code_Refactoring.md) | [View Solution](Corrections/Ex1.2.md) |
| **2.1** | **Calculus & Linear Algebra for Machine Learning** | [View Statement](Statements/Module_2.1_Calculus_Linear_Algebra.md) | [View Solution](Corrections/Ex2.1.md) |
| **2.2** | **Partial Derivatives & Gradient Optimization** | [View Statement](Statements/Module_2.2_Partial_Derivatives.md) | [View Solution](Corrections/Ex2.2.md) |
| **3.1** | **Standard Version Control & Git Flow** | [View Statement](Statements/Module_3.1_Standard_Version_Control.md) | [View Solution](Corrections/Ex3.1.md) |
| **3.2** | **Modern Web Scraping for Data Science** | [View Statement](Statements/Module_3.2_Modern_Web_Scraping.md) | [View Solution](Corrections/Ex3.2.md) |
| **3.3** | **Relational Persistence (SQLAlchemy & DuckDB)** | [View Statement](Statements/Module_3.3_Relational_Persistence.md) | [View Solution](Corrections/Ex3.3.md) |
| **4.1** | **Probability Fundamentals & Random Variables** | [View Statement](Statements/Module_4.1_Probability_Fundamentals.md) | [View Solution](Corrections/Ex4.1.md) |
| **4.2** | **Expectation, Variance & Bayesian Updating** | [View Statement](Statements/Module_4.2_Expectation_Variance.md) | [View Solution](Corrections/Ex4.2.md) |
| **5.1** | **NumPy & Pandas High-Performance Reshaping** | [View Statement](Statements/Module_5.1_NumPy_Pandas_Reshaping.md) | [View Solution](Corrections/Ex5.1.md) |
| **6.1** | **Data Cleaning & Non-Response Code Strategies** | [View Statement](Statements/Module_6.1_Data_Cleaning.md) | [View Solution](Corrections/Ex6.1.md) |
| **6.2** | **Statistical Profiling & Typologies** | [View Statement](Statements/Module_6.2_Statistical_Profiling.md) | [View Solution](Corrections/Ex6.2.md) |
| **7.1** | **Exploratory Data Analysis (EDA) & Correlation** | [View Statement](Statements/Module_7.1_EDA_Correlation.md) | [View Solution](Corrections/Ex7.1.md) |
| **8.1** | **Feature Engineering, PCA & Calibrated SMOTE** | [View Statement](Statements/Module_8.1_PCA_Calibrated_Resampling.md) | [View Solution](Corrections/Ex8.1.md) |
| **9.1** | **Predictive Modeling & GroupKFold Validation** | [View Statement](Statements/Module_9.1_Predictive_Modeling_Cross-Validation.md) | [Part 1](Corrections/Ex9.1.md)  •  [Part 2](Corrections/Ex9.12.md) |
| **10.1** | **Flask Deployment & Client Integration** | [View Statement](Statements/Module10.1_WebDeployPersistent.md) | [Notebook](Corrections/Ex10.1.md)  •  [Flask API (`src/app.py`)](https://github.com/JosBerGon34/DataScienceCourse/blob/main/src/app.py) |
| **10.2** | **Time Series & Plotly Web Deploy** | [View Statement](Statements/Module_10.2_InteractiveTimeSeriesEDA_PlotlyDashDeploy.md) | [Notebook](Corrections/Ex10.2.md)  •  [Live App](https://module102.plotly.app/) *(~60s cold start)* |

---

## 🛠️ Tech Stack & Tools

- **Language:** Python 3.10+
- **Data Processing & Analytics:** DuckDB, NumPy, Pandas, SciPy
- **Data Visualization:** Matplotlib, Seaborn, Plotly Dash
- **Machine Learning & Statistics:** Scikit-Learn, Statsmodels, XGBoost, Imbalanced-Learn
- **Deployment & APIs:** Flask, FastAPI, Docker, Hugging Face Hub, GitHub Pages
- **Learning Environment:** Jupyter Notebooks, VS Code, NotebookLM

---

## 📍 Related Repositories & Mirrors

- 📂 **Original Repository (4GA.DataScience):** [JosBerGon34/4GA.DataScience](https://github.com/JosBerGon34/4GA.DataScience)
- 📂 **Remodeled Repository (DataScienceCourse):** [JosBerGon34/DataScienceCourse](https://github.com/JosBerGon34/DataScienceCourse)
- 🤗 **Hugging Face Artifacts (`ESS11Project`):** [JBG89Spain/ESS11Project](https://huggingface.co/datasets/JBG89Spain/ESS11Project)
- 🤗 **Hugging Face Raw ESS Mirror (`ESSsurveys.sav`):** [JBG89Spain/ESSsurveys.sav](https://huggingface.co/datasets/JBG89Spain/ESSsurveys.sav)

*Maintained and refactored by [JosBerGon34](https://github.com/JosBerGon34).*