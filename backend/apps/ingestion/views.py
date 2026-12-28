from rest_framework import generics, serializers
from rest_framework.exceptions import ValidationError
from rest_framework.permissions import BasePermission, IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView

from apps.audit.services import audit
from apps.tenders.models import Source

from .models import IngestionRun
from .tasks import import_tenders

MAX_IMPORT_BYTES = 5 * 1024 * 1024


class IsSuperAdmin(BasePermission):
    def has_permission(self, request, view):
        return bool(request.user and request.user.is_authenticated and request.user.is_superuser)


class RunSerializer(serializers.ModelSerializer):
    class Meta:
        model = IngestionRun
        fields = ["id", "source", "status", "created_count", "updated_count", "unchanged_count",
                  "error_count", "errors", "started_at", "finished_at"]


class ImportTendersView(APIView):
    """POST /admin/tenders/import/ con archivo CSV o JSON. Solo superadministradores."""

    permission_classes = [IsAuthenticated, IsSuperAdmin]

    def post(self, request):
        upload = request.FILES.get("file")
        if upload is None:
            raise ValidationError({"file": ["Adjunte un archivo CSV o JSON."]})
        if upload.size > MAX_IMPORT_BYTES:
            raise ValidationError({"file": ["El archivo supera 5 MB."]})
        name = upload.name.lower()
        if name.endswith(".csv"):
            fmt, source = "csv", Source.CSV
        elif name.endswith(".json"):
            fmt, source = "json", Source.JSON
        else:
            raise ValidationError({"file": ["Formato no admitido. Use .csv o .json."]})
        text = upload.read().decode("utf-8-sig")
        task = import_tenders.delay(text, fmt, source, request.user.id)
        audit(request.user, "ingestion.import", data={"format": fmt, "task_id": task.id})
        return Response({"task_id": task.id, "status": "queued"}, status=202)


class RunListView(generics.ListAPIView):
    permission_classes = [IsAuthenticated, IsSuperAdmin]
    serializer_class = RunSerializer
    queryset = IngestionRun.objects.all().order_by("-started_at", "id")


class RunDetailView(generics.RetrieveAPIView):
    permission_classes = [IsAuthenticated, IsSuperAdmin]
    serializer_class = RunSerializer
    queryset = IngestionRun.objects.all()
