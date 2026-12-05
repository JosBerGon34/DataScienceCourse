from __future__ import annotations

from typing import Any

ECO_CLUSTER_NAMES: dict[int, str] = {
    0: "Poor (Lower-income tier)",
    1: "Mid (Middle-income tier)",
    2: "Rich (High-income tier)",
}

EU_BASE_CATALOG: dict[str, list[str]] = {
    "political_and_social_groups": [
        "European civic policy & democracy roundtables",
        "EU citizen consumer & digital rights advocacy networks",
        "Cross-border European youth & social debate forums",
    ],
    "nonprofits_and_influencers": [
        "European civil society & public policy observatories",
        "Independent European data & social research creators",
    ],
    "social_leisure": [
        "European cultural exchanges, open debates & community meetups",
        "Public lectures, documentary screenings & civic book clubs",
    ],
}

CLUSTER_CATALOG: dict[int, dict[str, list[str]]] = {
    0: {
        "political_and_social_groups": [
            "Lower-income tier economic & cost-of-living advocacy groups",
            "Regional labor & housing affordability citizen initiatives",
        ],
        "nonprofits_and_influencers": [
            "Social inclusion & local mutual-aid NGOs (Cluster 0)",
            "Community commentators focused on living costs & regional development",
        ],
        "social_leisure": [
            "Low-cost neighborhood cultural centers & open community events",
            "Local sports & outdoor walking groups",
        ],
    },
    1: {
        "political_and_social_groups": [
            "Middle-income tier fiscal, welfare & public-services debate groups",
            "EU integration vs. national sovereignty civic forums",
        ],
        "nonprofits_and_influencers": [
            "Civic governance & public-policy non-profits (Cluster 1)",
            "Analysts & creators covering European economy and social cohesion",
        ],
        "social_leisure": [
            "Urban cultural meetups, after-work talks & boardgame circles",
            "Local running/cycling clubs & civic workshops",
        ],
    },
    2: {
        "political_and_social_groups": [
            "High-income tier tax, sustainability & institutional reform forums",
            "Cross-border EU governance & regulatory debate circles",
        ],
        "nonprofits_and_influencers": [
            "Sustainability, innovation & institutional research foundations (Cluster 2)",
            "Policy & macro-trend creators with data-driven commentary",
        ],
        "social_leisure": [
            "Design, tech & civic innovation meetups",
            "Specialty coffee/wine tastings, exhibitions & outdoor clubs",
        ],
    },
}

COUNTRY_CATALOG: dict[str, dict[str, list[str]]] = {
    "ES": {
        "political_and_social_groups": [
            "Juventudes de partidos nacionales (PP / PSOE y formaciones juveniles)",
            "Plataformas ciudadanas de defensa del consumidor y vivienda",
            "Colectivos críticos con políticas de la UE y debates soberanistas/europeístas",
        ],
        "nonprofits_and_influencers": [
            "Fundaciones y ONGs de acción social y transparencia pública en España",
            "Divulgadores de política, economía y sociedad en español",
        ],
        "social_leisure": [
            "Tertulias de actualidad, intercambios culturales y quedadas locales en España",
            "Clubes de senderismo, pádel y juegos de mesa",
        ],
    },
    "FR": {
        "political_and_social_groups": [
            "Mouvements de jeunesse partisans & collectifs citoyens en France",
            "Associations de défense des usagers et débats sur l'UE",
        ],
        "nonprofits_and_influencers": [
            "Associations d'intérêt général et observatoires citoyens en France",
            "Créateurs d'analyse politique et culturelle francophones",
        ],
        "social_leisure": [
            "Cafés-débats, associations culturelles et clubs sportifs locaux",
            "Ateliers collaboratifs et sorties culturelles en France",
        ],
    },
    "DE": {
        "political_and_social_groups": [
            "Jugendorganisationen & Bürgerinitiativen in Deutschland",
            "Vereine für Verbraucherschutz und EU-Debattenkreise",
        ],
        "nonprofits_and_influencers": [
            "Gemeinnützige Stiftungen und zivilgesellschaftliche Initiativen",
            "Politik- und Gesellschafts-Creator im deutschsprachigen Raum",
        ],
        "social_leisure": [
            "Stadtführungen, Diskussionsrunden und Vereinstreffen",
            "Laufgruppen, Brettspielabende und Kultur-Meetups",
        ],
    },
}

CITY_CATALOG: dict[str, dict[str, list[str]]] = {
    "madrid": {
        "political_and_social_groups": [
            "Agrupaciones juveniles y asociaciones vecinales de distrito en Madrid",
            "Foros cívicos y colectivos de participación local en Madrid",
        ],
        "nonprofits_and_influencers": [
            "ONGs y asociaciones locales con actividad presencial en Madrid",
            "Creadores y comunicadores locales de cultura y actualidad en Madrid",
        ],
        "social_leisure": [
            "Quedadas en El Retiro, clubes de lectura y tertulias en Madrid",
            "Grupos de idiomas, cinefórum y juegos de mesa en Madrid",
        ],
    },
    "barcelona": {
        "political_and_social_groups": [
            "Ateneus, colectivos vecinales y grupos de debate cívico en Barcelona",
            "Iniciativas juveniles y asociaciones de defensa de derechos en Barcelona",
        ],
        "nonprofits_and_influencers": [
            "Entidades sin ánimo de lucro y proyectos comunitarios en Barcelona",
            "Creadores locales de cultura urbana, diseño y sociedad en Barcelona",
        ],
        "social_leisure": [
            "Paseos por Ciutadella/Collserola, clubes sociales y talleres en Barcelona",
            "Intercambios culturales, música en vivo y grupos de deporte en Barcelona",
        ],
    },
}

ARCHETYPE_CREATORS_AND_NGOS: dict[str, list[str]] = {
    "Prosistema_Plus": [
        "Institutional & public-policy NGOs + mainstream policy analysts",
        "Structured civic debates & institutional reform communities",
    ],
    "Prosistema_Minus": [
        "Moderate civic & community support NGOs + balanced explanatory creators",
        "Low-friction discussion groups focused on practical everyday issues",
    ],
    "Nihilista": [
        "Detached/skeptical cultural & irony/satire creators + non-partisan aid groups",
        "Low-pressure casual meetups without heavy ideological commitments",
    ],
    "Disruptor": [
        "Anti-establishment, watchdog & alternative/counter-culture creators/groups",
        "High-debate forums challenging conventional orthodoxy",
    ],
    "Anomalo_Indeterminado": [
        "Cross-cutting exploratory creators & generalist civic/social organizations",
        "Open-ended exploratory social circles across multiple viewpoints",
    ],
}


def get_city_entries(city: str | None) -> dict[str, list[str]]:
    if not city:
        return {}
    return CITY_CATALOG.get(city.strip().lower(), {})


def get_country_entries(country_iso2: str | None) -> dict[str, list[str]]:
    if not country_iso2:
        return {}
    return COUNTRY_CATALOG.get(country_iso2.strip().upper(), {})


def get_cluster_entries(eco_cluster: int) -> dict[str, list[str]]:
    return CLUSTER_CATALOG.get(int(eco_cluster), CLUSTER_CATALOG[1])


def get_archetype_entries(archetype_label: str | None) -> list[str]:
    if not archetype_label:
        return ARCHETYPE_CREATORS_AND_NGOS["Anomalo_Indeterminado"]
    return ARCHETYPE_CREATORS_AND_NGOS.get(
        archetype_label,
        ARCHETYPE_CREATORS_AND_NGOS["Anomalo_Indeterminado"],
    )