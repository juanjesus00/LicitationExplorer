from django.core.management.base import BaseCommand, CommandError

from apps.ingestion.placsp import fetch
from apps.ingestion.services import import_placsp_feed

DEFAULT_FEED = "https://contrataciondelestado.es/sindicacion/sindicacion_643/licitacionesPerfilesContratanteCompleto3.atom"


class Command(BaseCommand):
    help = "Importa licitaciones del feed Atom de PLACSP. Es idempotente: no duplica."

    def add_arguments(self, parser):
        parser.add_argument("--url", default=None, help="URL del feed Atom (por defecto PLACSP_FEED_URL o el feed oficial).")
        parser.add_argument("--pages", type=int, default=1, help="Número de páginas a seguir (cada una tiene ~236 entradas).")

    def handle(self, *args, **opts):
        from django.conf import settings

        url = opts["url"] or getattr(settings, "PLACSP_FEED_URL", "") or DEFAULT_FEED

        def progress(page, count):
            self.stdout.write(f"Página {page}: {count} entradas")

        try:
            total = import_placsp_feed(url, pages=opts["pages"], fetch_fn=fetch, progress=progress)
        except Exception as exc:
            raise CommandError(f"No se pudo importar el feed: {exc}")
        self.stdout.write(self.style.SUCCESS(
            f"Nuevas {total['created']}, actualizadas {total['updated']}, "
            f"sin cambios {total['unchanged']}, errores {total['errors']}"
        ))
