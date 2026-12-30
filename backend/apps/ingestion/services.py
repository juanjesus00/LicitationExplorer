import csv
import hashlib
import io
import json
from datetime import datetime
from decimal import Decimal, InvalidOperation

from django.utils import timezone

from apps.territories.models import AutonomousCommunity, ContractingAuthority, Province
from apps.tenders.models import Source, Tender, TenderSourceRecord

REQUIRED = ["external_id", "file_number", "title", "authority_name", "status"]
VALID_STATUS = {s for s, _ in Tender.Status.choices}
TRACKED = ["title", "description", "status", "budget_without_tax", "submission_deadline", "cpv_main"]


def _parse_row(row):
    """Convierte una fila de texto en datos del modelo. Lanza ValueError si falta algo."""
    missing = [k for k in REQUIRED if not row.get(k)]
    if missing:
        raise ValueError(f"Faltan campos: {', '.join(missing)}")
    if row["status"] not in VALID_STATUS:
        raise ValueError(f"Estado no válido: {row['status']}")
    deadline = None
    if row.get("submission_deadline"):
        try:
            deadline = datetime.fromisoformat(row["submission_deadline"])
        except ValueError:
            raise ValueError("Fecha límite no válida (use ISO 8601).")
    published = None
    if row.get("published_at"):
        try:
            published = datetime.fromisoformat(row["published_at"])
        except ValueError:
            published = None
    if published and not timezone.is_aware(published):
        published = timezone.make_aware(published)
    budget = None
    if row.get("budget_without_tax"):
        try:
            budget = Decimal(str(row["budget_without_tax"]))
        except InvalidOperation:
            raise ValueError("Presupuesto no válido.")
    return {
        "external_id": str(row["external_id"]),
        "file_number": row["file_number"],
        "title": row["title"][:500],
        "description": row.get("description", ""),
        "authority_name": row["authority_name"],
        "status": row["status"],
        "submission_deadline": (deadline if timezone.is_aware(deadline) else timezone.make_aware(deadline)) if deadline else None,
        "budget_without_tax": budget,
        "cpv_main": row.get("cpv_main", ""),
        "contract_type": row.get("contract_type") or Tender.ContractType.SERVICES,
        "published_at": published,
    }


def parse_csv(text):
    return list(csv.DictReader(io.StringIO(text)))


def parse_json(text):
    data = json.loads(text)
    if isinstance(data, dict) and "results" in data:
        data = data["results"]
    if not isinstance(data, list):
        raise ValueError("El JSON debe ser una lista de licitaciones.")
    return data


def _content_hash(data, extra=None):
    keys = TRACKED
    values = {k: str(data.get(k)) for k in keys}
    if extra:
        values.update({k: str(v) for k, v in extra.items()})
    raw = json.dumps(values, sort_keys=True)
    return hashlib.sha256(raw.encode()).hexdigest()


def _territory_from_name(name):
    """Busca comunidad y provincia por nombre (el feed PLACSP trae el nombre de la zona)."""
    if not name:
        return {}
    community = AutonomousCommunity.objects.filter(name__iexact=name).first()
    if community:
        return {"community": community}
    province = Province.objects.filter(name__iexact=name).select_related("community").first()
    if province:
        return {"community": province.community, "province": province}
    return {}


def import_rows(rows, source=Source.CSV):
    """Importa filas. Devuelve un resumen con creadas, actualizadas, sin cambios y errores."""
    summary = {"created": 0, "updated": 0, "unchanged": 0, "errors": []}
    for index, row in enumerate(rows, start=1):
        try:
            data = _parse_row(row)
        except ValueError as exc:
            summary["errors"].append({"row": index, "message": str(exc)})
            TenderSourceRecord.objects.create(source=source, external_id=str(row.get("external_id", "")),
                                              status="error", error=str(exc), raw_payload=row)
            continue
        authority = ContractingAuthority.objects.filter(name=data["authority_name"]).first()
        if authority is None and source == Source.PLACSP:
            authority = ContractingAuthority.objects.create(
                name=data["authority_name"], type=ContractingAuthority.Type.OTHER,
                contracting_profile_url=row.get("contracting_profile_url", ""),
            )
        if authority is None:
            msg = f"Órgano no existe: {data['authority_name']}"
            summary["errors"].append({"row": index, "message": msg})
            TenderSourceRecord.objects.create(source=source, external_id=data["external_id"],
                                              status="error", error=msg, raw_payload=row)
            continue
        new_hash = _content_hash(data, {"territory_name": row.get("territory_name", "")})
        territory = _territory_from_name(row.get("territory_name")) or {
            "community": authority.community, "province": authority.province}
        tender = Tender.objects.filter(source=source, external_id=data["external_id"]).first()
        if tender is None:
            Tender.objects.create(
                source=source, external_id=data["external_id"], file_number=data["file_number"],
                title=data["title"], description=data["description"], authority=authority,
                status=data["status"], submission_deadline=data["submission_deadline"],
                budget_without_tax=data["budget_without_tax"], cpv_main=data["cpv_main"],
                contract_type=data["contract_type"], last_synced_at=timezone.now(),
                published_at=data["published_at"],
                content_hash=new_hash, community=territory.get("community"),
                province=territory.get("province"),
                island=authority.island, municipality=authority.municipality, raw_payload=row,
            )
            summary["created"] += 1
        elif tender.content_hash == new_hash:
            summary["unchanged"] += 1
        else:
            for field in ["title", "description", "status", "submission_deadline", "budget_without_tax", "cpv_main"]:
                setattr(tender, field, data[field])
            tender.authority = authority
            tender.published_at = data["published_at"]
            tender.community = territory.get("community")
            tender.province = territory.get("province")
            tender.content_hash = new_hash
            tender.last_synced_at = timezone.now()
            tender.raw_payload = row
            tender.save()
            summary["updated"] += 1
        TenderSourceRecord.objects.create(source=source, external_id=data["external_id"], status="ok", raw_payload=row)
    return summary
