import pytest
from rest_framework.test import APIClient

from apps.analysis.models import ChecklistItem, TenderAnalysis
from apps.billing.services import within_limit
from apps.companies.models import Company, CompanyMembership, CompanyRole
from apps.tenders.models import CompanyTenderState, Tender
from apps.technical_memories.services import check_claims, claims_to_check, ensure_memory, save_content
from django.contrib.auth import get_user_model

User = get_user_model()


@pytest.fixture
def setup_user(db):
    from datetime import timedelta
    from django.utils import timezone
    from apps.tenders.models import TenderCriterion, TenderRequirement
    from apps.territories.models import ContractingAuthority

    company = Company.objects.get(name="VerdeTech Canarias S.L.")
    user = User.objects.get(username="admin@verdetech.example")
    authority = ContractingAuthority.objects.first()
    tender = Tender.objects.create(
        source="manual", external_id="TEST-PH5", file_number="TEST/1", title="Licitación de prueba",
        authority=authority, status="open", submission_deadline=timezone.now() + timedelta(days=20),
        cpv_main="90730000-0", contract_type="services",
    )
    TenderRequirement.objects.create(tender=tender, text="Certificado ISO 9001")
    TenderCriterion.objects.create(tender=tender, name="Oferta técnica", max_points=50)
    TenderCriterion.objects.create(tender=tender, name="Precio", max_points=50)
    return company, user, tender


def client_for(user, company=None):
    c = APIClient()
    c.force_authenticate(user)
    if company is not None:
        c.credentials(HTTP_X_COMPANY_ID=str(company.id))
    return c


@pytest.mark.django_db
def test_analysis_builds_checklist_from_requirements_and_criteria(setup_user):
    company, user, tender = setup_user
    c = client_for(user, company)
    res = c.post("/api/v1/analyses/", {"tender": tender.id}, format="json")
    assert res.status_code == 201
    analysis = TenderAnalysis.objects.get(pk=res.json()["id"])
    expected = tender.requirements.count() + tender.criteria.count()
    assert ChecklistItem.objects.filter(analysis=analysis).count() == expected
    dup = c.post("/api/v1/analyses/", {"tender": tender.id}, format="json")
    assert dup.status_code == 400


@pytest.mark.django_db
def test_checklist_item_update_and_tasks(setup_user):
    company, user, tender = setup_user
    c = client_for(user, company)
    analysis_id = c.post("/api/v1/analyses/", {"tender": tender.id}, format="json").json()["id"]
    item = ChecklistItem.objects.filter(analysis_id=analysis_id).first()
    res = c.patch(f"/api/v1/analyses/{analysis_id}/items/{item.id}/", {"coverage": "meets"}, format="json")
    assert res.status_code == 200
    assert res.json()["coverage"] == "meets"
    t = c.post(f"/api/v1/analyses/{analysis_id}/tasks/", {"title": "Revisar garantía"}, format="json")
    assert t.status_code == 201
    assert len(c.get(f"/api/v1/analyses/{analysis_id}/tasks/").json()) == 1


@pytest.mark.django_db
def test_read_only_member_cannot_edit_analysis(setup_user):
    company, user, tender = setup_user
    ro = User.objects.create_user(username="ro-analysis@verdetech.example", password="x-x-x-x-x-x-x-x")
    CompanyMembership.objects.create(user=ro, company=company, role=CompanyRole.READ_ONLY, status="active")
    owner = client_for(user, company)
    analysis_id = owner.post("/api/v1/analyses/", {"tender": tender.id}, format="json").json()["id"]
    res = client_for(ro, company).post(f"/api/v1/analyses/{analysis_id}/tasks/", {"title": "x"}, format="json")
    assert res.status_code == 403


@pytest.mark.django_db
def test_memory_sections_versions_and_claim_check(setup_user):
    company, user, tender = setup_user
    analysis = TenderAnalysis.objects.create(company=company, tender=tender, created_by=user)
    memory = ensure_memory(analysis)
    assert memory.sections.count() == tender.criteria.count()
    section = memory.sections.first()
    save_content(section, "Primera versión.", user)
    save_content(section, "Tenemos 25 años de experiencia y la ISO 9001.", user)
    assert section.versions.count() == 1
    assert section.versions.first().content == "Primera versión."
    unverified = check_claims(section, company)
    assert unverified, "Las cifras y certificaciones deben marcarse"


@pytest.mark.django_db
def test_matrix_csv_and_memory_docx_export(setup_user):
    import io
    from docx import Document
    company, user, tender = setup_user
    c = client_for(user, company)
    analysis_id = c.post("/api/v1/analyses/", {"tender": tender.id}, format="json").json()["id"]

    csv_res = c.get(f"/api/v1/analyses/{analysis_id}/matrix.csv/")
    assert csv_res.status_code == 200
    assert csv_res["Content-Type"].startswith("text/csv")
    body = csv_res.content.decode("utf-8-sig")
    assert body.splitlines()[0].startswith("Tipo;Referencia;Texto")
    assert "ISO 9001" in body
    assert "Requisito" in body and "Criterio" in body

    docx_res = c.get(f"/api/v1/analyses/{analysis_id}/memory/export.docx")
    assert docx_res.status_code == 200
    doc = Document(io.BytesIO(docx_res.content))
    texts = [p.text for p in doc.paragraphs]
    assert any("Oferta técnica" in t for t in texts)

    pdf_res = c.get(f"/api/v1/analyses/{analysis_id}/memory/export.pdf")
    assert pdf_res.status_code == 200
    assert pdf_res["Content-Type"] == "application/pdf"
    assert pdf_res.content.startswith(b"%PDF-")
    assert pdf_res.content.rstrip().endswith(b"%%EOF")


@pytest.mark.django_db
def test_delete_analysis_checks_permission(setup_user):
    company, user, tender = setup_user
    c = client_for(user, company)
    analysis_id = c.post("/api/v1/analyses/", {"tender": tender.id}, format="json").json()["id"]
    res = c.delete(f"/api/v1/analyses/{analysis_id}/")
    assert res.status_code == 204
    assert not TenderAnalysis.objects.filter(pk=analysis_id).exists()

    tender2 = Tender.objects.create(
        source="manual", external_id="TEST-PH5-DEL", file_number="TEST/2", title="Borrar",
        authority=tender.authority, status="open",
    )
    analysis_id = c.post("/api/v1/analyses/", {"tender": tender2.id}, format="json").json()["id"]
    ro = User.objects.create_user(username="ro-del@verdetech.example", password="x-x-x-x-x-x-x-x")
    CompanyMembership.objects.create(user=ro, company=company, role=CompanyRole.READ_ONLY, status="active")
    res = client_for(ro, company).delete(f"/api/v1/analyses/{analysis_id}/")
    assert res.status_code == 403
    assert TenderAnalysis.objects.filter(pk=analysis_id).exists()


def test_claims_pick_numbers_and_certificates():
    found = claims_to_check("Tenemos 10 vehículos. Somos un equipo de calidad. Certificado ISO 9001.")
    assert any("10" in f for f in found)
    assert any("ISO" in f for f in found)
    assert not any("equipo de calidad" in f for f in found)


@pytest.mark.django_db
def test_plan_limits_and_simulated_upgrade(setup_user):
    company, user, _ = setup_user
    c = client_for(user, company)
    assert c.get(f"/api/v1/companies/{company.id}/subscription/").json()["plan"] == "free"
    assert within_limit(company, "alerts", 1) is True
    assert within_limit(company, "alerts", 2) is False
    up = c.post(f"/api/v1/companies/{company.id}/subscription/", {"plan": "pro"}, format="json")
    assert up.status_code == 200 and up.json()["plan"] == "pro"
    assert c.post(f"/api/v1/companies/{company.id}/subscription/", {"plan": "gold"}, format="json").status_code == 400


@pytest.mark.django_db
def test_kanban_groups_pipeline_stages(setup_user):
    company, user, tender = setup_user
    CompanyTenderState.objects.update_or_create(company=company, tender=tender,
                                                defaults={"pipeline": "preparing"})
    res = client_for(user, company).get(f"/api/v1/companies/{company.id}/kanban/")
    assert res.status_code == 200
    cols = {col["stage"]: col["cards"] for col in res.json()["columns"]}
    assert any(card["tender_id"] == tender.id for card in cols["preparing"])
    other = Company.objects.create(name="Ajena")
    assert client_for(user).get(f"/api/v1/companies/{other.id}/kanban/").status_code == 403
