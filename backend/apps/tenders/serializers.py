from rest_framework import serializers

from apps.territories.models import ContractingAuthority

from .models import CompanyTenderState, Tender, TenderCriterion, TenderDocument, TenderEvent, TenderRequirement


class AuthoritySummarySerializer(serializers.ModelSerializer):
    class Meta:
        model = ContractingAuthority
        fields = ("id", "name", "type", "website", "contact_email", "contact_phone", "contracting_profile_url")


class TenderListSerializer(serializers.ModelSerializer):
    authority = AuthoritySummarySerializer(read_only=True)
    company_state = serializers.SerializerMethodField()
    days_left = serializers.SerializerMethodField()

    class Meta:
        model = Tender
        fields = (
            "id", "title", "file_number", "authority", "status", "contract_type", "procedure",
            "cpv_main", "budget_without_tax", "budget_with_tax", "tax_type", "estimated_value",
            "currency", "published_at", "submission_deadline", "community", "province", "island",
            "municipality", "days_left", "company_state",
        )

    def get_days_left(self, obj):
        if not obj.submission_deadline:
            return None
        from django.utils import timezone

        return (obj.submission_deadline - timezone.now()).days

    def get_company_state(self, obj):
        company = getattr(self.context.get("request"), "active_company", None)
        if company is None:
            return None
        state = next((s for s in obj.company_states.all() if s.company_id == company.id), None)
        if state is None:
            return {"saved": False, "discarded": False, "pipeline": "none", "feedback": ""}
        return {"saved": state.saved, "discarded": state.discarded,
                "pipeline": state.pipeline, "feedback": state.feedback}


class TenderDetailSerializer(TenderListSerializer):
    class Meta(TenderListSerializer.Meta):
        fields = TenderListSerializer.Meta.fields + (
            "description", "opening_date", "duration_months", "extensions", "execution_place",
            "official_url", "cpv_secondary", "last_synced_at", "source",
        )


class TenderDocumentSerializer(serializers.ModelSerializer):
    class Meta:
        model = TenderDocument
        fields = ("id", "doc_type", "title", "official_url", "pages", "published_at", "extraction_status")


class TenderEventSerializer(serializers.ModelSerializer):
    class Meta:
        model = TenderEvent
        fields = ("id", "kind", "description", "occurred_at")


class TenderCriterionSerializer(serializers.ModelSerializer):
    class Meta:
        model = TenderCriterion
        fields = ("id", "name", "kind", "max_points", "description", "formula", "source_reference")


class TenderRequirementSerializer(serializers.ModelSerializer):
    class Meta:
        model = TenderRequirement
        fields = ("id", "category", "text", "mandatory", "source_reference")


class PipelineSerializer(serializers.Serializer):
    pipeline = serializers.ChoiceField(choices=CompanyTenderState.Pipeline.choices)
    notes = serializers.CharField(required=False, allow_blank=True)


class FeedbackSerializer(serializers.Serializer):
    feedback = serializers.ChoiceField(choices=CompanyTenderState.Feedback.choices)
