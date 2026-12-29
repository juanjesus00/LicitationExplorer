import io, docx
from rest_framework.test import APIClient
from django.contrib.auth import get_user_model
from apps.companies.models import Company, CompanyMembership
from apps.companies.summary import analyze

def test_analyze_finds_sector_and_cpv():
    r = analyze("Somos una empresa de limpieza y software. CPV 90911200-8 y 72000000-5.")
    assert "limpieza" in r["sectors"] and "informatica" in r["sectors"]
    assert "90911200" in r["cpv_codes"] and "72000000" in r["cpv_codes"]

def test_upload_summary_docx_returns_proposal(db):
    u = get_user_model().objects.create_user(username="a@x.es", email="a@x.es", password="Password12345!")
    c = Company.objects.create(name="Acme")
    CompanyMembership.objects.create(user=u, company=c, role="company_admin", status="active")
    d = docx.Document(); d.add_paragraph("Servicios de limpieza de oficinas.")
    buf = io.BytesIO(); d.save(buf); buf.seek(0); buf.name = "r.docx"
    cl = APIClient(); cl.force_authenticate(u)
    res = cl.post(f"/api/v1/companies/{c.id}/profile-summary/", {"file": buf}, format="multipart")
    assert res.status_code == 200, res.content
    assert "limpieza" in res.json()["sectors"]
