from django.db import models

from apps.companies.models import Company
from apps.tenders.models import Tender


class TenderMatch(models.Model):
    """Encaje calculado de una empresa con una licitación. Guarda el desglose para explicarlo."""

    company = models.ForeignKey(Company, on_delete=models.CASCADE, related_name="matches")
    tender = models.ForeignKey(Tender, on_delete=models.CASCADE, related_name="matches")
    total = models.PositiveSmallIntegerField()
    subscores = models.JSONField(default=dict)
    reasons = models.JSONField(default=list)
    risks = models.JSONField(default=list)
    uncertain = models.JSONField(default=list)
    penalties = models.JSONField(default=list)
    algorithm_version = models.CharField(max_length=10)
    computed_at = models.DateTimeField(auto_now=True)

    class Meta:
        constraints = [models.UniqueConstraint(fields=["company", "tender"], name="uniq_match_company_tender")]
        indexes = [models.Index(fields=["company", "-total"])]
        ordering = ["-total", "id"]

    def __str__(self):
        return f"{self.company_id}:{self.tender_id}={self.total}"
