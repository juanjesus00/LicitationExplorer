from rest_framework import serializers

from .models import TenderMatch


class TenderMatchSerializer(serializers.ModelSerializer):
    tender_id = serializers.IntegerField(source="tender.id", read_only=True)
    title = serializers.CharField(source="tender.title", read_only=True)
    status = serializers.CharField(source="tender.status", read_only=True)
    authority = serializers.CharField(source="tender.authority.name", read_only=True)
    budget_without_tax = serializers.DecimalField(source="tender.budget_without_tax", max_digits=14,
                                                  decimal_places=2, read_only=True)
    submission_deadline = serializers.DateTimeField(source="tender.submission_deadline", read_only=True)

    class Meta:
        model = TenderMatch
        fields = ["tender_id", "title", "status", "authority", "budget_without_tax", "submission_deadline",
                  "total", "subscores", "reasons", "risks", "uncertain", "penalties",
                  "algorithm_version", "computed_at"]
