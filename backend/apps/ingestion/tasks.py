from celery import shared_task
from django.utils import timezone

from .models import IngestionRun
from .services import import_rows, parse_csv, parse_json

PLACSP_PAGES = 5  # cada página tiene ~236 entradas


@shared_task(name="ingestion.import_placsp")
def import_placsp(pages=PLACSP_PAGES):
    """Importa el feed Atom de PLACSP (tarea diaria de Celery Beat)."""
    from django.core.management import call_command

    call_command("import_placsp", "--pages", str(pages))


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
