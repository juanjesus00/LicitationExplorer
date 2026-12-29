import csv
import io

from django.http import HttpResponse
from rest_framework import mixins, serializers, viewsets
from rest_framework.decorators import action
from rest_framework.exceptions import NotFound, PermissionDenied, ValidationError
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response

from apps.audit.services import audit
from apps.companies.models import Company
from apps.companies.permissions import can_edit_company, membership_for, user_company_ids
from apps.tenders.models import Tender

from .models import AnalysisTask, ChecklistItem, TenderAnalysis


class ChecklistItemSerializer(serializers.ModelSerializer):
    class Meta:
        model = ChecklistItem
        fields = ["id", "requirement", "criterion", "coverage", "notes", "evidence"]
        read_only_fields = ["requirement", "criterion"]


class AnalysisTaskSerializer(serializers.ModelSerializer):
    class Meta:
        model = AnalysisTask
        fields = ["id", "title", "done", "due_date", "assignee"]


class TenderAnalysisSerializer(serializers.ModelSerializer):
    items = ChecklistItemSerializer(many=True, read_only=True)
    tasks = AnalysisTaskSerializer(many=True, read_only=True)

    class Meta:
        model = TenderAnalysis
        fields = ["id", "tender", "status", "provider", "created_at", "items", "tasks"]
        read_only_fields = ["status", "provider", "created_at"]


def _company_from_header(request):
    raw = request.headers.get("X-Company-Id")
    if not raw or not raw.isdigit():
        raise ValidationError({"X-Company-Id": ["Indique la empresa activa."]})
    if int(raw) not in set(user_company_ids(request.user)):
        raise PermissionDenied("No tiene acceso a esta empresa.")
    return Company.objects.get(pk=int(raw))


class TenderAnalysisViewSet(mixins.ListModelMixin, mixins.RetrieveModelMixin,
                            mixins.CreateModelMixin, viewsets.GenericViewSet):
    """/analyses/: una análisis por empresa y licitación. Usa el proveedor mock."""

    permission_classes = [IsAuthenticated]
    serializer_class = TenderAnalysisSerializer

    def get_queryset(self):
        company_ids = list(user_company_ids(self.request.user))
        return TenderAnalysis.objects.filter(company_id__in=company_ids).prefetch_related("items", "tasks")

    def perform_create(self, serializer):
        company = _company_from_header(self.request)
        if not can_edit_company(self.request.user, company):
            raise PermissionDenied("Sin permiso para analizar licitaciones.")
        tender = serializer.validated_data["tender"]
        existing = TenderAnalysis.objects.filter(company=company, tender=tender).first()
        if existing:
            raise ValidationError({"tender": ["Ya existe un análisis para esta licitación."]})
        analysis = serializer.save(company=company, created_by=self.request.user,
                                   status=TenderAnalysis.Status.READY, provider="mock")
        for req in tender.requirements.all():
            ChecklistItem.objects.create(analysis=analysis, requirement=req)
        for crit in tender.criteria.all():
            ChecklistItem.objects.create(analysis=analysis, criterion=crit)
        audit(self.request.user, "analysis.created", company=company, target=analysis.id)

    def _edit_check(self, analysis):
        m = membership_for(self.request.user, analysis.company)
        if not m or not can_edit_company(self.request.user, analysis.company):
            raise PermissionDenied("Sin permiso para editar este análisis.")

    @action(detail=True, methods=["patch"], url_path=r"items/(?P<item_pk>\d+)")
    def update_item(self, request, pk=None, item_pk=None):
        analysis = self.get_object()
        self._edit_check(analysis)
        item = analysis.items.filter(pk=item_pk).first()
        if item is None:
            raise NotFound("Elemento no encontrado.")
        ser = ChecklistItemSerializer(item, data=request.data, partial=True)
        ser.is_valid(raise_exception=True)
        ser.save()
        return Response(ser.data)

    @action(detail=True, methods=["get"], url_path="summary", url_name="summary")
    def summary(self, request, pk=None):
        """Resumen de demo (proveedor mock). Sin IA real: usa los datos extraídos del pliego."""
        analysis = self.get_object()
        tender = analysis.tender
        req_count = tender.requirements.count()
        crit_count = tender.criteria.count()
        text = (
            f"[DEMO] {tender.title}. "
            f"Requisitos detectados: {req_count}. Criterios de adjudicación: {crit_count}. "
            "Revise el pliego original antes de presentar la oferta."
        )
        return Response({"provider": analysis.provider, "demo": True, "summary": text})

    @action(detail=True, methods=["get"], url_path="matrix.csv", url_name="matrix-csv")
    def matrix_csv(self, request, pk=None):
        """Exporta la matriz de cumplimiento a CSV (separador ;, UTF-8 con BOM para Excel)."""
        analysis = self.get_object()
        out = io.StringIO()
        writer = csv.writer(out, delimiter=";")
        writer.writerow(["Tipo", "Referencia", "Texto", "Cobertura", "Documento de evidencia", "Notas"])
        for item in analysis.items.select_related("requirement", "criterion", "evidence"):
            if item.requirement:
                kind, ref, text = "Requisito", item.requirement.source_reference, item.requirement.text
            else:
                kind, ref, text = "Criterio", item.criterion.source_reference, item.criterion.name
            writer.writerow([
                kind, ref, text, item.get_coverage_display(),
                item.evidence.title if item.evidence else "", item.notes,
            ])
        response = HttpResponse("\ufeff" + out.getvalue(), content_type="text/csv; charset=utf-8")
        response["Content-Disposition"] = f'attachment; filename="matriz-analisis-{analysis.id}.csv"'
        return response

    @action(detail=True, methods=["get", "post"], url_path="tasks", url_name="tasks")
    def task_list(self, request, pk=None):
        analysis = self.get_object()
        if request.method == "GET":
            return Response(AnalysisTaskSerializer(analysis.tasks.all(), many=True).data)
        self._edit_check(analysis)
        ser = AnalysisTaskSerializer(data=request.data)
        ser.is_valid(raise_exception=True)
        ser.save(analysis=analysis)
        return Response(ser.data, status=201)
