from pathlib import Path

import pytest
from django.core.management import call_command

from apps.ingestion.placsp import STATUS_MAP, parse_feed
from apps.ingestion.services import import_rows
from apps.territories.models import ContractingAuthority
from apps.tenders.models import Source, Tender

FIXTURE = Path(__file__).parent / "fixtures" / "placsp_sample.atom"


def _authority_names(rows):
    return {r["authority_name"] for r in rows}


@pytest.fixture
def sample_rows():
    rows, _ = parse_feed(FIXTURE.read_text(encoding="utf-8"))
    return rows


@pytest.fixture
def authorities(sample_rows):
    for name in _authority_names(sample_rows):
        ContractingAuthority.objects.get_or_create(name=name, defaults={"type": "ayuntamiento"})


def test_parse_feed_reads_territory_name(sample_rows):
    assert sample_rows[0]["territory_name"] == "Canarias"


def test_import_sets_community_from_feed(sample_rows, authorities):
    from apps.territories.models import AutonomousCommunity
    AutonomousCommunity.objects.get_or_create(name="Canarias")
    import_rows(sample_rows, source=Source.PLACSP)
    tender = Tender.objects.get(external_id=sample_rows[0]["external_id"])
    assert tender.community.name == "Canarias"


def test_parse_feed_reads_three_entries(sample_rows):
    assert len(sample_rows) == 3
    first = sample_rows[0]
    assert first["external_id"].startswith("https://contrataciondelestado.es/sindicacion/licitacionesPerfilContratante/")
    assert first["file_number"] == "05/2024-Obras"
    assert first["authority_name"] == "Servicio de Contratación y Compras del Ayuntamiento de San Bartolomé de Tirajana"
    assert first["cpv_main"] == "45200000"
    assert first["contract_type"] == "works"
    assert first["status"] == STATUS_MAP["RES"]


def test_import_twice_does_not_duplicate(sample_rows, authorities):
    first = import_rows(sample_rows, source=Source.PLACSP)
    assert first["created"] == 3
    second = import_rows(sample_rows, source=Source.PLACSP)
    assert second["created"] == 0
    assert second["unchanged"] == 3
    assert Tender.objects.filter(source=Source.PLACSP).count() == 3


def test_command_imports_from_local_file(authorities, monkeypatch, capsys):
    from apps.ingestion.management.commands import import_placsp as cmd

    text = FIXTURE.read_text(encoding="utf-8")
    monkeypatch.setattr(cmd, "fetch", lambda url, timeout=120: text)
    call_command("import_placsp", "--pages", "1")
    call_command("import_placsp", "--pages", "1")
    assert Tender.objects.filter(source=Source.PLACSP).count() == 3


def test_import_fills_process_documents_award_and_official_link(sample_rows, authorities):
    import_rows(sample_rows, source=Source.PLACSP)
    tender = Tender.objects.get(external_id=sample_rows[0]["external_id"])
    assert tender.official_url.startswith("https://contrataciondelestado.es/wps/poc")
    assert tender.status_detail == "Resuelta"
    assert tender.procedure == "Abierto simplificado"
    assert tender.notice_date is not None
    assert tender.budget_with_tax is not None and tender.estimated_value is not None
    assert tender.award.winner == "CONSTRUPLAN, CONSTRUCCIONES Y PLANIFICACIÓN, S.L."
    assert tender.award.formalization_date is not None
    assert tender.documents.filter(doc_type="ppt").exists()
    assert tender.documents.filter(doc_type="pcap").exists()
    assert tender.criteria.count() >= 1
    assert tender.requirements.count() >= 1
    # Reimportar no duplica documentos ni criterios.
    import_rows(sample_rows, source=Source.PLACSP)
    assert tender.documents.count() == len(sample_rows[0]["documents"])
    assert tender.criteria.count() == len(sample_rows[0]["criteria"])


def test_detail_api_returns_process_and_award(sample_rows, authorities):
    from rest_framework.test import APIClient
    import_rows(sample_rows, source=Source.PLACSP)
    tender = Tender.objects.get(external_id=sample_rows[0]["external_id"])
    res = APIClient().get(f"/api/v1/tenders/{tender.id}/", HTTP_HOST="localhost")
    assert res.status_code == 200
    body = res.json()
    assert body["process"]["procedimiento"] == "Abierto simplificado"
    assert body["process"]["estado"] == "Resuelta"
    assert body["process"]["fechas"]["ofertas"] is not None
    assert body["process"]["fechas"]["adjudicacion"] is not None
    assert body["award"]["winner"].startswith("CONSTRUPLAN")
    assert body["official_url"]


def test_daily_task_imports_and_records_run(authorities, monkeypatch):
    from apps.ingestion import placsp
    from apps.ingestion.models import IngestionRun
    from apps.ingestion.tasks import import_placsp

    text = FIXTURE.read_text(encoding="utf-8")
    # El feed de prueba no tiene página siguiente: una llamada basta.
    monkeypatch.setattr(placsp, "fetch", lambda url, timeout=120: text)
    run_id = import_placsp(3)
    run = IngestionRun.objects.get(id=run_id)
    assert run.source == Source.PLACSP
    assert run.status == IngestionRun.Status.OK
    assert run.created_count == 3
    assert run.error_count == 0
    assert run.finished_at is not None
    assert Tender.objects.filter(source=Source.PLACSP).count() == 3


def test_daily_task_records_failure(authorities, monkeypatch):
    from apps.ingestion import placsp
    from apps.ingestion.models import IngestionRun
    from apps.ingestion.tasks import import_placsp

    def boom(url, timeout=120):
        raise OSError("sin red")

    monkeypatch.setattr(placsp, "fetch", boom)
    run = IngestionRun.objects.get(id=import_placsp(1))
    assert run.status == IngestionRun.Status.FAILED
    assert run.errors and "sin red" in run.errors[0]["message"]


def test_beat_schedule_has_daily_placsp_task():
    from config.celery import app

    entry = app.conf.beat_schedule["import-placsp-daily"]
    assert entry["task"] == "ingestion.import_placsp"
    assert entry["schedule"].minute == {0}
    assert entry["schedule"].hour == {6}
