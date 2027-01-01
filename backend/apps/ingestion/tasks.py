from celery import shared_task
from django.conf import settings
from django.utils import timezone

from apps.tenders.models import Source

from .models import IngestionRun
from .services import import_placsp_feed, import_rows, parse_csv, parse_json

PLACSP_PAGES = 3  # cada página tiene hasta ~500 entradas; las primeras son las más recientes
DEFAULT_FEED = "https://contrataciondelestado.es/sindicacion/sindicacion_643/licitacionesPerfilesContratanteCompleto3.atom"


@shared_task(name="ingestion.import_placsp")
def import_placsp(pages=None):
    """Importa las licitaciones nuevas y actualizadas del feed PLACSP (tarea diaria de Celery Beat).

    Guarda el resultado en IngestionRun para que se vea en el panel de administración.
    """
    url = getattr(settings, "PLACSP_FEED_URL", "") or DEFAULT_FEED
    pages = pages or int(getattr(settings, "PLACSP_DAILY_PAGES", PLACSP_PAGES))
    run = IngestionRun.objects.create(source=Source.PLACSP)
    try:
        total = import_placsp_feed(url, pages=pages)
        run.created_count = total["created"]
        run.updated_count = total["updated"]
        run.unchanged_count = total["unchanged"]
        run.error_count = total["errors"]
        run.status = IngestionRun.Status.OK
    except Exception as exc:  # un fallo de red no debe dejar la tarea a medias
        run.status = IngestionRun.Status.FAILED
        run.errors = [{"message": str(exc)}]
    run.finished_at = timezone.now()
    run.save()
    return run.id


@shared_task(name="ingestion.import_tenders")
def import_tenders(text, fmt, source, started_by_id=None):
    """Importa licitaciones desde texto CSV o JSON. Guarda el resultado en IngestionRun."""
    run = IngestionRun.objects.create(source=source, started_by_id=started_by_id)
    try:
        rows = parse_csv(text) if fmt == "csv" else parse_json(text)
        summary = import_rows(rows, source=source)
        run.created_count = summary["created"]
        run.updated_count = summary["updated"]
        run.unchanged_count = summary["unchanged"]
        run.error_count = len(summary["errors"])
        run.errors = summary["errors"][:100]
        run.status = IngestionRun.Status.OK
    except Exception as exc:  # una importación fallida no debe quedar en curso
        run.status = IngestionRun.Status.FAILED
        run.errors = [{"message": str(exc)}]
    run.finished_at = timezone.now()
    run.save()
    return run.id
