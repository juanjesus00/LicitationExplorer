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
    # El JSON sintetizado por la IA queda guardado en la empresa.
    assert c.ai_profile["source"] == "empresa.md"
    assert "77310000" in c.ai_profile["cpv_codes"]
    assert c.ai_profile["positive_keywords"]


def test_company_patch_with_empty_fields_saves_changes(db):
    u = get_user_model().objects.create_user(username="p@x.es", email="p@x.es", password="Password12345!")
    c = Company.objects.create(name="Antes")
    CompanyMembership.objects.create(user=u, company=c, role="company_admin", status="active")
    cl = APIClient(); cl.force_authenticate(u)
    res = cl.patch(f"/api/v1/companies/{c.id}/", {
        "name": "Despues", "legal_name": "", "website": "", "description": "Nueva",
        "sectors": ["limpieza"], "cpv_codes": [], "budget_min": "100.50", "budget_max": None,
        "founded_year": None, "employees": None, "max_travel_km": None,
        "alert_frequency": "daily", "min_days_to_prepare": "7",
    }, format="json")
    assert res.status_code == 200, res.content
    c.refresh_from_db()
    assert c.name == "Despues" and c.description == "Nueva"
    assert c.sectors == ["limpieza"] and c.cpv_codes == []


def test_ai_config_saves_own_provider_and_hides_key(db):
    u = get_user_model().objects.create_user(username="ai@x.es", email="ai@x.es", password="Password12345!")
    c = Company.objects.create(name="IA")
    CompanyMembership.objects.create(user=u, company=c, role="company_admin", status="active")
    cl = APIClient(); cl.force_authenticate(u)
    res = cl.put(f"/api/v1/companies/{c.id}/ai-config/", {
        "provider": "openai", "base_url": "https://ia.cliente.es/v1", "model": "modelo-x", "api_key": "secreta",
    }, format="json")
    assert res.status_code == 200, res.content
    assert res.json()["has_api_key"] is True
    assert "secreta" not in res.content.decode()
    c.refresh_from_db()
    assert c.ai_config["provider"] == "openai" and c.ai_config["model"] == "modelo-x"
    res = cl.get(f"/api/v1/companies/{c.id}/ai-config/")
    assert res.json()["has_api_key"] is True
    assert "mcp_url" in res.json()


def test_ai_config_accepts_google_and_anthropic(db):
    u = get_user_model().objects.create_user(username="ga@x.es", email="ga@x.es", password="Password12345!")
    c = Company.objects.create(name="GA")
    CompanyMembership.objects.create(user=u, company=c, role="company_admin", status="active")
    cl = APIClient(); cl.force_authenticate(u)
    for provider in ("google", "anthropic"):
        res = cl.put(f"/api/v1/companies/{c.id}/ai-config/", {
            "provider": provider, "model": "m", "api_key": "k",
        }, format="json")
        assert res.status_code == 200, res.content
        c.refresh_from_db()
        assert c.ai_config["provider"] == provider
    res = cl.get(f"/api/v1/companies/{c.id}/ai-config/")
    assert "generativelanguage.googleapis.com" in res.json()["default_base_urls"]["google"]
    assert "api.anthropic.com" in res.json()["default_base_urls"]["anthropic"]


def test_chat_google_and_anthropic_payloads(monkeypatch):
    from apps.companies import ai
    calls = []

    def fake_post(url, payload, headers):
        calls.append((url, payload, headers))
        if "generativelanguage" in url:
            return {"candidates": [{"content": {"parts": [{"text": "hola-google"}]}}]}
        return {"content": [{"type": "text", "text": "hola-anthropic"}]}

    monkeypatch.setattr(ai, "_post_json", fake_post)
    c = Company(name="T", ai_config={"provider": "google", "api_key": "gk", "model": "gemini-2.0-flash"})
    cfg = ai.resolve_config(c)
    assert cfg["enabled"] and cfg["base_url"] == "https://generativelanguage.googleapis.com/v1beta"
    assert ai.generate("sys", "user", c)[0] == "hola-google"
    assert calls[0][2]["x-goog-api-key"] == "gk"
    assert calls[0][0].endswith("/models/gemini-2.0-flash:generateContent")

    c.ai_config = {"provider": "anthropic", "api_key": "ak", "model": "claude-3-5-sonnet-latest"}
    assert ai.generate("sys", "user", c)[0] == "hola-anthropic"
    assert calls[1][2]["x-api-key"] == "ak"
    assert calls[1][2]["anthropic-version"]
    assert calls[1][0].endswith("/v1/messages")
    assert calls[1][1]["system"] == "sys"


def test_mcp_exposes_company_profile_and_recommendations(db):
    u = get_user_model().objects.create_user(username="mcp@x.es", email="mcp@x.es", password="Password12345!")
    c = Company.objects.create(name="MCP", ai_profile={"positive_keywords": ["riego"]})
    CompanyMembership.objects.create(user=u, company=c, role="company_admin", status="active")
    cl = APIClient(); cl.force_authenticate(u); cl.credentials(HTTP_X_COMPANY_ID=str(c.id))
    init = cl.post("/api/v1/mcp/", {"jsonrpc": "2.0", "id": 1, "method": "initialize"}, format="json")
    assert init.status_code == 200 and init.json()["result"]["serverInfo"]["name"] == "licitaradar"
    tools = cl.post("/api/v1/mcp/", {"jsonrpc": "2.0", "id": 2, "method": "tools/list"}, format="json")
    names = [t["name"] for t in tools.json()["result"]["tools"]]
    assert "get_company_profile" in names and "list_recommended_tenders" in names
    call = cl.post("/api/v1/mcp/", {"jsonrpc": "2.0", "id": 3, "method": "tools/call",
                                      "params": {"name": "get_company_profile", "arguments": {}}}, format="json")
    assert call.status_code == 200
    text = call.json()["result"]["content"][0]["text"]
    assert "riego" in text


def test_analysis_checks_ai_and_asks_for_ppt_when_missing(db, monkeypatch):
    from datetime import timedelta
    from django.utils import timezone
    from django.core.files.uploadedfile import SimpleUploadedFile
    from apps.tenders.models import Tender
    from apps.territories.models import ContractingAuthority
    from apps.companies import ai

    u = get_user_model().objects.create_user(username="an@x.es", email="an@x.es", password="Password12345!")
    c = Company.objects.create(name="Analisis")
    CompanyMembership.objects.create(user=u, company=c, role="company_admin", status="active")
    authority = ContractingAuthority.objects.first() or ContractingAuthority.objects.create(name="Autoridad PPT")
    tender = Tender.objects.create(
        source="manual", external_id="T-PPT", file_number="T/1", title="Licitación PPT",
        authority=authority, status="open",
        submission_deadline=timezone.now() + timedelta(days=20),
    )
    cl = APIClient(); cl.force_authenticate(u); cl.credentials(HTTP_X_COMPANY_ID=str(c.id))

    # IA no activa: no pide PPT y avisa de demo.
    res = cl.post("/api/v1/analyses/", {"tender": tender.id}, format="json")
    assert res.status_code == 201, res.content
    analysis_id = res.json()["id"]
    assert res.json()["ai_active"] is False and res.json()["needs_ppt"] is False
    r = cl.get(f"/api/v1/analyses/{analysis_id}/summary/").json()
    assert r["demo"] is True and r["ai_active"] is False and r["needs_ppt"] is False
    # Con IA inactiva no se admite subir PPT.
    f = SimpleUploadedFile("ppt.md", "Prescripciones técnicas".encode(), content_type="text/markdown")
    bad = cl.post(f"/api/v1/analyses/{analysis_id}/ppt/", {"file": f}, format="multipart")
    assert bad.status_code == 400 and bad.json()["error"]["code"] == "ai_inactive"

    # IA activa: sin PPT pide subirlo.
    c.ai_config = {"provider": "openai", "api_key": "k", "model": "m"}
    c.save(update_fields=["ai_config"])
    r = cl.get(f"/api/v1/analyses/{analysis_id}/summary/").json()
    assert r["ai_active"] is True and r["needs_ppt"] is True and r["has_ppt"] is False
    assert "PPT" in r["message"]

    # Subir PPT guarda texto; el resumen lo incluye y usa la IA.
    calls = []
    def fake_post(url, payload, headers):
        calls.append(payload)
        return {"choices": [{"message": {"content": "Resumen con PPT"}}]}
    monkeypatch.setattr(ai, "_post_json", fake_post)
    f = SimpleUploadedFile("pliego.md", b"El PPT exige limpieza diaria de oficinas.", content_type="text/markdown")
    up = cl.post(f"/api/v1/analyses/{analysis_id}/ppt/", {"file": f}, format="multipart")
    assert up.status_code == 200, up.content
    assert up.json()["has_ppt"] is True and up.json()["words"] == 7
    r = cl.get(f"/api/v1/analyses/{analysis_id}/summary/").json()
    assert r["demo"] is False and r["provider"] == "openai" and r["summary"] == "Resumen con PPT"
    assert "limpieza diaria" in calls[0]["messages"][1]["content"]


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


def test_ai_provider_alias_gemini_uses_google(settings):
    from apps.companies import ai
    settings.AI_PROVIDER = "gemini"
    settings.AI_API_KEY = "k"
    settings.AI_MODEL = "gemini-3.5-flash-lite"
    cfg = ai.resolve_config()
    assert cfg["provider"] == "google" and cfg["enabled"] is True
    assert cfg["base_url"] == "https://generativelanguage.googleapis.com/v1beta"
