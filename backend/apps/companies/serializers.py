from rest_framework import serializers

from .models import Company, CompanyMembership

PROFILE_FIELDS = [
    "id", "name", "account_type", "legal_name", "tax_id", "website", "contact_email", "phone", "address",
    "community", "province", "island", "municipality", "founded_year", "employees",
    "annual_revenue_range", "description", "profile_summary", "ai_profile", "sectors", "services", "products",
    "positive_keywords", "negative_keywords", "cpv_codes", "territories", "max_travel_km",
    "excluded_authorities", "budget_min", "budget_max", "certifications", "resources",
    "experience", "preferred_contract_types", "min_days_to_prepare", "alert_frequency",
    "weights", "onboarding_step", "onboarding_completed", "radar_needs_update",
    "created_at", "updated_at",
]


class CompanySerializer(serializers.ModelSerializer):
    class Meta:
        model = Company
        fields = PROFILE_FIELDS
        read_only_fields = ("id", "account_type", "ai_profile", "onboarding_step", "onboarding_completed", "radar_needs_update",
                            "created_at", "updated_at")

    def update(self, instance, validated_data):
        instance = super().update(instance, validated_data)
        # Cualquier cambio relevante del perfil marca el radar para recalcular.
        if not instance.radar_needs_update:
            instance.radar_needs_update = True
            instance.save(update_fields=["radar_needs_update"])
        return instance


class MembershipSerializer(serializers.ModelSerializer):
    email = serializers.EmailField(source="user.email", read_only=True)
    name = serializers.CharField(source="user.first_name", read_only=True)

    class Meta:
        model = CompanyMembership
        fields = ("id", "email", "name", "role", "status", "invited_at", "accepted_at")
        read_only_fields = ("id", "status", "invited_at", "accepted_at")
