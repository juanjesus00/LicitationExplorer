from rest_framework import serializers

from .models import Alert, AlertDelivery, Notification


class AlertSerializer(serializers.ModelSerializer):
    class Meta:
        model = Alert
        fields = ["id", "name", "filters", "min_fit", "frequency", "channel", "mode",
                  "is_active", "last_run_at", "created_at", "updated_at"]
        read_only_fields = ["id", "is_active", "last_run_at", "created_at", "updated_at"]

    def validate_min_fit(self, value):
        if value > 100:
            raise serializers.ValidationError("Debe estar entre 0 y 100.")
        return value


class AlertDeliverySerializer(serializers.ModelSerializer):
    class Meta:
        model = AlertDelivery
        fields = ["id", "tender_ids", "channel", "sent_at"]


class NotificationSerializer(serializers.ModelSerializer):
    class Meta:
        model = Notification
        fields = ["id", "title", "body", "link", "read_at", "created_at"]
        read_only_fields = ["id", "title", "body", "link", "created_at"]
