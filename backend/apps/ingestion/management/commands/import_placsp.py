from django.core.management.base import BaseCommand, CommandError

from apps.ingestion.placsp import fetch, parse_feed
from apps.ingestion.services import import_rows
from apps.tenders.models import Source

DEFAULT_FEED = "https://contrataciondelestado.es/sindicacion/sindicacion_643/licitacionesPerfilesContratanteCompleto3.atom"


class Command(BaseCommand):
    help = "Importa licitaciones del feed Atom de PLACSP. Es idempotente: no duplica."

    def add_arguments(self, parser):
        parser.add_argument("--url", default=None, help="URL del feed Atom (por defecto PLACSP_FEED_URL o el feed oficial).")
        parser.add_argument("--pages", type=int, default=1, help="Número de páginas a seguir (cada una tiene ~236 entradas).")

    def handle(self, *args, **opts):
        from django.conf import settings

        url = opts["url"] or getattr(settings, "PLACSP_FEED_URL", "") or DEFAULT_FEED
        total = {"created": 0, "updated": 0, "unchanged": 0, "errors": 0}
        for page in range(1, opts["pages"] + 1):
            try:
                text = fetch(url)
            except Exception as exc:
                raise CommandError(f"No se pudo descargar el feed: {exc}")
            rows, next_url = parse_feed(text)
            summary = import_rows(rows, source=Source.PLACSP)
            total["created"] += summary["created"]
            total["updated"] += summary["updated"]
            total["unchanged"] += summary["unchanged"]
            total["errors"] += len(summary["errors"])
            self.stdout.write(f"Página {page}: {len(rows)} entradas")
            if not next_url:
                break
            url = next_url
        self.stdout.write(self.style.SUCCESS(
            f"Nuevas {total['created']}, actualizadas {total['updated']}, "
            f"sin cambios {total['unchanged']}, errores {total['errors']}"
        ))
