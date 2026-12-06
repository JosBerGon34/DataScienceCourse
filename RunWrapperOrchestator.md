# ESS11 Ideological & Systemic Archetype Pipeline — Automated Wrapper (`L0` $\rightarrow$ `L10`)

Self-contained, OS-agnostic MLOps orchestrator for the European Social Survey Round 11 (`ESS11`) ideological and systemic archetype pipeline.

## 1. Environment Setup (`Python 3.13`):
Create a clean virtual environment using **Python 3.13** (required for exact `.joblib` binary compatibility) and install the minimal pipeline dependencies:

```bash
python3.13 -m venv .venv
source .venv/bin/activate
python -m pip install --upgrade pip
pip install -r requirements.txt

## 2. One-Command Automated Execution:

PYTHONPATH=src python src/steps/ess11_pipeline.py


### What Happens Automatically:

1. **Workspace Anchoring (`src/paths.py`):** Resolves all paths relative to the repository root regardless of the host OS or working directory.
    
2. **Remote Contract & Raw Staging (`Hugging Face`):** Downloads missing input files (`ESSCodebook.html`, `valid_cols.json`, `blacklist.json`, and `ESSproject.csv`) into `./temp/` from `JBG89Spain/ESSsurveys.sav`.
    
3. **Sequential Relational & ML Build (`L0` $\rightarrow$ `L10`):**
    
    - Filters `essround == 11` (`42,627` valid respondents across 30 countries) and harmonizes macroeconomic tiers into `temp/ess11.duckdb`.
        
    - Fits fold-safe `FoldSafeHotDeckImputer`, `ArchetypeSystemicSVC`, and `FoldSafeSemanticProjector` (`9-Fold StratifiedGroupKFold` grouped strictly by `cntry`).
        
    - Trains and prunes the `XGBoost_MultiSoftprob` winner (`35` features) and runs the 8 zero-leakage Golden Rules + Wilcoxon significance audits.
        
4. **Automated Cleanup:** Deletes the raw `1.16 GB` `ESSproject.csv` and temporary staging files upon completion, leaving only the cooked relational database and production bundles.
    

## 3. Generated Artifacts

- `temp/ess11.duckdb` — Cooked relational database (`12` validated tables from `l0_manifest` to `l10_golden_rules_audit` and `l10_wilcoxon_audit`).
    
- `persisted/models/l8_semantic_fe_svc_bundle.joblib` — Out-of-fold systemic archetype SVC & semantic feature projector.
    
- `persisted/models/l9_best_model_bundle.joblib` — Pruned 35-feature `XGBoost_MultiSoftprob` classifier.
    
- `persisted/models/l10_unified_production_b