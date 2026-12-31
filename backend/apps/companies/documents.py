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
from .summary import extract_text

ALLOWED_EXTENSIONS = {".pdf", ".docx", ".xlsx", ".png", ".jpg", ".jpeg", ".md", ".txt"}


class CompanyDocumentSerializer(serializers.ModelSerializer):
    class Meta:
        model = CompanyDocument
        fields = (
            "id", "name", "file", "doc_type", "description", "valid_until", "version", "tags",
            "ai_usage_allowed", "extraction_status", "created_at", "updated_at",
        )
        read_only_fields = ("id", "version", "extraction_status", "created_at", "updated_at")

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
        uploaded = serializer.validated_data.get("file")
        doc = serializer.save(company=company, uploaded_by=self.request.user)
        # Extrae el texto de los formatos legibles para usarlo en el análisis y la memoria.
        filename = uploaded.name if uploaded is not None else doc.file.name
        ext = os.path.splitext(filename)[1].lower()
        if uploaded is not None and ext in (".md", ".txt", ".pdf", ".docx"):
            try:
                uploaded.seek(0)
                doc.extracted_text = extract_text(os.path.basename(filename), uploaded.read())
                doc.extraction_status = "done"
            except Exception:
                doc.extraction_status = "error"
            doc.save(update_fields=["extracted_text", "extraction_status"])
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
        ext = os.path.splitext(doc.file.name)[1].lower()
        if ext in (".md", ".txt", ".pdf", ".docx"):
            try:
                doc.file.seek(0)
                doc.extracted_text = extract_text(os.path.basename(doc.file.name), doc.file.read())
                doc.extraction_status = "done"
            except Exception:
                doc.extraction_status = "error"
        else:
            doc.extraction_status = "pending"
        doc.save(update_fields=["extracted_text", "extraction_status"])
        return Response(CompanyDocumentSerializer(doc).data, status=status.HTTP_202_ACCEPTED)
