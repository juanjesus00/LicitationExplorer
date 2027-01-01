from django.contrib.auth import get_user_model
from rest_framework.test import APIClient

from apps.companies.models import Company

User = get_user_model()


def _register(**extra):
    payload = {
        "name": "Ana Pérez",
        "email": "ana@example.com",
        "password": "ClaveSegura2026!",
        "accept_terms": True,
        **extra,
    }
    return APIClient().post("/api/v1/auth/register/", payload, format="json")


def test_register_individual_needs_no_company_name(db):
    res = _register(account_type="individual")
    assert res.status_code == 201, res.data
    assert res.data["account_type"] == "individual"
    company = Company.objects.get(id=res.data["company_id"])
    assert company.account_type == "individual"
    assert company.name == "Ana Pérez"
    assert company.onboarding_completed is True


def test_register_company_requires_company_name(db):
    res = _register(account_type="company")
    assert res.status_code == 400
    assert "company_name" in res.data["error"]["details"]


def test_register_company_saves_prefill_data(db):
    res = _register(
        account_type="company",
        company_name="Pérez Obras S.L.",
        community="Canarias",
        sectors=["obras"],
    )
    assert res.status_code == 201, res.data
    company = Company.objects.get(id=res.data["company_id"])
    assert company.account_type == "company"
    assert company.community == "Canarias"
    assert company.sectors == ["obras"]
    assert company.onboarding_completed is False


def test_company_api_exposes_account_type(db):
    res = _register(account_type="individual")
    client = APIClient()
    client.credentials(HTTP_AUTHORIZATION=f"Bearer {res.data['access']}")
    detail = client.get(f"/api/v1/companies/{res.data['company_id']}/")
    assert detail.status_code == 200
    assert detail.data["account_type"] == "individual"
