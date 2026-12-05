from __future__ import annotations

import importlib.util
import os
import re
import sys
import urllib.request
from pathlib import Path
from typing import Any

import joblib

# Resolver raíz del repositorio (/DataScienceCourse) desde src/apps_dash/project/services/
ROOT = Path(__file__).resolve().parents[4]
PROJECT_DIR = Path(__file__).resolve().parents[1]
SRC_DIR = ROOT / "src"

for _path in (SRC_DIR, PROJECT_DIR):
    if _path.exists() and str(_path) not in sys.path:
        sys.path.insert(0, str(_path))

# Registrar el coordinador de pipeline ANTES de deserializar bundles .joblib
_REPO_PIPELINE = ROOT / "src" / "steps" / "ess11_pipeline.py"
_LOCAL_PIPELINE = Path(__file__).resolve().parent / "ess11_pipeline.py"

try:
    import steps.ess11_pipeline  # noqa: F401
except ImportError:
    if _REPO_PIPELINE.exists():
        spec = importlib.util.spec_from_file_location("steps.ess11_pipeline", _REPO_PIPELINE)
    elif _LOCAL_PIPELINE.exists():
        spec = importlib.util.spec_from_file_location("steps.ess11_pipeline", _LOCAL_PIPELINE)
    else:
        spec = None

    if spec and spec.loader:
        mod = importlib.util.module_from_spec(spec)
        sys.modules["steps.ess11_pipeline"] = mod
        spec.loader.exec_module(mod)

try:
    from paths import setup_workspace

    PATHS = setup_workspace()
    TEMP_DIR = PATHS["TABLES"]
    MODELS_DIR = PATHS.get("MODELS", ROOT / "persisted" / "models")
except ImportError:
    BASE_CACHE = PROJECT_DIR / ".cache_artifacts"
    TEMP_DIR = BASE_CACHE / "tables"
    MODELS_DIR = BASE_CACHE / "models"

DEFAULT_HF_BASE_URL = "https://huggingface.co/datasets/JBG89Spain/ESS11Project/resolve/main"
ARTIFACT_BASE_URL = os.getenv("ARTIFACT_BASE_URL", DEFAULT_HF_BASE_URL).rstrip("/")
FORCE_REMOTE = os.getenv("FORCE_REMOTE_ARTIFACTS", "0") == "1"

SYNTHESIS_REMOTE_REL = "docs/S6.0_SYNTHESIS.md"
SYNTHESIS_REMOTE_URL = f"{ARTIFACT_BASE_URL}/{SYNTHESIS_REMOTE_REL}"
SYNTHESIS_CACHE_PATH = PROJECT_DIR / ".cache_artifacts" / "docs" / "S6.0_SYNTHESIS.md"
SYNTHESIS_LOCAL_CANDIDATES = [
    PROJECT_DIR / "docs" / "S6.0_SYNTHESIS.md",
    PROJECT_DIR / "S6.0_SYNTHESIS.md",
    ROOT / "docs" / "S6.0_SYNTHESIS.md",
    ROOT / "notebooks" / "S6.0_SYNTHESIS.md",
    TEMP_DIR / "S6.0_SYNTHESIS.md",
    SYNTHESIS_CACHE_PATH,
]

BLOCK_0_INTRO_SECTION: dict[str, str] = {
    "id": "0_research_objective_semantic_theory_h0_ceiling",
    "title": "0. Research Objective, Semantic Theory & Empirical ~0.72 ROC-AUC Ceiling",
    "markdown": (
        "- **Research Goal:** Approximate individual ideological self-placement (`lrscale` / 5-band `lrscale_band`) across 30 European "
        "countries ($N = 42,627$) and uncover latent systemic archetypes using European Social Survey (ESS11) micro-attitudes, "
        "response-pattern diagnostics, and semantic separation between evaluative attitudes (`_comp`), material/biographical anchors "
        "(`_triv`), and systemic legitimacy (`Z_sys`).\n"
        "- **Empirical Ceiling (~0.72 ROC-AUC Context):** Under strict country-grouped cross-validation (`StratifiedGroupKFold` by "
        "`cntry`, zero geographic leakage), without direct party/vote predictors, and with **32.29%** of respondents clustering at "
        "midpoint `5`, cross-national ESS ideology modeling faces a practical empirical ceiling around **~0.70–0.72 ROC-AUC** "
        "(with pure micro-attitudinal and semantic-dissonance models reaching **0.6708 ROC-AUC** and **0.3377 F1-Macro** in our "
        "pruned 32-feature `XGBoost_MultiSoftprob` across 9/9 folds, Wilcoxon $p = 0.0020$)."
    ),
}


def resolve_artifact(local_path: Path, remote_rel_path: str) -> Path:
    """
    Resuelve artefactos de forma dual:
    1. Si existe localmente (y FORCE_REMOTE=0), lo devuelve directamente.
    2. Si no existe localmente, lo descarga desde ARTIFACT_BASE_URL y lo cachea en disco.
    """
    if not FORCE_REMOTE and local_path.exists() and local_path.stat().st_size > 0:
        return local_path

    if not ARTIFACT_BASE_URL:
        raise FileNotFoundError(
            f"Artefacto no encontrado en local ({local_path}) y ARTIFACT_BASE_URL está vacía."
        )

    remote_url = f"{ARTIFACT_BASE_URL}/{remote_rel_path.lstrip('/')}"
    local_path.parent.mkdir(parents=True, exist_ok=True)
    tmp_path = local_path.with_suffix(local_path.suffix + ".tmp")

    print(f"[INFO] Descargando artefacto remoto: {remote_url} -> {local_path}")
    urllib.request.urlretrieve(remote_url, tmp_path)
    tmp_path.replace(local_path)
    return local_path


def _download_synthesis_md(dest_path: Path, remote_url: str = SYNTHESIS_REMOTE_URL, timeout: int = 15) -> Path | None:
    try:
        dest_path.parent.mkdir(parents=True, exist_ok=True)
        tmp_path = dest_path.with_suffix(".md.tmp")
        req = urllib.request.Request(remote_url, headers={"User-Agent": "ESS11-App/1.0"})
        with urllib.request.urlopen(req, timeout=timeout) as resp:
            content = resp.read()
        if not content or len(content) < 50:
            return None
        tmp_path.write_bytes(content)
        tmp_path.replace(dest_path)
        return dest_path
    except Exception as exc:
        print(f"[WARN] Could not download {remote_url}: {exc}")
        return None


def load_synthesis_markdown() -> str:
    if not FORCE_REMOTE:
        local_hit = next(
            (p for p in SYNTHESIS_LOCAL_CANDIDATES if p.exists() and p.stat().st_size > 0),
            None,
        )
        if local_hit is not None:
            return local_hit.read_text(encoding="utf-8")

    try:
        resolved = resolve_artifact(SYNTHESIS_CACHE_PATH, SYNTHESIS_REMOTE_REL)
        if resolved and Path(resolved).exists() and Path(resolved).stat().st_size > 0:
            return Path(resolved).read_text(encoding="utf-8")
    except Exception:
        pass

    downloaded = _download_synthesis_md(SYNTHESIS_CACHE_PATH, SYNTHESIS_REMOTE_URL)
    if downloaded is not None and downloaded.exists():
        return downloaded.read_text(encoding="utf-8")

    return ""


def _parse_synthesis_sections(raw_md: str) -> list[dict[str, str]]:
    sections: list[dict[str, str]] = []
    for idx, chunk in enumerate(re.split(r"(?m)^###\s+", raw_md)):
        chunk = chunk.strip()
        if not chunk:
            continue
        lines = chunk.splitlines()
        title = lines[0].strip()
        body = "\n".join(lines[1:]).strip()
        slug = re.sub(r"[^a-z0-9]+", "_", title.lower()).strip("_") or f"sec_{idx}"
        sections.append({"id": slug, "title": title, "markdown": body})

    if not sections:
        return [BLOCK_0_INTRO_SECTION]

    has_intro = any(s["title"].strip().startswith("0.") for s in sections)
    return sections if has_intro else [BLOCK_0_INTRO_SECTION, *sections]


_LOCAL_FULL_DB = TEMP_DIR / "ess11.duckdb"
_LOCAL_SERVING_DB = TEMP_DIR / "ess11_serving.duckdb"
DB_PATH = (
    _LOCAL_FULL_DB
    if (not FORCE_REMOTE and _LOCAL_FULL_DB.exists() and _LOCAL_FULL_DB.stat().st_size > 0)
    else resolve_artifact(_LOCAL_SERVING_DB, "serving/ess11_serving.duckdb")
)

CM_IMG_PATH = resolve_artifact(
    TEMP_DIR / "s5_l9_confusion_matrices_by_sys_profile.png",
    "serving/s5_l9_confusion_matrices_by_sys_profile.png",
)
L10_BUNDLE_PATH = resolve_artifact(
    MODELS_DIR / "l10_unified_production_bundle.joblib",
    "models/l10_unified_production_bundle.joblib",
)
TS_DICTS_PATH = resolve_artifact(
    MODELS_DIR / "l8_timeseries_dicts.joblib",
    "models/l8_timeseries_dicts.joblib",
)
SARIMAX_PATH = resolve_artifact(
    MODELS_DIR / "l8_sarimax_tri_tier.joblib",
    "models/l8_sarimax_tri_tier.joblib",
)

ARTIFACTS_DIR = MODELS_DIR


class ArtifactRegistry:
    """Singleton que mantiene en memoria los bundles y diccionarios sin recalcular en cada callback."""

    def __init__(self) -> None:
        self.l10_bundle: dict[str, Any] = (
            joblib.load(L10_BUNDLE_PATH) if L10_BUNDLE_PATH.exists() else {}
        )
        self.pipeline = self.l10_bundle.get("pipeline_wrapper") or self.l10_bundle.get("pipeline")
        self.ts_dicts: dict[str, Any] = (
            joblib.load(TS_DICTS_PATH) if TS_DICTS_PATH.exists() else {}
        )
        self.sarimax_bundle: dict[str, Any] = (
            joblib.load(SARIMAX_PATH) if SARIMAX_PATH.exists() else {}
        )

    def get_synthesis_sections(self) -> list[dict[str, str]]:
        raw_md = load_synthesis_markdown()
        return _parse_synthesis_sections(raw_md)

    def get_timeseries_payload(self) -> dict[str, Any]:
        d = self.ts_dicts or {}
        s = self.sarimax_bundle or {}
        countries_meta = d.get("tri_tier_countries") or {
            "DE": {"name": "Germany", "ecogroup": "Rich"},
            "ES": {"name": "Spain", "ecogroup": "Mid"},
            "BG": {"name": "Bulgaria", "ecogroup": "Poor"},
        }
        waves = d.get("wave_summary_records") or []

        series_by_cntry: dict[str, dict[str, Any]] = {}
        for code, meta in countries_meta.items():
            rows = sorted(
                [r for r in waves if str(r.get("cntry", "")).upper() == code.upper()],
                key=lambda x: x.get("year", 0),
            )
            series_by_cntry[code] = {
                "name": meta.get("name", code),
                "ecogroup": meta.get("ecogroup", ""),
                "years": [r.get("year") for r in rows],
                "lrscale_wave": [r.get("lrscale_wave") for r in rows],
                "happy_wave": [r.get("happy_wave") for r in rows],
                "is_patched": [bool(r.get("is_patched", False)) for r in rows],
            }

        return {
            "created_utc": d.get("created_utc") or s.get("created_utc", ""),
            "exog_cols": d.get("exog_cols") or s.get("exog_cols") or [],
            "series": series_by_cntry,
            "multibar_eda": d.get("multibar_eda") or {},
            "available_countries": sorted((s.get("countries") or {}).keys()) or sorted(series_by_cntry.keys()),
        }


REGISTRY = ArtifactRegistry()


def get_synthesis_sections() -> list[dict[str, str]]:
    return REGISTRY.get_synthesis_sections()


def get_timeseries_payload() -> dict[str, Any]:
    return REGISTRY.get_timeseries_payload()