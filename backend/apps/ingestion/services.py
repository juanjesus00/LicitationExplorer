import csv
import hashlib
import io
import json
from datetime import date, datetime, time
from decimal import Decimal, InvalidOperation

from django.utils import timezone

from apps.territories.models import ContractingAuthority
from apps.tenders.models import (
    Source,
    Tender,
    TenderAward,
    TenderCriterion,
    TenderDocument,
    TenderRequirement,
    TenderSourceRecord,
)

from .territory import TerritoryIndex, resolve_territory

REQUIRED = ["external_id", "file_number", "title", "authority_name", "status"]
VALID_STATUS = {s for s, _ in Tender.Status.choices}
TRACKED = [
    "title", "description", "status", "status_detail", "procedure", "budget_without_tax",
    "budget_with_tax", "tax_amount", "estimated_value", "submission_deadline", "cpv_main",
    "official_url", "contract_type", "duration_months", "execution_place", "notice_date",
]


def _parse_decimal(value):
    if value in (None, ""):
        return None
    try:
        return Decimal(str(value))
    except InvalidOperation:
        return None


def _parse_date(value):
    if not value:
        return None
    if isinstance(value, date) and not isinstance(value, datetime):
        return value
    try:
        return datetime.fromisoformat(str(value)[:10]).date()
    except ValueError:
        return None


def _parse_dt(value):
    if not value:
        return None
    if isinstance(value, datetime):
        return value if timezone.is_aware(value) else timezone.make_aware(value)
    try:
        dt = datetime.fromisoformat(str(value))
    except ValueError:
        return None
    return dt if timezone.is_aware(dt) else timezone.make_aware(dt)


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
    if deadline is not None and not timezone.is_aware(deadline):
        deadline = timezone.make_aware(deadline)
    published = _parse_dt(row.get("published_at"))
    budget = _parse_decimal(row.get("budget_without_tax"))
    if row.get("budget_without_tax") and budget is None:
        raise ValueError("Presupuesto no válido.")
    status = row["status"]
    status_detail = row.get("status_detail", "")
    # Si el plazo ya venció, la licitación está cerrada aunque el feed siga en abierta o próxima a cerrar.
    if deadline is not None and deadline < timezone.now() and status in (Tender.Status.OPEN, Tender.Status.CLOSING):
        status = Tender.Status.CLOSED
        status_detail = status_detail or "Plazo vencido"
    duration = row.get("duration_months")
    return {
        "external_id": str(row["external_id"]),
        "file_number": row["file_number"],
        "title": row["title"][:500],
        "description": row.get("description", ""),
        "authority_name": row["authority_name"],
        "authority_contact_email": row.get("authority_contact_email", ""),
        "authority_contact_phone": row.get("authority_contact_phone", ""),
        "authority_website": row.get("authority_website", ""),
        "authority_profile_url": row.get("authority_profile_url", ""),
        "authority_tax_id": row.get("authority_tax_id", ""),
        "status": status,
        "status_detail": status_detail,
        "procedure": row.get("procedure", ""),
        "submission_deadline": deadline,
        "budget_without_tax": budget,
        "budget_with_tax": _parse_decimal(row.get("budget_with_tax")),
        "tax_amount": _parse_decimal(row.get("tax_amount")),
        "estimated_value": _parse_decimal(row.get("estimated_value")),
        "currency": row.get("currency") or "EUR",
        "cpv_main": row.get("cpv_main", ""),
        "contract_type": row.get("contract_type") or Tender.ContractType.SERVICES,
        "duration_months": int(duration) if str(duration or "").isdigit() else None,
        "execution_place": row.get("execution_place", ""),
        "published_at": published,
        "notice_date": _parse_date(row.get("notice_date")),
        "official_url": row.get("official_url", ""),
        "award": row.get("award") or None,
        "documents": row.get("documents") or [],
        "criteria": row.get("criteria") or [],
        "requirements": row.get("requirements") or [],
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
    """Busca comunidad, provincia, isla y municipio por nombre (con alias)."""
    if not name:
        return {}
    return resolve_territory(territory_name=name)


def _fill_authority_territory(authority, territory):
    """Completa los campos de territorio vacíos del órgano (no pisa los que ya tiene)."""
    changed = []
    for field in ("community", "province", "island", "municipality"):
        if getattr(authority, field + "_id") is None and territory.get(field) is not None:
            setattr(authority, field, territory[field])
            changed.append(field)
    if changed:
        authority.save(update_fields=changed)


def _fill_authority_contact(authority, data):
    """Completa los datos de contacto y perfil del contratante si están vacíos."""
    mapping = {
        "contact_email": data.get("authority_contact_email"),
        "contact_phone": data.get("authority_contact_phone"),
        "website": data.get("authority_website"),
        "contracting_profile_url": data.get("authority_profile_url"),
        "tax_id": data.get("authority_tax_id"),
    }
    changed = []
    for field, value in mapping.items():
        if value and not getattr(authority, field):
            setattr(authority, field, value[:255] if field == "contact_phone" else value)
            changed.append(field)
    if changed:
        authority.save(update_fields=changed)


def _sync_related(tender, data):
    """Sincroniza documentos, criterios, requisitos y adjudicación del feed. Idempotente."""
    tender.documents.all().delete()
    docs = []
    for item in data.get("documents") or []:
        published = _parse_date(item.get("published_at"))
        published_at = timezone.make_aware(datetime.combine(published, time.min)) if published else None
        docs.append(TenderDocument(
            tender=tender, doc_type=item.get("doc_type") or "other",
            title=(item.get("title") or "Documento")[:300],
            official_url=item.get("official_url") or "", published_at=published_at,
        ))
    if docs:
        TenderDocument.objects.bulk_create(docs)
    tender.criteria.all().delete()
    criteria = [TenderCriterion(
        tender=tender, name=(item.get("name") or "Criterio")[:300],
        kind=item.get("kind") or "automatic",
        max_points=_parse_decimal(item.get("max_points")) or Decimal("0"),
        description=item.get("description") or "", formula=item.get("formula") or "",
        source_reference="PLACSP",
    ) for item in data.get("criteria") or []]
    if criteria:
        TenderCriterion.objects.bulk_create(criteria)
    tender.requirements.all().delete()
    requirements = [TenderRequirement(
        tender=tender, category=item.get("category") or "other",
        text=item.get("text") or "", mandatory=item.get("mandatory", True),
        source_reference="PLACSP",
    ) for item in data.get("requirements") or []]
    if requirements:
        TenderRequirement.objects.bulk_create(requirements)
    award = data.get("award")
    if award:
        TenderAward.objects.update_or_create(
            tender=tender,
            defaults={
                "winner": (award.get("winner") or "")[:255],
                "amount": _parse_decimal(award.get("amount")),
                "award_date": _parse_date(award.get("award_date")),
                "formalization_date": _parse_date(award.get("formalization_date")),
                "discount_percent": _parse_decimal(award.get("discount_percent")),
                "bidders_count": award.get("bidders_count"),
            },
        )
    else:
        TenderAward.objects.filter(tender=tender).delete()


def import_rows(rows, source=Source.CSV):
    """Importa filas. Devuelve un resumen con creadas, actualizadas, sin cambios y errores."""
    summary = {"created": 0, "updated": 0, "unchanged": 0, "errors": []}
    territory_index = TerritoryIndex()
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
                contact_email=data.get("authority_contact_email", ""),
                contact_phone=data.get("authority_contact_phone", "")[:30],
                website=data.get("authority_website", ""),
                contracting_profile_url=data.get("authority_profile_url", ""),
                tax_id=data.get("authority_tax_id", "")[:20],
            )
        if authority is not None:
            _fill_authority_contact(authority, data)
        if authority is None:
            msg = f"Órgano no existe: {data['authority_name']}"
            summary["errors"].append({"row": index, "message": msg})
            TenderSourceRecord.objects.create(source=source, external_id=data["external_id"],
                                              status="error", error=msg, raw_payload=row)
            continue
        territory = resolve_territory(
            territory_name=row.get("territory_name") or "",
            nuts_code=row.get("nuts_code") or "",
            city_name=row.get("city_name") or "",
            authority_name=data["authority_name"],
            index=territory_index,
        )
        for field in ("community", "province", "island", "municipality"):
            if territory.get(field) is None and getattr(authority, field + "_id") is not None:
                territory[field] = getattr(authority, field)
        authority_territory = resolve_territory(authority_name=data["authority_name"], index=territory_index)
        _fill_authority_territory(authority, authority_territory)
        new_hash = _content_hash(data, {
            "territory_name": row.get("territory_name", ""),
            "nuts_code": row.get("nuts_code", ""),
            "city_name": row.get("city_name", ""),
            "documents": data.get("documents"),
            "criteria": data.get("criteria"),
            "requirements": data.get("requirements"),
            "award": data.get("award"),
        })
        territory_fields = {
            "community": territory.get("community"),
            "province": territory.get("province"),
            "island": territory.get("island"),
            "municipality": territory.get("municipality"),
        }
        tender = Tender.objects.filter(source=source, external_id=data["external_id"]).first()
        tender_fields = [
            "title", "description", "status", "status_detail", "procedure", "submission_deadline",
            "budget_without_tax", "budget_with_tax", "tax_amount", "estimated_value", "currency",
            "cpv_main", "contract_type", "duration_months", "execution_place", "published_at",
            "notice_date", "official_url",
        ]
        if tender is None:
            tender = Tender.objects.create(
                source=source, external_id=data["external_id"], file_number=data["file_number"],
                authority=authority, last_synced_at=timezone.now(),
                content_hash=new_hash, raw_payload=row, **territory_fields,
                **{field: data[field] for field in tender_fields},
            )
            if source == Source.PLACSP:
                _sync_related(tender, data)
            summary["created"] += 1
        else:
            territory_changed = any(
                getattr(tender, field + "_id") != (obj.id if obj is not None else None)
                for field, obj in territory_fields.items()
            )
            if tender.content_hash == new_hash and not territory_changed:
                summary["unchanged"] += 1
            else:
                for field in tender_fields:
                    setattr(tender, field, data[field])
                tender.authority = authority
                for field, obj in territory_fields.items():
                    setattr(tender, field, obj)
                tender.content_hash = new_hash
                tender.last_synced_at = timezone.now()
                tender.raw_payload = row
                tender.save()
                if source == Source.PLACSP:
                    _sync_related(tender, data)
                summary["updated"] += 1
        TenderSourceRecord.objects.create(source=source, external_id=data["external_id"], status="ok", raw_payload=row)
    return summary


def import_placsp_feed(url, pages=1, fetch_fn=None, progress=None):
    """Recorre hasta `pages` páginas del feed Atom de PLACSP e importa las filas.

    Devuelve {"created", "updated", "unchanged", "errors"} con el total.
    Lanza una excepción si no se puede descargar una página.
    """
    from .placsp import fetch as default_fetch, parse_feed

    fetch_fn = fetch_fn or default_fetch
    total = {"created": 0, "updated": 0, "unchanged": 0, "errors": 0}
    current = url
    for page in range(1, pages + 1):
        text = fetch_fn(current)
        rows, next_url = parse_feed(text)
        summary = import_rows(rows, source=Source.PLACSP)
        total["created"] += summary["created"]
        total["updated"] += summary["updated"]
        total["unchanged"] += summary["unchanged"]
        total["errors"] += len(summary["errors"])
        if progress is not None:
            progress(page, len(rows))
        if not next_url:
            break
        current = next_url
    return total
