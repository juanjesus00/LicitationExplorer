from django.conf import settings
from django.db import models

from apps.analysis.models import TenderAnalysis
from apps.tenders.models import TenderCriterion


class TechnicalMemory(models.Model):
    analysis = models.OneToOneField(TenderAnalysis, on_delete=models.CASCADE, related_name="memory")
    title = models.CharField(max_length=300, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)


class MemorySection(models.Model):
    """Sección de la memoria. Puede responder a un criterio de la licitación."""

    memory = models.ForeignKey(TechnicalMemory, on_delete=models.CASCADE, related_name="sections")
    criterion = models.ForeignKey(TenderCriterion, null=True, blank=True, on_delete=models.SET_NULL)
    title = models.CharField(max_length=300)
    position = models.PositiveIntegerField(default=0)
    content = models.TextField(blank=True)
    unverified_claims = models.JSONField(default=list, blank=True)

    class Meta:
        ordering = ["position", "id"]


class MemoryVersion(models.Model):
    section = models.ForeignKey(MemorySection, on_delete=models.CASCADE, related_name="versions")
    content = models.TextField()
    created_by = models.ForeignKey(settings.AUTH_USER_MODEL, null=True, on_delete=models.SET_NULL)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-created_at", "-id"]
