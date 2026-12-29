from datetime import datetime, timedelta, timezone as dt_timezone
from decimal import Decimal

import pytest
from django.utils import timezone
from rest_framework.test import APIClient

from apps.alerts.models import Alert, AlertDelivery, Notification
from apps.companies.models import Company, CompanyMembership, CompanyRole
from apps.ingestion.services import import_rows
from apps.matching.models import TenderMatch
from apps.matching.scoring import CompanyProfile, TenderFacts, compute_fit
from apps.matching.services import recalculate
from apps.tenders.models import Tender
from django.contrib.auth import get_user_model

User = get_user_model()
NOW = datetime(2026, 12, 1, 10, 0, tzinfo=dt_timezone.utc)


def facts(**kw):
    base = dict(title="Riego y zonas verdes", description="", cpv_codes=["90730000-0"],
                contract_type="services", budget=Decimal("100000"),
                submission_deadline=NOW + timedelta(days=30), now=NOW,
                authority_id=1, community_id=1, province_id=1, island_id=None, municipality_id=None)
    base.update(kw)
    return TenderFacts(**base)


def profile(**kw):
    base = dict(cpv_codes=["90730000-0"], positive_keywords=["riego"],
                territories=[{"scope": "community", "value": 1, "priority": 1}],
                budget_min=Decimal("50000"), budget_max=Decimal("200000"))
    base.update(kw)
    return CompanyProfile(**base)


def test_fit_is_explained_and_versioned():
    res = compute_fit(facts(), profile())
    assert 0 <= res.total <= 100
    assert res.algorithm_version == "1.0"
    assert res.subscores["sector"] >= 60
    assert res.subscores["budget"] == 100
    assert any("CPV" in r for r in res.reasons)


def test_missing_data_is_uncertain_not_assumed():
    res = compute_fit(facts(budget=None), profile())
    assert res.subscores["budget"] is None
    assert "Presupuesto" in " ".join(res.uncertain)


def test_out_of_territory_is_penalized():
    inside = compute_fit(facts(community_id=1), profile())
    outside = compute_fit(facts(community_id=9), profile())
    assert outside.total < inside.total
    assert outside.penalties


def test_excluded_authority_scores_zero():
    res = compute_fit(facts(authority_id=7), profile(excluded_authorities=[7]))
    assert res.total == 0


def test_short_deadline_is_risk():
    res = compute_fit(facts(submission_deadline=NOW + timedelta(days=2)), profile())
    assert res.subscores["deadline"] == 20
    assert any("Plazo" in r for r in res.risks)


@pytest.fixture
def company_with_user(db):
    company = Company.objects.get(name="VerdeTech Canarias S.L.")
    user = User.objects.get(username="admin@verdetech.example")
    return company, user


@pytest.mark.django_db
def test_recalculate_stores_matches_for_open_tenders(company_with_user):
    company, _ = company_with_user
    count = recalculate(company)
    assert count > 0
    assert TenderMatch.objects.filter(company=company).count() == count
    assert not Company.objects.get(pk=company.pk).radar_needs_update


@pytest.mark.django_db
def test_recalculate_accepts_plain_text_territories(company_with_user):
    company, _ = company_with_user
    company.territories = ["Canarias, Las Palmas", {"scope": "community", "value": 1, "priority": 1}]
    company.save()
    assert recalculate(company) > 0


@pytest.mark.django_db
def test_recommendations_endpoint_and_company_isolation(company_with_user):
    company, user = company_with_user
    recalculate(company)
    client = APIClient()
    client.force_authenticate(user)
    res = client.get(f"/api/v1/companies/{company.id}/recommendations/")
    assert res.status_code == 200
    body = res.json()
    assert body["count"] > 0
    first = body["results"][0]
    assert "subscores" in first and "reasons" in first
    other = Company.objects.create(name="Otra empresa")
    assert client.get(f"/api/v1/companies/{other.id}/recommendations/").status_code == 404


@pytest.mark.django_db
def test_alert_preview_and_run_notifies_members(company_with_user):
    company, user = company_with_user
    recalculate(company)
    alert = Alert.objects.create(company=company, name="Riego", min_fit=1, created_by=user)
    client = APIClient()
    client.force_authenticate(user)
    res = client.post(f"/api/v1/alerts/{alert.id}/preview/")
    assert res.status_code == 200
    assert res.json()["count"] > 0
    from apps.alerts.services import run
    sent = run(alert)
    assert sent > 0
    assert AlertDelivery.objects.filter(alert=alert).exists()
    assert Notification.objects.filter(user=user, company=company).exists()


@pytest.mark.django_db
def test_alert_pause_resume(company_with_user):
    company, user = company_with_user
    alert = Alert.objects.create(company=company, name="Pausa", created_by=user)
    client = APIClient()
    client.force_authenticate(user)
    assert client.post(f"/api/v1/alerts/{alert.id}/pause/").json()["is_active"] is False
    assert client.post(f"/api/v1/alerts/{alert.id}/resume/").json()["is_active"] is True


@pytest.mark.django_db
def test_read_only_member_cannot_create_alert(company_with_user):
    company, _ = company_with_user
    ro = User.objects.create_user(username="ro@verdetech.example", password="x")
    CompanyMembership.objects.create(user=ro, company=company, role=CompanyRole.READ_ONLY, status="active")
    client = APIClient()
    client.force_authenticate(ro)
    res = client.post(f"/api/v1/alerts/?company={company.id}",
                      {"name": "x", "min_fit": 50}, format="json")
    assert res.status_code == 403


CSV_HEADER = "external_id,file_number,title,authority_name,status,submission_deadline,budget_without_tax,cpv_main\n"


@pytest.mark.django_db
def test_csv_import_creates_updates_and_skips_unchanged():
    from apps.territories.models import ContractingAuthority
    authority = ContractingAuthority.objects.first()
    deadline = (timezone.now() + timedelta(days=20)).isoformat()
    row = f"IMP-1,EXP/1,Servicio de prueba,{authority.name},open,{deadline},5000,90730000-0\n"
    from apps.ingestion.services import parse_csv
    first = import_rows(parse_csv(CSV_HEADER + row))
    assert first["created"] == 1
    second = import_rows(parse_csv(CSV_HEADER + row))
    assert second["unchanged"] == 1
    changed = row.replace("5000", "7000")
    third = import_rows(parse_csv(CSV_HEADER + changed))
    assert third["updated"] == 1
    t = Tender.objects.get(external_id="IMP-1")
    assert t.budget_without_tax == Decimal("7000")
    assert Tender.objects.filter(external_id="IMP-1").count() == 1


@pytest.mark.django_db
def test_csv_import_reports_row_errors():
    from apps.ingestion.services import parse_csv
    bad = CSV_HEADER + "IMP-9,EXP/9,Sin estado,Ayuntamiento de Telde,bogus,fecha,,\n"
    summary = import_rows(parse_csv(bad))
    assert summary["created"] == 0
    assert len(summary["errors"]) == 1


@pytest.mark.django_db
def test_import_endpoint_requires_superuser(company_with_user):
    _, user = company_with_user
    client = APIClient()
    client.force_authenticate(user)
    res = client.get("/api/v1/admin/ingestion/runs/")
    assert res.status_code == 403
