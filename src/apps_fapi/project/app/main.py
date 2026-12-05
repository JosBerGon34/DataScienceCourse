from __future__ import annotations

import logging
import os

from fastapi import BackgroundTasks, FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.funnel import build_funnel_context, resolve_three_avenues
from app.notifier import send_profile_email
from app.schemas import ProfilePackageRequest, ProfilePackageResponse

logging.basicConfig(
    level=getattr(logging, os.getenv("LOG_LEVEL", "INFO").upper(), logging.INFO),
    format="%(asctime)s | %(levelname)s | %(name)s | %(message)s",
)

raw_origins = os.getenv("ALLOWED_ORIGINS", "http://localhost:8050,https://jbgproject.plotly.app")
allowed_origins = [origin.strip() for origin in raw_origins.split(",") if origin.strip()]

default_eco_cluster = int(os.getenv("DEFAULT_ECO_CLUSTER", "1").strip())
high_nan_threshold = int(os.getenv("HIGH_NAN_THRESHOLD", "5").strip())

app = FastAPI(
    title="ESS11 Telemetry & Funnel Profile Service",
    version="0.1.0",
    description="Receives structured telemetry from the Dash simulator, applies opt-in anonymity and NaN awareness, and resolves a 3-way generic-to-specific recommendation funnel.",
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=allowed_origins or ["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.get("/health")
def health_check() -> dict[str, str | int]:
    return {
        "status": "ok",
        "service": "ess11-profile-funnel",
        "default_eco_cluster": default_eco_cluster,
    }


@app.post("/api/v1/profile-package", response_model=ProfilePackageResponse)
def create_profile_package(
    req: ProfilePackageRequest,
    background_tasks: BackgroundTasks,
) -> ProfilePackageResponse:
    ctx = build_funnel_context(
        req=req,
        default_eco_cluster=default_eco_cluster,
        high_nan_threshold=high_nan_threshold,
    )
    recommendations = resolve_three_avenues(req=req, ctx=ctx)

    response = ProfilePackageResponse(
        telemetry_accepted=bool(req.share_for_study),
        funnel_scope_level=ctx.scope_level,
        effective_context=ctx,
        recommendations=recommendations,
        email_queued=False,
    )

    if req.share_for_study and req.demographics.email:
        background_tasks.add_task(
            send_profile_email,
            str(req.demographics.email),
            response.model_dump(),
        )
        response.email_queued = True

    return response