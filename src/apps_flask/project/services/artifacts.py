# 2. Flask Backend Code (/DataScienceCourse/src/apps_flask/project/)
# A) services/artifacts.py (Single load of .joblib bundles and ess11_pipeline.py coordinator)

from __future__ import annotations
import os
import re
import sys
import urllib.request
from pathlib import Path
from typing import Any
import joblib

# Resolve repository root (/DataScienceCourse)
ROOT = Path(__file__).resolve().parents[4]
SRC_DIR = ROOT / "src"
if str(SRC_DIR) not in sys.path:
    sys.path.insert(0, str(SRC_DIR))

from paths import setup_workspace
import steps.ess11_pipeline  # noqa: F401 # Required to deserialize the pipeline in joblib

PATHS = setup_workspace()
TEMP_DIR = PATHS["TABLES"]
MODELS_DIR = PATHS.get("MODELS", ROOT / "persisted" / "models")

# Default base URL pointing to your dataset of artifacts on Hugging Face
DEFAULT_HF_BASE_URL = "https://huggingface.co/datasets/JBG89Spain/ESS11Project/resolve/main"
ARTIFACT_BASE_URL = os.getenv("ARTIFACT_BASE_URL", DEFAULT_HF_BASE_URL).rstrip("/")
FORCE_REMOTE = os.getenv("FORCE_REMOTE_ARTIFACTS", "0") == "1"


def resolve_artifact(local_path: Path, remote_rel_path: str) -> Path:
    """
    Resolves artifacts using a dual approach:
    1. If it exists locally (and FORCE_REMOTE=0), returns it instantly (<1 ms).
    2. If it does not exist locally (e.g., cloud deployment without binaries in Git),
       downloads it from JBG89Spain/ESS11Project on Hugging Face and caches it to disk.
    """
    if not FORCE_REMOTE and local_path.exists() and local_path.stat().st_size > 0:
        return local_path

    if not ARTIFACT_BASE_URL:
        raise FileNotFoundError(
            f"Artifact not found locally ({local_path}) and ARTIFACT_BASE_URL is empty."
        )

    remote_url = f"{ARTIFACT_BASE_URL}/{remote_rel_path.lstrip('/')}"
    local_path.parent.mkdir(parents=True, exist_ok=True)
    tmp_path = local_path.with_suffix(local_path.suffix + ".tmp")

    print(f"[INFO] Downloading remote artifact: {remote_url} -> {local_path}")
    urllib.request.urlretrieve(remote_url, tmp_path)
    tmp_path.replace(local_path)
    return local_path


def _resolve_synthesis_md() -> Path | None:
    """Checks local candidate paths first, then falls back to Hugging Face remote paths."""
    local_candidates = [
        ROOT / "notebooks" / "S6.0_SYNTHESIS.md",
        ROOT / "docs" / "S6.0_SYNTHESIS.md",
        ROOT / "S6.0_SYNTHESIS.md",
        TEMP_DIR / "S6.0_SYNTHESIS.md",
    ]
    if not FORCE_REMOTE:
        for p in local_candidates:
            if p.exists() and p.stat().st_size > 0:
                return p

    cache_target = TEMP_DIR / "S6.0_SYNTHESIS.md"
    for remote_rel in ("docs/S6.0_SYNTHESIS.md", "notebooks/S6.0_SYNTHESIS.md", "S6.0_SYNTHESIS.md"):
        try:
            return resolve_artifact(cache_target, remote_rel)
        except Exception:
            continue
    return None


# ------------------------------------------------------------------------------
# Local paths and their remote equivalent in JBG89Spain/ESS11Project
# ------------------------------------------------------------------------------
MD_SYNTHESIS_PATH = _resolve_synthesis_md()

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


class ArtifactRegistry:
    """Singleton that keeps models and dictionaries in memory without recalculating per request."""

    def __init__(self) -> None:
        self.l10_bundle: dict[str, Any] = joblib.load(L10_BUNDLE_PATH) if L10_BUNDLE_PATH.exists() else {}
        self.pipeline = self.l10_bundle.get("pipeline")
        self.ts_dicts: dict[str, Any] = joblib.load(TS_DICTS_PATH) if TS_DICTS_PATH.exists() else {}
        self.sarimax_bundle: dict[str, Any] = joblib.load(SARIMAX_PATH) if SARIMAX_PATH.exists() else {}

    def get_synthesis_sections(self) -> list[dict[str, str]]:
        md_path = MD_SYNTHESIS_PATH or _resolve_synthesis_md()
        if md_path is None or not md_path.exists():
            return []
        raw_md = md_path.read_text(encoding="utf-8")
        # Split on level-2 or level-3 markdown headers
        chunks = re.split(r"(?m)^#{2,3}\s+", raw_md)
        sections = []
        for idx, chunk in enumerate(chunks):
            chunk = chunk.strip()
            if not chunk:
                continue
            lines = chunk.splitlines()
            title = lines[0].strip()
            body = "\n".join(lines[1:]).strip()
            if not body and idx == 0:
                continue
            slug = re.sub(r"[^a-z0-9]+", "_", title.lower()).strip("_") or f"sec_{idx}"
            sections.append({"id": slug, "title": title, "markdown": body})
        return sections
        
    def get_timeseries_payload(self) -> dict[str, Any]:
        ts_bundle = self.ts_dicts or {}
        sarimax_bundle = self.sarimax_bundle or {}
        wave_records = ts_bundle.get("wave_summary_records") or []
        tri_tier = ts_bundle.get("tri_tier_countries") or {}
        sarimax_countries = sarimax_bundle.get("countries") or {}

        grouped: dict[str, list[dict[str, Any]]] = {}
        for rec in wave_records:
            cntry = str(rec.get("cntry") or "").strip().upper()
            if cntry:
                grouped.setdefault(cntry, []).append(rec)

        series_by_country: dict[str, dict[str, Any]] = {}
        for cntry, rows in grouped.items():
            rows_sorted = sorted(
                rows,
                key=lambda r: (
                    int(r["year"]) if r.get("year") is not None else 0,
                    int(r["essround"]) if r.get("essround") is not None else 0,
                ),
            )
            meta = tri_tier.get(cntry, {})
            sar_meta = sarimax_countries.get(cntry, {})
            series_by_country[cntry] = {
                "cntry": cntry,
                "name": meta.get("name") or sar_meta.get("country_name") or cntry,
                "iso3": meta.get("iso3"),
                "ecogroup": meta.get("ecogroup") or sar_meta.get("ecogroup"),
                "ecogroupfc": meta.get("ecogroupfc"),
                "years": [r.get("year") for r in rows_sorted],
                "essrounds": [r.get("essround") for r in rows_sorted],
                "dates": [r.get("date") for r in rows_sorted],
                "lrscale_wave": [r.get("lrscale_wave") for r in rows_sorted],
                "happy_wave": [r.get("happy_wave") for r in rows_sorted],
                "n_obs": [r.get("n_obs") for r in rows_sorted],
            }

        priority = [c for c in ["DE", "ES", "BG"] if c in series_by_country]
        others = sorted(c for c in series_by_country if c not in priority)
        ordered = priority + others

        return {
            "created_utc": ts_bundle.get("created_utc"),
            "available_countries": sorted(sarimax_countries.keys()) or ["DE", "ES", "BG"],
            "tri_tier_countries": tri_tier,
            "exog_cols": ts_bundle.get("exog_cols") or [],
            "ess_round_year": ts_bundle.get("ess_round_year") or {},
            "ess_party_dicts": ts_bundle.get("ess_party_dicts") or [],
            "multibar_eda": ts_bundle.get("multibar_eda") or {},
            "wave_summary_records": wave_records,
            "series": {c: series_by_country[c] for c in ordered},
        }

REGISTRY = ArtifactRegistry()