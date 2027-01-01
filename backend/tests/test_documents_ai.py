import pytest
from django.contrib.auth import get_user_model
from django.core.files.uploadedfile import SimpleUploadedFile
from rest_framework.test import APIClient

from apps.companies.models import Company, CompanyMembership
from apps.companies.ai import company_context


@pytest.fixture
def ctx(db):
    u = get_user_model().objects.create_user(username="doc@x.es", email="doc@x.es", password="Password12345!")
    c = Company.objects.create(name="Docs AI")
    CompanyMembership.objects.create(user=u, company=c, role="company_admin", status="active")
    cl = APIClient()
    cl.force_authenticate(u)
    return cl, c


def test_upload_reviews_document_and_uses_it_as_context(ctx):
    cl, c = ctx
    f = SimpleUploadedFile("certificado.md", b"Certificado ISO 9001 vigente de la empresa para gestion de calidad.",
                           content_type="text/markdown")
    res = cl.post(f"/api/v1/companies/{c.id}/documents/", {"name": "ISO 9001", "file": f, "doc_type": "certificate"},
                  format="multipart")
    assert res.status_code == 201, res.content
    body = res.json()
    assert body["ai_review"]["valid"] is True
    assert body["ai_review"]["provider"] == "mock"
    assert body["ai_reviewed_at"]
    # El contexto de la empresa incluye el documento.
    assert "ISO 9001" in company_context(c)
    assert "gestion de calidad" in company_context(c)


def test_document_too_short_is_not_valid(ctx):
    cl, c = ctx
    f = SimpleUploadedFile("nota.txt", b"hola", content_type="text/plain")
    res = cl.post(f"/api/v1/companies/{c.id}/documents/", {"name": "Nota", "file": f, "doc_type": "corporate"},
                  format="multipart")
    assert res.status_code == 201, res.content
    assert res.json()["ai_review"]["valid"] is False


def test_review_endpoint_and_expired_document(ctx):
    cl, c = ctx
    f = SimpleUploadedFile("pliego.txt", ("Texto tecnico suficiente para revisar el documento. " * 4).encode(),
                           content_type="text/plain")
    res = cl.post(f"/api/v1/companies/{c.id}/documents/", {"name": "Pliego", "file": f, "doc_type": "datasheet",
                                                          "valid_until": "2020-01-01"}, format="multipart")
    assert res.status_code == 201, res.content
    doc_id = res.json()["id"]
    assert res.json()["ai_review"]["valid"] is False
    again = cl.post(f"/api/v1/companies/{c.id}/documents/{doc_id}/review/")
    assert again.status_code == 200
    assert "vigencia" in again.json()["ai_review"]["reason"]


def test_submission_uses_ai_json(ctx, monkeypatch):
    from datetime import timedelta
    from django.utils import timezone
    from apps.tenders.models import Tender
    from apps.territories.models import ContractingAuthority

    cl, c = ctx
    c.ai_config = {"provider": "openai", "api_key": "k", "model": "m"}
    c.save(update_fields=["ai_config"])
    authority = ContractingAuthority.objects.first() or ContractingAuthority.objects.create(name="Autoridad")
    tender = Tender.objects.create(source="manual", external_id="T-SUB", file_number="S/1", title="Limpieza",
                                   authority=authority, status="open",
                                   submission_deadline=timezone.now() + timedelta(days=20))
    hdr = {"HTTP_X_COMPANY_ID": str(c.id)}
    a = cl.post("/api/v1/analyses/", {"tender": tender.id}, format="json", **hdr).json()
    f = SimpleUploadedFile("ppt.md", b"El PPT exige limpieza diaria de oficinas.", content_type="text/markdown")
    assert cl.post(f"/api/v1/analyses/{a['id']}/ppt/", {"file": f}, format="multipart").status_code == 200

    captured = {}

    def fake_generate(system, user, company=None, max_tokens=900):
        captured["prompt"] = user
        return ('{"checklist": ["Presentar declaración responsable", "Aportar seguro"], '
                '"documents": [{"title": "Carta", "content": "Estimado órgano de contratación."}]}', "openai")

    monkeypatch.setattr("apps.companies.ai.generate", fake_generate)
    res = cl.post(f"/api/v1/analyses/{a['id']}/submission/generate/", **hdr)
    assert res.status_code == 200, res.content
    body = res.json()
    assert body["provider"] == "openai"
    assert body["checklist"] == ["Presentar declaración responsable", "Aportar seguro"]
    assert body["documents"][0]["title"] == "Carta"
    assert "limpieza diaria" in captured["prompt"]
    # Guardar cambios hechos por el usuario.
    saved = cl.patch(f"/api/v1/analyses/{a['id']}/submission/",
                     {"checklist": ["Solo una"], "documents": [{"title": "Carta", "content": "Texto editado"}]},
                     format="json", **hdr)
    assert saved.json()["documents"][0]["content"] == "Texto editado"
    # Exportaciones.
    assert cl.get(f"/api/v1/analyses/{a['id']}/submission/export.docx/", **hdr).status_code == 200
    assert cl.get(f"/api/v1/analyses/{a['id']}/submission/export.pdf/", **hdr).status_code == 200


def test_submission_local_draft_without_ai(ctx):
    from datetime import timedelta
    from django.utils import timezone
    from apps.tenders.models import Tender
    from apps.territories.models import ContractingAuthority

    cl, c = ctx
    authority = ContractingAuthority.objects.first() or ContractingAuthority.objects.create(name="Autoridad")
    tender = Tender.objects.create(source="manual", external_id="T-LOC", file_number="L/1", title="Limpieza local",
                                   authority=authority, status="open",
                                   submission_deadline=timezone.now() + timedelta(days=20))
    hdr = {"HTTP_X_COMPANY_ID": str(c.id)}
    a = cl.post("/api/v1/analyses/", {"tender": tender.id}, format="json", **hdr).json()
    res = cl.post(f"/api/v1/analyses/{a['id']}/submission/generate/", **hdr)
    assert res.status_code == 200, res.content
    body = res.json()
    assert body["provider"] == "mock"
    assert body["checklist"] and body["documents"]
