from django.db import models

from apps.companies.models import Company

PLANS = {
    "free": {"name": "Gratuito", "alerts": 2, "memories": 1, "analyses": 3, "price_month": 0},
    "pro": {"name": "Profesional", "alerts": 20, "memories": 20, "analyses": 100, "price_month": 49},
}


class Subscription(models.Model):
    """Plan de una empresa. Pagos simulados: no se cobra nada."""

    company = models.OneToOneField(Company, on_delete=models.CASCADE, related_name="subscription")
    plan = models.CharField(max_length=20, choices=[(k, v["name"]) for k, v in PLANS.items()], default="free")
    provider = models.CharField(max_length=20, default="simulated")
    updated_at = models.DateTimeField(auto_now=True)

    def limits(self):
        return PLANS[self.plan]
