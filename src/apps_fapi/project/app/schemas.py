from __future__ import annotations

from typing import Any, Literal
from pydantic import BaseModel, EmailStr, Field, field_validator

GenderLiteral = Literal["male", "female", "other"]
EducationLiteral = Literal[
    "no_studies",
    "eso",
    "vocational_mid",
    "bachiller_vocational_high",
    "degree",
    "doctorate",
]


class AnonField(BaseModel):
    value: int | float | str | None = None
    is_anon: bool = True


class StudyDemographics(BaseModel):
    name: AnonField = Field(default_factory=lambda: AnonField(is_anon=True))
    age: AnonField = Field(default_factory=lambda: AnonField(is_anon=True))
    gender: AnonField = Field(default_factory=lambda: AnonField(is_anon=True))
    country_iso2: AnonField = Field(default_factory=lambda: AnonField(is_anon=True))
    city: str | None = None
    education: AnonField = Field(default_factory=lambda: AnonField(is_anon=True))
    gross_income_eur: AnonField = Field(default_factory=lambda: AnonField(is_anon=True))
    email: EmailStr | None = None

    @field_validator("email", mode="before")
    @classmethod
    def _empty_email_to_none(cls, v: Any) -> Any:
        if isinstance(v, str) and not v.strip():
            return None
        return v.strip() if isinstance(v, str) else v

    @field_validator("city", mode="before")
    @classmethod
    def _clean_city(cls, v: Any) -> Any:
        if isinstance(v, str):
            cleaned = v.strip()
            return cleaned or None
        return v


class SimulatorPredictionSummary(BaseModel):
    ecogroupfc: int = Field(default=1, ge=0, le=2)
    lrscale_band_argmax: str | None = None
    lrscale_expected_0_10: float | None = Field(default=None, ge=0.0, le=10.0)
    archetype_label: str | None = None
    nan_variables: list[str] = Field(default_factory=list)
    answers: dict[str, int | float | None] = Field(default_factory=dict)


class ProfilePackageRequest(BaseModel):
    source_page: str = "https://jbgproject.plotly.app/5.simulator"
    share_for_study: bool = False
    prediction: SimulatorPredictionSummary = Field(default_factory=SimulatorPredictionSummary)
    demographics: StudyDemographics = Field(default_factory=StudyDemographics)


class FunnelContext(BaseModel):
    scope_level: int = Field(ge=0, le=3)  # 0=EU/Cluster, 1=Country, 2=City, 3=Demographic
    eco_cluster: int = Field(ge=0, le=2)
    country_iso2: str | None = None
    city: str | None = None
    age: int | None = None
    gender: str | None = None
    education: str | None = None
    income_tier: str | None = None
    nan_count: int = 0
    high_nan_uncertainty: bool = False
    anonymized_fields: list[str] = Field(default_factory=list)


class ThreeAvenuesRecommendations(BaseModel):
    political_and_social_groups: list[str] = Field(default_factory=list)
    nonprofits_and_influencers: list[str] = Field(default_factory=list)
    social_leisure: list[str] = Field(default_factory=list)


class ProfilePackageResponse(BaseModel):
    telemetry_accepted: bool
    funnel_scope_level: int
    effective_context: FunnelContext
    recommendations: ThreeAvenuesRecommendations
    email_queued: bool = False