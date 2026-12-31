from django.core.management.base import BaseCommand

from apps.ingestion.territory import clear_index, resolve_territory
from apps.tenders.models import Tender

FIELDS = ("community", "province", "island", "municipality")


class Command(BaseCommand):
    help = "Rellena comunidad, provincia, isla y municipio de licitaciones y órganos ya importados."

    def handle(self, *args, **opts):
        clear_index()
        tenders_updated = 0
        authorities_updated = 0
        for tender in Tender.objects.select_related("authority").iterator():
            raw = tender.raw_payload or {}
            authority = tender.authority
            authority_name = authority.name if authority else ""
            territory = resolve_territory(
                territory_name=raw.get("territory_name") or "",
                nuts_code=raw.get("nuts_code") or "",
                city_name=raw.get("city_name") or "",
                authority_name=authority_name,
            )
            if authority is not None:
                changed = []
                for field in FIELDS:
                    if getattr(authority, field + "_id") is None and territory.get(field) is not None:
                        setattr(authority, field, territory[field])
                        changed.append(field)
                if changed:
                    authority.save(update_fields=changed)
                    authorities_updated += 1
            changed = []
            for field in FIELDS:
                if getattr(tender, field + "_id") is None and territory.get(field) is not None:
                    setattr(tender, field, territory[field])
                    changed.append(field)
            if changed:
                tender.save(update_fields=changed)
                tenders_updated += 1
        self.stdout.write(self.style.SUCCESS(
            f"Licitaciones actualizadas: {tenders_updated}. Órganos actualizados: {authorities_updated}."
        ))
