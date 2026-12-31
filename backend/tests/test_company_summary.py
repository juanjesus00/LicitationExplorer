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


def test_upload_markdown_summary_saves_context_in_company(db):
    from django.core.files.uploadedfile import SimpleUploadedFile
    u = get_user_model().objects.create_user(username="m@x.es", email="m@x.es", password="Password12345!")
    c = Company.objects.create(name="Verde")
    CompanyMembership.objects.create(user=u, company=c, role="company_admin", status="active")
    content = "# Empresa\nSomos una empresa de jardinería y riego en Canarias. CPV 77310000.".encode()
    f = SimpleUploadedFile("empresa.md", content, content_type="text/markdown")
    cl = APIClient(); cl.force_authenticate(u)
    res = cl.post(f"/api/v1/companies/{c.id}/profile-summary/", {"file": f}, format="multipart")
    assert res.status_code == 200, res.content
    body = res.json()
    assert body["saved"] is True
    assert "77310000" in body["cpv_codes"]
    c.refresh_from_db()
    assert "jardinería" in c.profile_summary.lower() or "jardineria" in c.profile_summary.lower()
    assert "jardineria" in c.sectors
    assert "77310000" in c.cpv_codes


def test_company_document_accepts_markdown(db):
    from django.core.files.uploadedfile import SimpleUploadedFile
    u = get_user_model().objects.create_user(username="d@x.es", email="d@x.es", password="Password12345!")
    c = Company.objects.create(name="Docs")
    CompanyMembership.objects.create(user=u, company=c, role="company_admin", status="active")
    f = SimpleUploadedFile("info.md", b"Servicios de limpieza", content_type="text/markdown")
    cl = APIClient(); cl.force_authenticate(u)
    res = cl.post(f"/api/v1/companies/{c.id}/documents/", {"name": "Info", "file": f, "doc_type": "corporate"}, format="multipart")
    assert res.status_code == 201, res.content
    assert res.json()["extraction_status"] == "done"
