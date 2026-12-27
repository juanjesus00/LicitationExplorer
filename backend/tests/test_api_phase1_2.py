import pytest
from django.contrib.auth import get_user_model
from rest_framework.test import APIClient

from apps.companies.models import Company, CompanyMembership, CompanyRole
from apps.territories.models import AutonomousCommunity, Province
from apps.tenders.models import Tender

User = get_user_model()
PASSWORD = "StrongPass2026!"


def make_user(email, company=None, role=CompanyRole.COMPANY_ADMIN):
    user = User.objects.create_user(username=email, email=email, password=PASSWORD, first_name="Test")
    if company is not None:
        CompanyMembership.objects.create(user=user, company=company, role=role, status="active")
    return user


def auth(client, user):
    client.force_authenticate(user=user)
    return client


@pytest.fixture
def company_a(db):
    return Company.objects.create(name="Empresa A")


@pytest.fixture
def company_b(db):
    return Company.objects.create(name="Empresa B")


@pytest.mark.django_db
def test_company_isolation(company_a, company_b):
    user = make_user("a@test.example", company_a)
    client = auth(APIClient(), user)
    ids = [c["id"] for c in client.get("/api/v1/companies/").json()["results"]]
    assert ids == [company_a.id]
    assert client.get(f"/api/v1/companies/{company_b.id}/").status_code == 404


@pytest.mark.django_db
def test_read_only_cannot_save_tender(company_a):
    make_user("ro@test.example", company_a, role=CompanyRole.READ_ONLY)
    user = User.objects.get(username="ro@test.example")
    tender = Tender.objects.first()
    client = auth(APIClient(), user)
    res = client.post(f"/api/v1/tenders/{tender.id}/save/", HTTP_X_COMPANY_ID=str(company_a.id))
    assert res.status_code == 403


@pytest.mark.django_db
def test_foreign_company_header_is_rejected(company_a, company_b):
    user = make_user("a2@test.example", company_a)
    client = auth(APIClient(), user)
    res = client.get("/api/v1/tenders/", HTTP_X_COMPANY_ID=str(company_b.id))
    assert res.status_code == 403


@pytest.mark.django_db
def test_invitation_flow(company_a):
    admin = make_user("admin@test.example", company_a)
    invitee = make_user("guest@test.example")
    client = auth(APIClient(), admin)
    res = client.post(f"/api/v1/companies/{company_a.id}/members/",
                      {"email": "guest@test.example", "role": "technical"}, format="json")
    assert res.status_code == 201
    assert res.json()["status"] == "invited"
    guest = auth(APIClient(), invitee)
    res = guest.post(f"/api/v1/companies/{company_a.id}/invitation/accept/")
    assert res.status_code == 200
    assert res.json()["status"] == "active"


@pytest.mark.django_db
def test_non_admin_cannot_invite(company_a):
    make_user("tech@test.example", company_a, role=CompanyRole.TECHNICAL)
    tech = User.objects.get(username="tech@test.example")
    client = auth(APIClient(), tech)
    res = client.post(f"/api/v1/companies/{company_a.id}/members/",
                      {"email": "x@test.example", "role": "read_only"}, format="json")
    assert res.status_code == 403


@pytest.mark.django_db
def test_password_reset_request_does_not_reveal_email():
    client = APIClient()
    res = client.post("/api/v1/auth/password-reset/", {"email": "nobody@test.example"}, format="json")
    assert res.status_code == 200


@pytest.mark.django_db
def test_province_filter_is_dependent():
    canarias = AutonomousCommunity.objects.get(name="Canarias")
    client = APIClient()
    res = client.get(f"/api/v1/territories/provinces/?community={canarias.id}")
    assert res.status_code == 200
    names = {p["name"] for p in res.json()}
    assert names == {"Las Palmas", "Santa Cruz de Tenerife"}
    res = client.get("/api/v1/territories/provinces/?community=abc")
    assert res.status_code == 400


@pytest.mark.django_db
def test_tender_list_pagination_and_community_filter(company_a):
    user = make_user("list@test.example", company_a)
    client = auth(APIClient(), user)
    res = client.get("/api/v1/tenders/")
    body = res.json()
    assert res.status_code == 200
    assert {"count", "next", "previous", "results"} <= set(body)
    assert len(body["results"]) == 20
    canarias = AutonomousCommunity.objects.get(name="Canarias")
    res = client.get(f"/api/v1/tenders/?community={canarias.id}&page_size=100")
    assert res.status_code == 200
    assert all(t["days_left"] is None or isinstance(t["days_left"], int) for t in res.json()["results"])
    total = res.json()["count"]
    assert 0 < total < Tender.objects.count()


@pytest.mark.django_db
def test_discard_and_pipeline_actions(company_a):
    user = make_user("act@test.example", company_a)
    client = auth(APIClient(), user)
    tender = Tender.objects.first()
    headers = {"HTTP_X_COMPANY_ID": str(company_a.id)}
    res = client.post(f"/api/v1/tenders/{tender.id}/discard/", **headers)
    assert res.json()["pipeline"] == "discarded"
    res = client.get("/api/v1/tenders/?discarded=true", **headers)
    assert res.json()["count"] == 1
    res = client.get("/api/v1/tenders/?exclude_discarded=true", **headers)
    assert res.json()["count"] == Tender.objects.count() - 1
    res = client.patch(f"/api/v1/tenders/{tender.id}/pipeline/",
                       {"pipeline": "studying", "notes": "revisar"}, format="json", **headers)
    assert res.status_code == 200
    assert res.json()["pipeline"] == "studying"
