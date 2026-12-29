from django.utils import timezone

from apps.companies.models import Company
from apps.tenders.models import CompanyTenderState, Source, Tender

from .models import TenderMatch
from .scoring import CompanyProfile, TenderFacts, compute_fit

# Licitaciones que entran en el radar: abiertas o próximas a cerrar.
RADAR_STATUSES = [Tender.Status.OPEN, Tender.Status.CLOSING]

# Solo licitaciones reales. Los datos demo (source=seed) no entran en el radar ni en las listas.
REAL_SOURCES = [s for s in Source.values if s != Source.SEED]

# Ajuste por feedback (spec 9.5). Es visible y reversible: se muestra en el desglose.
FEEDBACK_ADJUST = {
    CompanyTenderState.Feedback.RELEVANT: 5,
    CompanyTenderState.Feedback.NOT_RELEVANT: -10,
    CompanyTenderState.Feedback.NOT_INTERESTED: -20,
}


def company_profile(company: Company) -> CompanyProfile:
    # El perfil guarda texto libre ("Canarias, Madrid") y a veces cadenas sueltas.
    # El motor solo entiende {scope, value, priority}; lo demás se ignora.
    territories = [t for t in (company.territories or []) if isinstance(t, dict)]
    return CompanyProfile(
        sectors=company.sectors,
        services=company.services,
        products=company.products,
        positive_keywords=company.positive_keywords,
        negative_keywords=company.negative_keywords,
        cpv_codes=company.cpv_codes,
        territories=territories,
        excluded_authorities=company.excluded_authorities,
        budget_min=company.budget_min,
        budget_max=company.budget_max,
        certifications=company.certifications,
        preferred_contract_types=company.preferred_contract_types,
        min_days_to_prepare=company.min_days_to_prepare,
        weights=company.weights,
        priority_authority_ids={t["value"] for t in territories if t.get("scope") == "authority"},
    )


def tender_facts(tender: Tender, now) -> TenderFacts:
    return TenderFacts(
        title=tender.title,
        description=tender.description,
        cpv_codes=[c for c in [tender.cpv_main, *tender.cpv_secondary] if c],
        contract_type=tender.contract_type,
        budget=tender.budget_without_tax,
        submission_deadline=tender.submission_deadline,
        now=now,
        community_id=tender.community_id,
        province_id=tender.province_id,
        island_id=tender.island_id,
        municipality_id=tender.municipality_id,
        authority_id=tender.authority_id,
        authority_name=tender.authority.name,
        requirements=[r.text for r in tender.requirements.all()],
        criteria_weights={c.name.lower(): float(c.max_points) for c in tender.criteria.all()},
    )


def recalculate(company: Company) -> int:
    """Recalcula el encaje de la empresa con las licitaciones del radar. Devuelve cuántas guardó."""
    now = timezone.now()
    profile = company_profile(company)
    feedback = dict(CompanyTenderState.objects.filter(company=company).values_list("tender_id", "feedback"))
    count = 0
    for tender in Tender.objects.filter(status__in=RADAR_STATUSES, source__in=REAL_SOURCES).select_related("authority"):
        result = compute_fit(tender_facts(tender, now), profile)
        total = result.total
        fb = feedback.get(tender.id)
        if fb in FEEDBACK_ADJUST:
            total = max(0, min(100, total + FEEDBACK_ADJUST[fb]))
            result.penalties.append(f"Ajuste por tu valoración ({fb}): {FEEDBACK_ADJUST[fb]:+d}.")
        TenderMatch.objects.update_or_create(
            company=company,
            tender=tender,
            defaults={
                "total": total,
                "subscores": result.subscores,
                "reasons": result.reasons,
                "risks": result.risks,
                "uncertain": result.uncertain,
                "penalties": result.penalties,
                "algorithm_version": result.algorithm_version,
            },
        )
        count += 1
    TenderMatch.objects.filter(company=company).exclude(
        tender__status__in=RADAR_STATUSES, tender__source__in=REAL_SOURCES).delete()
    Company.objects.filter(id=company.id).update(radar_needs_update=False)
    return count
