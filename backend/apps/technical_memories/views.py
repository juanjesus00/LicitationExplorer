from rest_framework import serializers, viewsets
from rest_framework.decorators import action
from rest_framework.exceptions import PermissionDenied, ValidationError
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response

from apps.analysis.models import TenderAnalysis
from apps.companies.permissions import can_edit_company, user_company_ids

from .models import MemorySection, MemoryVersion, TechnicalMemory
from .services import check_claims, ensure_memory, save_content


class MemoryVersionSerializer(serializers.ModelSerializer):
    class Meta:
        model = MemoryVersion
        fields = ["id", "content", "created_at"]


class MemorySectionSerializer(serializers.ModelSerializer):
    class Meta:
        model = MemorySection
        fields = ["id", "criterion", "title", "position", "content", "unverified_claims"]
        read_only_fields = ["criterion", "title", "position", "unverified_claims"]


class TechnicalMemorySerializer(serializers.ModelSerializer):
    sections = MemorySectionSerializer(many=True, read_only=True)

    class Meta:
        model = TechnicalMemory
        fields = ["id", "title", "updated_at", "sections"]


class TechnicalMemoryViewSet(viewsets.ViewSet):
    """/analyses/<id>/memory/: lectura y edición de la memoria de una análisis."""

    permission_classes = [IsAuthenticated]

    def _analysis(self, request, analysis_pk):
        analysis = TenderAnalysis.objects.filter(
            pk=analysis_pk, company_id__in=list(user_company_ids(request.user))).first()
        if analysis is None:
            raise PermissionDenied("Análisis no encontrado o sin acceso.")
        return analysis

    def _edit(self, request, analysis):
        if not can_edit_company(request.user, analysis.company):
            raise PermissionDenied("Sin permiso para editar la memoria.")

    def retrieve(self, request, analysis_pk=None):
        analysis = self._analysis(request, analysis_pk)
        memory = ensure_memory(analysis)
        return Response(TechnicalMemorySerializer(memory).data)

    @action(detail=False, methods=["patch"], url_path=r"sections/(?P<section_pk>\d+)")
    def section(self, request, analysis_pk=None, section_pk=None):
        analysis = self._analysis(request, analysis_pk)
        self._edit(request, analysis)
        memory = ensure_memory(analysis)
        section = memory.sections.filter(pk=section_pk).first()
        if section is None:
            raise ValidationError({"section": ["No existe."]})
        content = request.data.get("content", section.content)
        save_content(section, content, request.user)
        check_claims(section, analysis.company)
        return Response(MemorySectionSerializer(section).data)

    @action(detail=False, methods=["get"], url_path=r"sections/(?P<section_pk>\d+)/versions")
    def versions(self, request, analysis_pk=None, section_pk=None):
        analysis = self._analysis(request, analysis_pk)
        memory = ensure_memory(analysis)
        section = memory.sections.filter(pk=section_pk).first()
        if section is None:
            raise ValidationError({"section": ["No existe."]})
        return Response(MemoryVersionSerializer(section.versions.all()[:50], many=True).data)
