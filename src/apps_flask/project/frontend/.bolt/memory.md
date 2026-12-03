# Project memory

## Product intent & audience

- 5-tab analytics dashboard (React + TypeScript + Vite + Tailwind + Recharts) for a survey/ideology research project, data from Flask API (`app.py`) on `localhost:5000`.
- Audience: researchers/analysts exploring ideological survey data (European countries, economic tiers, archetypes) and running "what-if" predictions.
- Tabs:
  1. **Introduction & Audit** — methodology cards, ablation table (E0→E8/L9), golden-rules PASS badges, certified confusion matrix image.
  2. **Univariate Profiling** — variable dropdown (Target / `_comp` / `_triv` / `Z_sys` / Semantic_Score), economic-tier + country filters, KPI strip (n, weighted mean, median, IQR, std), weighted histogram.
  3. **Multivariate & Semantic EDA** — stacked bars of ideological bands per archetype, country-ranking scatter by economic tier with sort toggle, Spearman heatmap.
  4. **Time Series** — Germany/Spain/Bulgaria trends, Spain party-vote breakdown, SARIMAX shock simulator (sliders: `gdcapita`, `inflation`, `unemploy`, `govdebt`, `ginicoef`) with 95% CI band forecast.
  5. **Simulator** — grouped form (economic context, 9 `_comp`, 3 `_triv`, 11 `Z_sys`) with per-item "leave unanswered" toggle → live Hot-Deck imputation; outputs predicted band badge, 0–10 score, band probability bars, archetype card with risk gauges, European reference distribution.

## Brand personality & voice

- Analytical, data-science oriented; precise technical terminology (SARIMAX, Spearman, Hot-Deck, ablations).
- Transparent about caveats (e.g., "API offline" status pill; unknown timeseries payload shape flagged in UI).

## Visual design & UX direction

- Tailwind dashboard layout: top bar with API status pill, tabbed navigation, card-based panels.
- Recharts for all visualizations; consistent shared primitives (loading/error states, KPI strips, card/chart wrappers).
- Badge patterns: PASS audit badges, predicted-band badge, color-coded economic tiers.
- **Radial "pizza-slice" selector pattern** (user-approved): segmented circular selector with highlighted active slice (white outline) plus a small clickable legend below (color dot, label, count, item list). Used for economic cluster (`ecogroupfc`) in the Simulator — prefer this pattern for categorical cluster selections going forward.
- Collapsible methodology cards, sortable tables, dropdowns grouped by variable family, filter chips/dropdowns, slider inputs, skip toggles for missing answers.
- **Simulator layout (established)**: full-width two-column form — left: radial `ecogroupfc` selector + legend, then 9 `_comp`; right: 3 `_triv`, then 11 `Z_sys` split into two sub-columns. Predict/Reset below columns; results dashboard spans full width as a three-panel row (prediction badge + probabilities | archetype card + risk gauges | reference distribution). Columns stack to single column on small screens. User values compact, width-efficient layouts over long scrolling forms.

## Decisions, constraints & rationale

- Backend is authoritative: endpoints mirror `app.py` exactly; frontend fetches `http://localhost:5000`.
- Stack: Vite + React + TypeScript + Tailwind + Recharts; type-check passes in production build.
- Simulator's `ecogroupfc` input is a 3-slice radial selector (Poor/Mid/Rich); country-to-tier legend fetched live from backend's multivariate endpoint (`by_country`, shared with Tab 3) — no hardcoded country lists. Legend shows ISO-2 codes; if API offline, pizza still works but legend reports clusters unavailable.
- Tab 4 payload from `l8_timeseries_dicts.joblib` has undocumented structure → parser tries common key shapes, shows message if unmatched.
- Hot-Deck imputation handled live via skip toggles per unanswered item (backend imputation).

## Open questions & assumptions

- Actual key structure of `l8_timeseries_dicts.joblib` — trend chart may need parser adjustment.
- Assumes Flask API run locally on port 5000; UI shows reachable/offline status.
- Inference details (endpoint paths, metric definitions) derive from `app.py`; changes there require frontend sync.
- Simulator two-column proportions not yet user-validated on wide screens; user may request adjustments if panels feel tight.
- Legend could be enhanced later: full country names instead of ISO-2 codes, or region-based ordering (user hasn't requested).