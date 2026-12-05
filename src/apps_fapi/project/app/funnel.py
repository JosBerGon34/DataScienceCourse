from __future__ import annotations

import re
from typing import Any

from app.catalogs import (
    EU_BASE_CATALOG,
    get_archetype_entries,
    get_city_entries,
    get_cluster_entries,
    get_country_entries,
)
from app.schemas import (
    FunnelContext,
    ProfilePackageRequest,
    ThreeAvenuesRecommendations,
)


def _clean_iso2(raw_val: Any) -> str | None:
    if not isinstance(raw_val, str):
        return None
    cleaned = re.sub(r"[^A-Za-z]", "", raw_val).upper()[:2]
    return cleaned if len(cleaned) == 2 else None


def _age_cohort(age: int | None) -> str | None:
    if age is None:
        return None
    if age < 25:
        return "18-24"
    if age < 35:
        return "25-34"
    if age < 50:
        return "35-49"
    if age < 65:
        return "50-64"
    return "65+"


def _income_tier(income_eur: float | None) -> str | None:
    if income_eur is None:
        return None
    if income_eur < 22000:
        return "lower-income tier (<22k€)"
    if income_eur < 45000:
        return "middle-income tier (22k€-45k€)"
    return "upper-income tier (45k€+)"


def build_funnel_context(
    req: ProfilePackageRequest,
    default_eco_cluster: int = 1,
    high_nan_threshold: int = 5,
) -> FunnelContext:
    demo = req.demographics
    pred = req.prediction

    eco_cluster = int(pred.ecogroupfc if pred.ecogroupfc is not None else default_eco_cluster)
    anonymized_fields: list[str] = []

    if demo.name.is_anon:
        anonymized_fields.append("name")

    age: int | None = None
    if demo.age.is_anon or demo.age.value is None:
        anonymized_fields.append("age")
    else:
        age = int(demo.age.value)

    gender: str | None = None
    if demo.gender.is_anon or not demo.gender.value:
        anonymized_fields.append("gender")
    else:
        gender = str(demo.gender.value).strip().lower()

    country_iso2: str | None = None
    if demo.country_iso2.is_anon:
        anonymized_fields.append("country_iso2")
        anonymized_fields.append("city")
        city: str | None = None
    else:
        country_iso2 = _clean_iso2(demo.country_iso2.value)
        city = demo.city.strip() if (isinstance(demo.city, str) and demo.city.strip()) else None
        if not city:
            anonymized_fields.append("city")

    education: str | None = None
    if demo.education.is_anon or not demo.education.value:
        anonymized_fields.append("education")
    else:
        education = str(demo.education.value).strip()

    income_tier: str | None = None
    if demo.gross_income_eur.is_anon or demo.gross_income_eur.value is None:
        anonymized_fields.append("gross_income_eur")
    else:
        income_tier = _income_tier(float(demo.gross_income_eur.value))

    # Nivel de embudo:
    # 0 = EU + Clúster económico
    # 1 = País (ISO2)
    # 2 = Ciudad
    # 3 = Demografía específica (edad, género, estudios o renta)
    scope_level = 0
    if country_iso2:
        scope_level = 1
        if city:
            scope_level = 2
    if any(x is not None for x in (age, gender, education, income_tier)):
        scope_level = max(scope_level, 3)

    nan_count = len(pred.nan_variables or [])
    high_nan_uncertainty = nan_count >= high_nan_threshold

    return FunnelContext(
        scope_level=scope_level,
        eco_cluster=eco_cluster,
        country_iso2=country_iso2,
        city=city,
        age=age,
        gender=gender,
        education=education,
        income_tier=income_tier,
        nan_count=nan_count,
        high_nan_uncertainty=high_nan_uncertainty,
        anonymized_fields=anonymized_fields,
    )


def _dedupe_keep_order(items: list[str]) -> list[str]:
    seen: set[str] = set()
    out: list[str] = []
    for item in items:
        if item and item not in seen:
            seen.add(item)
            out.append(item)
    return out


def resolve_three_avenues(
    req: ProfilePackageRequest,
    ctx: FunnelContext,
) -> ThreeAvenuesRecommendations:
    pred = req.prediction
    band_txt = pred.lrscale_band_argmax or "unassigned band"
    arch_txt = pred.archetype_label or "Anomalo_Indeterminado"

    cluster_data = get_cluster_entries(ctx.eco_cluster)
    country_data = get_country_entries(ctx.country_iso2)
    city_data = get_city_entries(ctx.city)
    arch_entries = get_archetype_entries(pred.archetype_label)

    # --- Vía 1: Partidos, grupos político-ideológicos, cívicos y de protesta ---
    pol_items: list[str] = list(EU_BASE_CATALOG["political_and_social_groups"])
    pol_items.extend(cluster_data.get("political_and_social_groups", []))
    pol_items.append(f"[EU / Cluster {ctx.eco_cluster}] Ideological & civic groups aligned with {band_txt}")

    if ctx.high_nan_uncertainty:
        pol_items.append(
            f"[Broad / Low-Commitment Filter] Cross-cutting civic & citizen-interest groups ({ctx.nan_count} NaN vars in simulator)"
        )

    if ctx.scope_level >= 1 and ctx.country_iso2:
        pol_items.extend(country_data.get("political_and_social_groups", []))
        pol_items.append(f"[{ctx.country_iso2}] National political youth/civic groups & citizen/EU-debate associations ({band_txt})")

    if ctx.scope_level >= 2 and ctx.city:
        pol_items.extend(city_data.get("political_and_social_groups", []))
        pol_items.append(f"[{ctx.city}] Local neighborhood assemblies & civic protest/advocacy groups")

    # --- Vía 2: ONGs / asociaciones sin ánimo de lucro e influencers según arquetipo ---
    ng_items: list[str] = list(EU_BASE_CATALOG["nonprofits_and_influencers"])
    ng_items.extend(cluster_data.get("nonprofits_and_influencers", []))
    ng_items.extend(arch_entries)

    geo_scope = ctx.city or ctx.country_iso2 or f"EU / EcoCluster-{ctx.eco_cluster}"
    demo_filters = [
        p for p in [
            f"age={ctx.age}" if ctx.age is not None else None,
            f"gender={ctx.gender}" if ctx.gender else None,
            f"edu={ctx.education}" if ctx.education else None,
            ctx.income_tier,
        ] if p
    ]

    if demo_filters:
        ng_items.append(
            f"[{geo_scope} · {', '.join(demo_filters)}] Curated non-profits & creators matching '{arch_txt}'"
        )
    else:
        ng_items.append(
            f"[{geo_scope} · Anon demographics] Broad EU/cluster non-profits & creators for '{arch_txt}'"
        )

    # --- Vía 3: Actividades de ocio social ---
    leisure_items: list[str] = list(EU_BASE_CATALOG["social_leisure"])
    leisure_items.extend(cluster_data.get("social_leisure", []))

    if ctx.scope_level >= 1 and ctx.country_iso2:
        leisure_items.extend(country_data.get("social_leisure", []))

    if ctx.scope_level >= 2 and ctx.city:
        leisure_items.extend(city_data.get("social_leisure", []))

    cohort = _age_cohort(ctx.age)
    if cohort:
        leisure_items.append(f"[{geo_scope} · Cohort {cohort}] Social leisure meetups & group activities")
    if ctx.gender:
        leisure_items.append(f"[{geo_scope} · Gender={ctx.gender}] Inclusive social & community leisure spaces")

    return ThreeAvenuesRecommendations(
        political_and_social_groups=_dedupe_keep_order(pol_items),
        nonprofits_and_influencers=_dedupe_keep_order(ng_items),
        social_leisure=_dedupe_keep_order(leisure_items),
    )