"""Motor de encaje explicable (spec 9). Funciones puras: sin acceso a la base de datos.

Cada subpuntuación va de 0 a 100. Si falta el dato, la subpuntuación es None
y se marca como incertidumbre; nunca se asume cumplimiento.
"""

from dataclasses import dataclass, field
from datetime import datetime
from decimal import Decimal

ALGORITHM_VERSION = "1.0"

DEFAULT_WEIGHTS = {
    "sector": 25,
    "territory": 15,
    "budget": 10,
    "capacity": 10,
    "deadline": 10,
    "contract": 5,
    "criteria": 5,
    "experience": 10,
    "competition": 5,
    "risk": 5,
}

SUBSCORE_LABELS = {
    "sector": "Sector y actividad",
    "territory": "Territorio",
    "budget": "Presupuesto",
    "capacity": "Capacidad y solvencia",
    "deadline": "Plazo",
    "contract": "Tipo de contrato",
    "criteria": "Criterios de adjudicación",
    "experience": "Experiencia",
    "competition": "Competencia histórica",
    "risk": "Riesgo",
}

MIN_DAYS_TO_PREPARE_DEFAULT = 7


@dataclass
class TenderFacts:
    """Datos de la licitación que usa el motor. Se rellena desde el modelo Tender."""
    title: str = ""
    description: str = ""
    cpv_codes: list = field(default_factory=list)
    contract_type: str = ""
    budget: Decimal | None = None
    submission_deadline: datetime | None = None
    now: datetime | None = None
    community_id: int | None = None
    province_id: int | None = None
    island_id: int | None = None
    municipality_id: int | None = None
    authority_id: int | None = None
    authority_name: str = ""
    requirements: list = field(default_factory=list)  # textos de requisitos del pliego
    criteria_weights: dict = field(default_factory=dict)  # {"tecnico": 60, "precio": 40}
    previous_authority_ids: set = field(default_factory=set)  # órganos con contratos previos de la empresa


@dataclass
class CompanyProfile:
    """Perfil de empresa que usa el motor. Se rellena desde el modelo Company."""
    sectors: list = field(default_factory=list)
    services: list = field(default_factory=list)
    products: list = field(default_factory=list)
    positive_keywords: list = field(default_factory=list)
    negative_keywords: list = field(default_factory=list)
    cpv_codes: list = field(default_factory=list)
    territories: list = field(default_factory=list)  # [{"scope": "island", "value": 3, "priority": 1}, ...]
    excluded_authorities: list = field(default_factory=list)
    budget_min: Decimal | None = None
    budget_max: Decimal | None = None
    certifications: list = field(default_factory=list)
    preferred_contract_types: list = field(default_factory=list)
    min_days_to_prepare: int = MIN_DAYS_TO_PREPARE_DEFAULT
    weights: dict = field(default_factory=dict)
    priority_authority_ids: set = field(default_factory=set)
    experience_authority_ids: set = field(default_factory=set)


@dataclass
class ScoreResult:
    total: int
    subscores: dict
    reasons: list
    risks: list
    uncertain: list
    penalties: list
    algorithm_version: str = ALGORITHM_VERSION


def _clamp(value):
    return max(0, min(100, round(value)))


def _keyword_hits(text, words):
    lowered = text.lower()
    return [w for w in words if w and w.lower() in lowered]


def score_sector(tender, profile):
    words = list(profile.positive_keywords) + list(profile.services) + list(profile.products) + list(profile.sectors)
    cpv_match = set(tender.cpv_codes) & set(profile.cpv_codes)
    cpv_prefix = {c[:2] for c in tender.cpv_codes} & {c[:2] for c in profile.cpv_codes}
    hits = _keyword_hits(f"{tender.title} {tender.description}", words)
    if not profile.cpv_codes and not words:
        return None, []
    score = 0
    if cpv_match:
        score += 60
    elif cpv_prefix:
        score += 30
    score += min(40, len(hits) * 15)
    reasons = []
    if cpv_match:
        reasons.append(f"CPV coincide: {', '.join(sorted(cpv_match))}.")
    if hits:
        reasons.append(f"Coincide con: {', '.join(hits[:4])}.")
    return _clamp(score), reasons


def _territory_matches(tender, profile):
    matches = []
    for t in profile.territories:
        scope, value = t.get("scope"), t.get("value")
        priority = t.get("priority", 1)
        if scope == "community" and value == tender.community_id:
            matches.append(("community", priority))
        elif scope == "province" and value == tender.province_id:
            matches.append(("province", priority))
        elif scope == "island" and value == tender.island_id:
            matches.append(("island", priority))
        elif scope == "municipality" and value == tender.municipality_id:
            matches.append(("municipality", priority))
    return matches


def score_territory(tender, profile):
    if not profile.territories:
        return None, []
    matches = _territory_matches(tender, profile)
    if not matches:
        return 0, ["Fuera de los territorios de tu empresa."]
    best = max(priority for _, priority in matches)
    base = {"municipality": 100, "island": 90, "province": 75, "community": 60}
    scope = max((s for s, _ in matches), key=lambda s: base[s])
    score = base[scope] + (10 if best >= 2 else 0)
    reasons = [f"Territorio en tu zona ({scope})."]
    if tender.authority_id in profile.priority_authority_ids:
        score += 10
        reasons.append("Órgano prioritario en tu territorio.")
    return _clamp(score), reasons


def score_budget(tender, profile):
    if tender.budget is None:
        return None, ["Presupuesto no consta."]
    if profile.budget_min is None and profile.budget_max is None:
        return None, []
    lo = profile.budget_min or Decimal("0")
    hi = profile.budget_max or Decimal("1e15")
    if lo <= tender.budget <= hi:
        return 100, ["Presupuesto dentro de tu rango objetivo."]
    if tender.budget < lo:
        ratio = float(tender.budget / lo) if lo else 0
        return _clamp(ratio * 60), ["Presupuesto por debajo de tu rango."]
    ratio = float(hi / tender.budget)
    return _clamp(ratio * 60), ["Presupuesto por encima de tu rango."]


def score_capacity(tender, profile):
    if not tender.requirements:
        return None, []
    have = {c.lower() for c in profile.certifications}
    missing = []
    for req in tender.requirements:
        text = req.lower()
        if any(word in text for word in ("certificad", "iso")) and not any(c in text for c in have):
            missing.append(req)
    if not missing:
        return 100, ["Cumples los requisitos de certificación que conocemos."]
    score = max(0, 100 - 30 * len(missing))
    return _clamp(score), [f"Requisito sin confirmar: {m}" for m in missing[:3]]


def score_deadline(tender, profile):
    if tender.submission_deadline is None or tender.now is None:
        return None, ["Fecha límite no consta."]
    days = (tender.submission_deadline - tender.now).days
    if days < 0:
        return 0, ["Plazo ya cerrado."]
    if days < profile.min_days_to_prepare:
        return 20, [f"Quedan {days} días. Menos de tu mínimo de {profile.min_days_to_prepare}."]
    score = min(100, 50 + days * 2)
    return _clamp(score), [f"Quedan {days} días para presentar."]


def score_contract(tender, profile):
    if not profile.preferred_contract_types:
        return None, []
    if tender.contract_type in profile.preferred_contract_types:
        return 100, ["Tipo de contrato preferido."]
    return 30, ["Tipo de contrato fuera de tus preferencias."]


def score_criteria(tender, profile):
    points = tender.criteria_weights
    if not points:
        return None, []
    total = sum(points.values())
    technical = sum(v for k, v in points.items() if "técnic" in k or "tecnic" in k)
    if total <= 0:
        return None, []
    share = round(100 * technical / total)
    if share >= 50:
        return 100, [f"Peso técnico alto ({share}%)."]
    return _clamp(50 + share), [f"Peso técnico {share}%: pesa más el precio."]


def score_experience(tender, profile):
    if not profile.experience_authority_ids:
        return None, []
    if tender.authority_id in profile.experience_authority_ids:
        return 100, ["Ya has trabajado para este órgano."]
    return 40, []


def score_competition(tender, profile):
    return None, []


def score_risk(tender, profile):
    """Riesgo: 100 = sin riesgo. Penaliza plazo corto, presupuesto desproporcionado y requisitos sin confirmar."""
    risks = []
    score = 100
    if tender.submission_deadline and tender.now:
        days = (tender.submission_deadline - tender.now).days
        if 0 <= days < profile.min_days_to_prepare:
            score -= 40
            risks.append("Plazo corto para preparar la oferta.")
    if tender.budget is not None and profile.budget_max and tender.budget > profile.budget_max * 3:
        score -= 30
        risks.append("Presupuesto muy superior a tu capacidad.")
    if tender.requirements and not profile.certifications:
        score -= 20
        risks.append("El pliego tiene requisitos que no constan en tu perfil.")
    return _clamp(score), risks


SCORERS = {
    "sector": score_sector,
    "territory": score_territory,
    "budget": score_budget,
    "capacity": score_capacity,
    "deadline": score_deadline,
    "contract": score_contract,
    "criteria": score_criteria,
    "experience": score_experience,
    "competition": score_competition,
    "risk": score_risk,
}


def compute_fit(tender, profile):
    """Devuelve ScoreResult con total, subpuntuaciones, motivos y penalizaciones."""
    subscores, reasons, risks, uncertain = {}, [], [], []
    for key, fn in SCORERS.items():
        if key == "risk":
            value, extra = fn(tender, profile)
            risks.extend(extra)
        else:
            value, extra = fn(tender, profile)
            reasons.extend(extra)
        subscores[key] = value
        if value is None:
            uncertain.append(SUBSCORE_LABELS[key])

    weights = {**DEFAULT_WEIGHTS, **{k: v for k, v in profile.weights.items() if k in DEFAULT_WEIGHTS}}
    used = {k: w for k, w in weights.items() if subscores.get(k) is not None}
    weight_sum = sum(used.values())
    base = sum(subscores[k] * w for k, w in used.items()) / weight_sum if weight_sum else 0

    penalties = []
    text = f"{tender.title} {tender.description}"
    if profile.negative_keywords:
        neg = _keyword_hits(text, profile.negative_keywords)
        if neg:
            base -= 15 * len(neg)
            penalties.append(f"Palabra negativa: {', '.join(neg[:3])} (-{15 * len(neg)}).")
    if tender.authority_id in profile.excluded_authorities:
        base = 0
        penalties.append("Órgano excluido por tu empresa.")
    if profile.territories and not _territory_matches(tender, profile):
        base -= 20
        penalties.append("Fuera de tu territorio (-20).")

    return ScoreResult(
        total=_clamp(base),
        subscores=subscores,
        reasons=reasons,
        risks=risks,
        uncertain=uncertain,
        penalties=penalties,
    )
