# Frontend Specification: ESS11 Ideological & Systemic Archetype Explorer

Build a clean, modern analytical web application (React + TypeScript + Tailwind CSS + Recharts/Plotly) connected to an existing Flask REST API running at `http://localhost:5000`.

## Global Layout & Navigation
- Top navigation bar with 5 tabs:
  1. **Introduction & Audit** (`/intro`)
  2. **Univariate Profiling** (`/univariate`)
  3. **Multivariate & Semantic EDA** (`/multivariate`)
  4. **Historical Time Series** (`/timeseries`)
  5. **Ideology & Archetype Simulator** (`/predict`)
- Dark/Light academic dashboard aesthetic (slate/indigo palette), responsive cards, and clear loading/error states.

---

## Tab 1: Introduction & Audit
- **Endpoint:** `GET http://localhost:5000/api/page1/intro`
- **Layout:**
  - Render `sections` (`title` + `markdown`) as collapsible or tabbed methodology cards covering the $H_0$ probabilistic floor, L0–L10 pipeline architecture, `_comp` vs. `_triv` semantic taxonomy, and `ArchetypeSystemicSVC`.
  - Render `ablation_chart` as a clean sortable table highlighting the progression from `E0` (`AUC 0.6223`) to `E8 / L9` (`AUC 0.6708`, `F1-Macro 0.3377`).
  - Render `golden_rules` (`GR-01`..`GR-08`) as green `PASS` status badges.
  - Display the full-width certified confusion matrix image from `http://localhost:5000/api/page1/confusion-matrix.png`.

---

## Tab 2: Univariate Profiling
- **Endpoints:**
  - `GET http://localhost:5000/api/page2/catalog` (populates variable selector grouped by `Target`, `_comp`, `_triv`, `Z_sys`, `Semantic_Score`).
  - `GET http://localhost:5000/api/page2/univariate?var=<name>&ecogroup=<ALL|Poor|Mid|Rich>&cntry=<ALL|ES|DE|...>`
- **Layout:**
  - Filter bar: Variable dropdown + Economic Tier selector (`ALL`, `Poor`, `Mid`, `Rich`) + Country ISO-2 input (`ALL` or 2-letter code).
  - KPI strip showing `n_valid`, `weighted_mean`, `median`, `iqr`, and `weighted_std`.
  - Interactive bar chart plotting `histogram` (`bin` on X-axis, `weighted_pct` on Y-axis).

---

## Tab 3: Multivariate & Semantic EDA
- **Endpoint:** `GET http://localhost:5000/api/page3/multivariate`
- **Layout:**
  - **Chart 1 (Stacked Bar Chart):** `band_by_systemic_profile_pct` — shows the 5 systemic archetypes (`Prosistema_Plus`, `Prosistema_Minus`, `Nihilista`, `Disruptor`, `Anomalo_Indeterminado`) on X-axis and ideological band percentages (`0-2`, `3-4`, `5`, `6-7`, `8-10`) stacked, illustrating the 45.3% midpoint-5 pile-up in Nihilists.
  - **Chart 2 (Country Ranking Bar/Scatter):** `by_country` — plots `mean_lrscale` and `midpoint5_pct` across the 30 European nations colored by `ecogroup`.
  - **Chart 3 (Correlation Heatmap):** `spearman_correlation` (`columns` x `matrix` from -1 to +1).

---

## Tab 4: Historical Time Series (ESS1–ESS11)
- **Endpoints:**
  - `GET http://localhost:5000/api/page4/timeseries`
  - `POST http://localhost:5000/api/page4/sarimax-simulate` with JSON body `{"cntry": "ES", "target": "lrscale", "shocks": {"gdcapita": 0, "inflation": 0, "unemploy": 0, "govdebt": 0, "ginicoef": 0}}`
- **Layout:**
  - Multi-line historical trend chart (2002–2023) comparing Germany (`Rich`), Spain (`Mid`), and Bulgaria (`Poor`), plus Spain's historical party vote breakdown (`ESS1`, `ESS6`, `ESS11`).
  - Interactive Macro Shock Simulator panel with sliders for `gdcapita`, `inflation`, `unemploy`, `govdebt`, and `ginicoef` that calls `/api/page4/sarimax-simulate` and displays the updated forecast trajectory with 95% confidence bounds.

---

## Tab 5: Ideology & Archetype Simulator
- **Endpoint:** `POST http://localhost:5000/api/page5/predict`
- **Request Body:**
  ```json
  {
    "ecogroupfc": 1,
    "answers": {
      "stfgov": 4, "trstprt": 3, "imdfetn": 2, "impcntr": 2, "imbgeco": 6, "imwbcnt": 6,
      "gincdif": 2, "lrnobed": 3, "hmsacld": 2, "crmvct": 2, "aesfdrk": 2, "health": 2,
      "stfdem": 5, "trstlgl": 5, "psppsgva": 2, "psppipla": 2, "vote": 1, "clsprty": 2,
      "polintr": 2, "bctprd": 2, "ipfrule": 3, "ipcrtiv": 2, "impdiff": 3
    }
  }
---------------------------------------------------------------------------------------------------------------

* Layout:

    1) Grouped form with sliders/selects for:

            -Economic Context (ecogroupfc: 0 = Poor, 1 = Mid, 2 = Rich)
            
            -9 Attitudinal _comp items
            
            -3 Biographical _triv anchors
            
            -11 Systemic Z_sys items (with a "Leave unanswered / Skip" toggle to demonstrate live Hot-Deck imputation).
            

    2) Results Dashboard on submit:

            -Primary badge for prediction.lrscale_band_label + estimated 0–10 score (expected_lrscale_0_10).
            
            -Horizontal probability bar chart for the 5 ideological bands (band_probabilities_pct).
            
            -Systemic Archetype card (systemic_archetype.profile_name), archetype probabilities (probabilities_pct), and risk gauges for fake_neutral_score and ceiling_desirability_score.
            
            -Comparison chart showing european_reference_frequencies.ideological_distribution_in_ess11_pct (how people in that same ESS11 archetype distribute across the ideological spectrum).
            
---------------------------------------------------------------------------------------------------------------