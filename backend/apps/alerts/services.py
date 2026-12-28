from django.utils import timezone

from apps.companies.models import CompanyMembership
from apps.matching.models import TenderMatch
from apps.matching.services import RADAR_STATUSES

from .models import Alert, AlertDelivery, Notification


def preview(alert: Alert, limit: int = 20):
    """Licitaciones que activarían la alerta ahora. No envía nada."""
    qs = (TenderMatch.objects.filter(company=alert.company, total__gte=alert.min_fit,
                                     tender__status__in=RADAR_STATUSES)
          .select_related("tender", "tender__authority")
          .order_by("-total", "id"))
    cpv = alert.filters.get("cpv")
    if cpv:
        qs = qs.filter(tender__cpv_main__startswith=cpv)
    return list(qs[:limit])


def run(alert: Alert) -> int:
    """Ejecuta la alerta: registra el envío y crea notificaciones para los miembros activos."""
    matches = preview(alert, limit=100)
    if not matches or not alert.is_active:
        return 0
    tender_ids = [m.tender_id for m in matches]
    AlertDelivery.objects.create(alert=alert, tender_ids=tender_ids, channel=alert.channel)
    members = CompanyMembership.objects.filter(company=alert.company, status="active").select_related("user")
    for m in members:
        Notification.objects.create(
            user=m.user,
            company=alert.company,
            title=f"Alerta «{alert.name}»: {len(tender_ids)} licitaciones",
            body=f"Mejor encaje: {matches[0].total}/100.",
            link="/radar",
        )
    alert.last_run_at = timezone.now()
    alert.save(update_fields=["last_run_at"])
    return len(tender_ids)
