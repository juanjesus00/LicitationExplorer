from django.conf import settings
from django.db import models

from apps.companies.models import Company


class Alert(models.Model):
    """Regla de alerta de una empresa (spec 9.6)."""

    class Frequency(models.TextChoices):
        DAILY = "daily", "Diaria"
        WEEKLY = "weekly", "Semanal"

    class Mode(models.TextChoices):
        NEW = "new", "Solo nuevas"
        CHANGES = "changes", "Solo cambios"
        BOTH = "both", "Nuevas y cambios"

    company = models.ForeignKey(Company, on_delete=models.CASCADE, related_name="alerts")
    created_by = models.ForeignKey(settings.AUTH_USER_MODEL, null=True, on_delete=models.SET_NULL, related_name="+")
    name = models.CharField(max_length=150)
    filters = models.JSONField(default=dict, blank=True)
    min_fit = models.PositiveSmallIntegerField(default=60)
    frequency = models.CharField(max_length=10, choices=Frequency.choices, default=Frequency.DAILY)
    channel = models.CharField(max_length=20, default="internal")
    mode = models.CharField(max_length=10, choices=Mode.choices, default=Mode.NEW)
    is_active = models.BooleanField(default=True)
    last_run_at = models.DateTimeField(null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["-created_at", "id"]


class AlertDelivery(models.Model):
    """Historial de envíos de una alerta."""

    alert = models.ForeignKey(Alert, on_delete=models.CASCADE, related_name="deliveries")
    tender_ids = models.JSONField(default=list)
    channel = models.CharField(max_length=20)
    sent_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-sent_at", "id"]


class Notification(models.Model):
    """Notificación interna para un usuario de empresa."""

    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="notifications")
    company = models.ForeignKey(Company, on_delete=models.CASCADE, related_name="notifications")
    title = models.CharField(max_length=200)
    body = models.TextField(blank=True)
    link = models.CharField(max_length=300, blank=True)
    read_at = models.DateTimeField(null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-created_at", "id"]
