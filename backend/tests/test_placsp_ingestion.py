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
