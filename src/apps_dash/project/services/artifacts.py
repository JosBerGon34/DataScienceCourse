from __future__ import annotations

import importlib.util
import os
import re
import sys
import urllib.request
from pathlib import Path
from typing import Any

import joblib

CURRENT_FILE = Path(__file__).resolve()
PROJECT_DIR = CURRENT_FILE.parents[1]
CACHE_DIR = PROJECT_DIR / ".cache_artifacts"

# Intenta localizar src/steps si existe en un árbol padre; si no, usa copia local dentro de project/
_REPO_ROOT_CANDIDATE = CURRENT_FILE.parents[4] if len(CURRENT_FILE.parents) > 4 else PROJECT_DIR
_SRC_CANDIDATE = _REPO_ROOT_CANDIDATE / "src"

for _p in (PROJECT_DIR, PROJECT_DIR / "services", _SRC_CANDIDATE):
    if _p.exists() and str(_p) not in sys.path:
        sys.path.insert(0, str(_p))

try:
    import steps.ess11_pipeline  # noqa: F401
except ModuleNotFoundError:
    _local_wrapper = PROJECT_DIR / "services" / "ess11_pipeline.py"
    if _local_wrapper.exists():
        _spec = importlib.util.spec_from_file_location("steps.ess11_pipeline", _local_wrapper)
        if _spec and _spec.loader:
            _mod = importlib.util.module_from_spec(_spec)
            sys.modules["steps.ess11_pipeline"] = _mod
            _spec.loader.exec_module(_mod)

DEFAULT_HF_BASE_URL = "https://huggingface.co/datasets/JBG89Spain/ESS11Project/resolve/main"
ARTIFACT_BASE_URL = os.getenv("ARTIFACT_BASE_URL", DEFAULT_HF_BASE_URL).rstrip("/")

_IS_CLOUD_RUNTIME = any(
    os.getenv(k) for k in ("PLOTLY_APP_NAME", "PLOTLY_CLOUD", "RENDER", "SPACE_ID", "K_SERVICE")
)
FORCE_REMOTE = os.getenv("FORCE_REMOTE_ARTIFACTS", "1" if _IS_CLOUD_RUNTIME else "0").strip().lower() in {
    "1",
    "true",
    "yes",
}

TEMP_DIR = CACHE_DIR / "tables"
MODELS_DIR = CACHE_DIR / "models"
DOCS_CACHE_DIR = CACHE_DIR / "docs"
ARTIFACTS_DIR = MODELS_DIR

SYNTHESIS_REMOTE_REL = "docs/S6.0_SYNTHESIS.md"
SYNTHESIS_REMOTE_URL = f"{ARTIFACT_BASE_URL}/{SYNTHESIS_REMOTE_REL}"

SYNTHESIS_LOCAL_CANDIDATES = [
    PROJECT_DIR / "docs" / "S6.0_SYNTHESIS.md",
    PROJECT_DIR / "S6.0_SYNTHESIS.md",
    _REPO_ROOT_CANDIDATE / "docs" / "S6.0_SYNTHESIS.md",
    _REPO_ROOT_CANDIDATE / "notebooks" / "S6.0_SYNTHESIS.md",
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


def _download_file(remote_url: str, dest_path: Path, timeout: int = 45) -> Path | None:
    try:
        dest_path.parent.mkdir(parents=True, exist_ok=True)
        tmp_path = dest_path.with_suffix(dest_path.suffix + ".part")
        req = urllib.request.Request(remote_url, headers={"User-Agent": "ESS11-Dash/1.0"})
        with urllib.request.urlopen(req, timeout=timeout) as resp, open(tmp_path, "wb") as out:
            while chunk := resp.read(1024 * 1024):
                out.write(chunk)
        if not tmp_path.exists() or tmp_path.stat().st_size == 0:
            tmp_path.unlink(missing_ok=True)
            return None
        tmp_path.replace(dest_path)
        return dest_path
    except Exception as exc:
        print(f"[WARN] Could not fetch remote artifact {remote_url}: {exc}")
        return None


def resolve_artifact(local_path: Path, remote_rel_path: str) -> Path:
    """Resolves artifacts from Hugging Face with local disk cache and local fallback."""
    remote_url = f"{ARTIFACT_BASE_URL}/{remote_rel_path.lstrip('/')}"
    if FORCE_REMOTE or not local_path.exists() or local_path.stat().st_size == 0:
        downloaded = _download_file(remote_url, local_path)
        if downloaded is not None:
            return downloaded
    return local_path


DB_PATH = resolve_artifact(TEMP_DIR / "ess11_serving.duckdb", "serving/ess11_serving.duckdb")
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


def _safe_joblib_load(path: Path) -> dict[str, Any]:
    if not path.exists() or path.stat().st_size == 0:
        return {}
    try:
        loaded = joblib.load(path)
        return loaded if isinstance(loaded, dict) else {"pipeline": loaded}
    except Exception as exc:
        print(f"[WARN] Failed to load bundle {path.name}: {exc}")
        return {}


def _parse_synthesis_markdown(raw_md: str) -> list[dict[str, str]]:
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
    return sections


def load_synthesis_markdown() -> str:
    cache_md = DOCS_CACHE_DIR / "S6.0_SYNTHESIS.md"
    if FORCE_REMOTE or not cache_md.exists() or cache_md.stat().st_size < 50:
        downloaded = _download_file(SYNTHESIS_REMOTE_URL, cache_md)
        if downloaded is not None:
            return downloaded.read_text(encoding="utf-8")

    if cache_md.exists() and cache_md.stat().st_size > 0:
        return cache_md.read_text(encoding="utf-8")

    local_hit = next(
        (p for p in SYNTHESIS_LOCAL_CANDIDATES if p.exists() and p.stat().st_size > 0),
        None,
    )
    return local_hit.read_text(encoding="utf-8") if local_hit is not None else ""


def get_synthesis_sections() -> list[dict[str, str]]:
    raw_md = load_synthesis_markdown()
    sections = _parse_synthesis_markdown(raw_md) if raw_md else []
    if not sections:
        return [BLOCK_0_INTRO_SECTION]
    has_intro = any(s["title"].strip().startswith("0.") for s in sections)
    return sections if has_intro else [BLOCK_0_INTRO_SECTION, *sections]


class ArtifactRegistry:
    """Singleton in-memory cache for production bundles and time-series payloads."""

    def __init__(self) -> None:
        self.l10_bundle: dict[str, Any] = _safe_joblib_load(L10_BUNDLE_PATH)
        self.pipeline = self.l10_bundle.get("pipeline") or self.l10_bundle.get("pipeline_wrapper")
        self.ts_dicts: dict[str, Any] = _safe_joblib_load(TS_DICTS_PATH)
        self.sarimax_bundle: dict[str, Any] = _safe_joblib_load(SARIMAX_PATH)


REGISTRY = ArtifactRegistry()


def get_timeseries_payload() -> dict[str, Any]:
    return {
        "ts_dicts": REGISTRY.ts_dicts,
        "sarimax_bundle": REGISTRY.sarimax_bundle,
    }