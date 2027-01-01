from django.conf import settings
from django.db import models

from apps.companies.models import Company
from apps.tenders.models import Tender, TenderCriterion, TenderRequirement


class TenderAnalysis(models.Model):
    """Análisis de una licitación para una empresa. Lo crea el usuario o el modo demo."""

    class Status(models.TextChoices):
        PENDING = "pending", "Pendiente"
        READY = "ready", "Listo"

    company = models.ForeignKey(Company, on_delete=models.CASCADE, related_name="analyses")
    tender = models.ForeignKey(Tender, on_delete=models.CASCADE, related_name="analyses")
    status = models.CharField(max_length=20, choices=Status.choices, default=Status.PENDING)
    provider = models.CharField(max_length=20, default="mock")
    ppt_file = models.FileField(upload_to="analysis_ppt/%Y/%m/", blank=True,
                                help_text="PPT subido por el usuario para este análisis.")
    ppt_name = models.CharField(max_length=255, blank=True)
    ppt_text = models.TextField(blank=True, help_text="Texto extraído del PPT subido.")
    ppt_uploaded_at = models.DateTimeField(null=True, blank=True)
    submission = models.JSONField(default=dict, blank=True,
                                  help_text="Documentación para presentarse: {provider, generated_at, checklist, documents}.")
    submission_generated_at = models.DateTimeField(null=True, blank=True)
    created_by = models.ForeignKey(settings.AUTH_USER_MODEL, null=True, on_delete=models.SET_NULL)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        constraints = [models.UniqueConstraint(fields=["company", "tender"], name="uniq_analysis_company_tender")]


class ChecklistItem(models.Model):
    """Elemento de la matriz: un requisito o criterio y si la empresa lo cumple."""

    class Coverage(models.TextChoices):
        UNKNOWN = "unknown", "Sin revisar"
        MEETS = "meets", "Cumple"
        PARTIAL = "partial", "Cumple en parte"
        MISSING = "missing", "No cumple"

    analysis = models.ForeignKey(TenderAnalysis, on_delete=models.CASCADE, related_name="items")
    requirement = models.ForeignKey(TenderRequirement, null=True, blank=True, on_delete=models.CASCADE)
    criterion = models.ForeignKey(TenderCriterion, null=True, blank=True, on_delete=models.CASCADE)
    coverage = models.CharField(max_length=20, choices=Coverage.choices, default=Coverage.UNKNOWN)
    notes = models.TextField(blank=True)
    evidence = models.ForeignKey("companies.CompanyDocument", null=True, blank=True, on_delete=models.SET_NULL)

    class Meta:
        ordering = ["id"]


class AnalysisTask(models.Model):
    analysis = models.ForeignKey(TenderAnalysis, on_delete=models.CASCADE, related_name="tasks")
    title = models.CharField(max_length=300)
    done = models.BooleanField(default=False)
    due_date = models.DateField(null=True, blank=True)
    assignee = models.ForeignKey(settings.AUTH_USER_MODEL, null=True, blank=True, on_delete=models.SET_NULL)

    class Meta:
        ordering = ["done", "due_date", "id"]
