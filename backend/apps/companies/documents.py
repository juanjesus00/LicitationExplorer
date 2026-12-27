import os

from django.conf import settings
from rest_framework import mixins, serializers, status, viewsets
from rest_framework.decorators import action
from rest_framework.exceptions import PermissionDenied, ValidationError
from rest_framework.parsers import FormParser, MultiPartParser
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response

from apps.audit.services import audit

from .models import Company, CompanyDocument
from .permissions import can_edit_company, user_company_ids

ALLOWED_EXTENSIONS = {".pdf", ".docx", ".xlsx", ".png", ".jpg", ".jpeg"}


class CompanyDocumentSerializer(serializers.ModelSerializer):
    class Meta:
        model = CompanyDocument
        fields = (
            "id", "name", "file", "doc_type", "description", "valid_until", "version", "tags",
            "ai_usage_allowed", "extraction_status", "created_at", "updated_at",
        )
        read_only_fields = ("id", "file", "version", "extraction_status", "created_at", "updated_at")

    def validate_file(self, f):
        ext = os.path.splitext(f.name)[1].lower()
        if ext not in ALLOWED_EXTENSIONS:
            raise serializers.ValidationError("Tipo de archivo no permitido.")
        if f.size > settings.MAX_UPLOAD_MB * 1024 * 1024:
            raise serializers.ValidationError(f"El archivo supera {settings.MAX_UPLOAD_MB} MB.")
        return f


class CompanyDocumentViewSet(mixins.ListModelMixin, mixins.CreateModelMixin,
                             mixins.RetrieveModelMixin, mixins.UpdateModelMixin,
                             mixins.DestroyModelMixin, viewsets.GenericViewSet):
    serializer_class = CompanyDocumentSerializer
    permission_classes = [IsAuthenticated]
    parser_classes = [MultiPartParser, FormParser]
    throttle_scope = "upload"

    def get_company(self):
        company = Company.objects.filter(id=self.kwargs["company_pk"], id__in=user_company_ids(self.request.user)).first()
        if company is None:
            raise PermissionDenied("Empresa no encontrada o sin acceso.")
        return company

    def check_write(self, company):
        if not can_edit_company(self.request.user, company):
            raise PermissionDenied("Sin permiso para modificar documentos de esta empresa.")

    def get_queryset(self):
        return CompanyDocument.objects.filter(company=self.get_company())

    def perform_create(self, serializer):
        company = self.get_company()
        self.check_write(company)
        doc = serializer.save(company=company, uploaded_by=self.request.user)
        audit(self.request.user, "company_document.uploaded", company=company, target=doc.id)

    def perform_update(self, serializer):
        self.check_write(self.get_company())
        serializer.save()

    def perform_destroy(self, instance):
        self.check_write(instance.company)
        audit(self.request.user, "company_document.deleted", company=instance.company, target=instance.id)
        instance.delete()

    @action(detail=True, methods=["post"])
    def reindex(self, request, company_pk=None, pk=None):
        doc = self.get_object()
        self.check_write(doc.company)
        if not doc.ai_usage_allowed:
            raise ValidationError({"ai_usage_allowed": ["El documento no permite uso con IA."]})
        # Extracción de texto real: pendiente. Con el proveedor mock solo se marca en cola.
        doc.extraction_status = "pending"
        doc.save(update_fields=["extraction_status"])
        return Response(CompanyDocumentSerializer(doc).data, status=status.HTTP_202_ACCEPTED)
