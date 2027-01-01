import csv
import io

from django.http import HttpResponse
from rest_framework import mixins, serializers, viewsets
from rest_framework.decorators import action
from rest_framework.exceptions import NotFound, PermissionDenied, ValidationError
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from django.conf import settings
from django.utils import timezone
from rest_framework.parsers import FormParser, MultiPartParser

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


def ppt_text_for(analysis):
    """Texto del PPT: primero el que subió el usuario al análisis; si no, el del pliego."""
    if analysis.ppt_text:
        return analysis.ppt_text
    parts = [
        d.extracted_text for d in analysis.tender.documents.filter(doc_type="ppt")
        if d.extracted_text and d.extracted_text.strip()
    ]
    return "\n\n".join(parts).strip()


def ai_active_for(company):
    """Indica si la empresa tiene una IA utilizable configurada."""
    from apps.companies.ai import resolve_config
    cfg = resolve_config(company)
    return cfg["enabled"], cfg["provider"]


class TenderAnalysisSerializer(serializers.ModelSerializer):
    items = ChecklistItemSerializer(many=True, read_only=True)
    tasks = AnalysisTaskSerializer(many=True, read_only=True)
    has_ppt = serializers.SerializerMethodField()
    ai_active = serializers.SerializerMethodField()
    needs_ppt = serializers.SerializerMethodField()

    class Meta:
        model = TenderAnalysis
        fields = ["id", "tender", "status", "provider", "created_at", "items", "tasks",
                  "has_ppt", "ai_active", "needs_ppt", "ppt_name"]
        read_only_fields = ["status", "provider", "created_at", "has_ppt", "ai_active",
                            "needs_ppt", "ppt_name"]

    def _has_ppt(self, obj):
        return bool(ppt_text_for(obj))

    def get_has_ppt(self, obj):
        return self._has_ppt(obj)

    def get_ai_active(self, obj):
        return ai_active_for(obj.company)[0]

    def get_needs_ppt(self, obj):
        return self.get_ai_active(obj) and not self._has_ppt(obj)


def _company_from_header(request):
    raw = request.headers.get("X-Company-Id")
    if not raw or not raw.isdigit():
        raise ValidationError({"X-Company-Id": ["Indique la empresa activa."]})
    if int(raw) not in set(user_company_ids(request.user)):
        raise PermissionDenied("No tiene acceso a esta empresa.")
    return Company.objects.get(pk=int(raw))


class TenderAnalysisViewSet(mixins.ListModelMixin, mixins.RetrieveModelMixin,
                            mixins.CreateModelMixin, mixins.DestroyModelMixin,
                            viewsets.GenericViewSet):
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
        active, provider_name = ai_active_for(company)
        analysis = serializer.save(company=company, created_by=self.request.user,
                                   status=TenderAnalysis.Status.READY,
                                   provider=provider_name if active else "mock")
        for req in tender.requirements.all():
            ChecklistItem.objects.create(analysis=analysis, requirement=req)
        for crit in tender.criteria.all():
            ChecklistItem.objects.create(analysis=analysis, criterion=crit)
        audit(self.request.user, "analysis.created", company=company, target=analysis.id)

    def perform_destroy(self, instance):
        if not can_edit_company(self.request.user, instance.company):
            raise PermissionDenied("Sin permiso para eliminar este análisis.")
        company = instance.company
        analysis_id = instance.id
        audit(self.request.user, "analysis.deleted", company=company, target=analysis_id)
        instance.delete()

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
        """Resumen de la licitación redactado con la IA y el contexto de la empresa.

        Si no hay IA configurada, devuelve un resumen de demo con los datos del pliego.
        """
        from apps.companies.ai import company_context, generate

        analysis = self.get_object()
        tender = analysis.tender
        active, provider_name = ai_active_for(analysis.company)
        ppt_text = ppt_text_for(analysis)
        req_count = tender.requirements.count()
        crit_count = tender.criteria.count()
        if not active:
            text = (
                f"[DEMO] {tender.title}. "
                f"Requisitos detectados: {req_count}. Criterios de adjudicación: {crit_count}. "
                "La IA no está activa. Configure su IA en Mi empresa o suba la información de su "
                "empresa para generar un resumen real. Revise el pliego original antes de presentar la oferta."
            )
            return Response({"provider": "mock", "demo": True, "ai_active": False,
                             "needs_ppt": False, "has_ppt": bool(ppt_text), "summary": text})
        if not ppt_text:
            return Response({
                "provider": provider_name, "demo": False, "ai_active": True,
                "needs_ppt": True, "has_ppt": False, "summary": "",
                "message": "La IA necesita el PPT (pliego de prescripciones técnicas) para analizar. "
                           "Súbalo en PDF, DOCX, TXT o MD.",
            })
        context = company_context(analysis.company)
        requirements = "\n".join(f"- {r.text}" for r in tender.requirements.all()[:30])
        criteria = "\n".join(f"- {c.name} ({c.max_points} puntos)" for c in tender.criteria.all()[:30])
        system = (
            "Eres un analista de licitaciones públicas en España. Redacta un resumen breve en "
            "español para la empresa, sin inventar datos. Indica si encaja con su perfil, "
            "requisitos clave y puntos a revisar."
        )
        user = (
            f"LICITACIÓN: {tender.title}\n{ tender.description or '' }\n"
            f"REQUISITOS:\n{requirements or 'No constan.'}\nCRITERIOS:\n{criteria or 'No constan.'}\n\n"
            f"PPT (PLIEGO DE PRESCRIPCIONES TÉCNICAS):\n{ppt_text[:12000]}\n\n"
            f"PERFIL DE LA EMPRESA:\n{context or 'Sin información de empresa.'}"
        )
        text, provider = generate(system, user, analysis.company, max_tokens=700)
        if text:
            return Response({"provider": provider, "demo": False, "ai_active": True,
                             "needs_ppt": False, "has_ppt": True, "summary": text})
        text = (
            f"[DEMO] {tender.title}. "
            f"Requisitos detectados: {req_count}. Criterios de adjudicación: {crit_count}. "
            "No se pudo usar la IA. Revise la configuración de IA y el pliego original antes de presentar la oferta."
        )
        return Response({"provider": "mock", "demo": True, "ai_active": True,
                         "needs_ppt": False, "has_ppt": True, "summary": text})

    @action(detail=True, methods=["post"], url_path="ppt",
            parser_classes=[MultiPartParser, FormParser])
    def upload_ppt(self, request, pk=None):
        """Sube el PPT del análisis. Requiere la IA activa. Extrae el texto para la IA."""
        from apps.companies.summary import extract_text

        analysis = self.get_object()
        self._edit_check(analysis)
        active, provider_name = ai_active_for(analysis.company)
        if not active:
            return Response({"error": {"code": "ai_inactive",
                                       "message": "La IA no está activa. Actívela en Mi empresa para usar el PPT.",
                                       "details": None}}, status=400)
        f = request.FILES.get("file")
        if f is None:
            return Response({"error": {"code": "no_file", "message": "Falta el archivo del PPT.",
                                       "details": None}}, status=400)
        if f.size > settings.MAX_UPLOAD_MB * 1024 * 1024:
            return Response({"error": {"code": "too_big", "message": "El archivo es demasiado grande.",
                                       "details": None}}, status=400)
        try:
            text = extract_text(f.name, f.read())
        except ValueError as exc:
            return Response({"error": {"code": "bad_format", "message": str(exc), "details": None}},
                            status=400)
        except Exception:
            return Response({"error": {"code": "unreadable", "message": "No se pudo leer el archivo.",
                                       "details": None}}, status=400)
        text = (text or "").strip()
        if not text:
            return Response({"error": {"code": "empty", "message": "El PPT no contiene texto legible.",
                                       "details": None}}, status=400)
        analysis.ppt_file = f
        analysis.ppt_name = f.name[:255]
        analysis.ppt_text = text
        analysis.ppt_uploaded_at = timezone.now()
        analysis.provider = provider_name
        analysis.save(update_fields=["ppt_file", "ppt_name", "ppt_text", "ppt_uploaded_at",
                                     "provider"])
        audit(request.user, "analysis.ppt_uploaded", company=analysis.company, target=analysis.id)
        return Response({"ppt_name": analysis.ppt_name, "words": len(text.split()),
                         "has_ppt": True, "needs_ppt": False, "ai_active": True,
                         "provider": provider_name})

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

    def _submission_response(self, analysis):
        data = analysis.submission if isinstance(analysis.submission, dict) else {}
        return Response({
            "provider": data.get("provider") or "mock",
            "checklist": data.get("checklist") or [],
            "documents": data.get("documents") or [],
            "generated_at": analysis.submission_generated_at,
            "ai_active": ai_active_for(analysis.company)[0],
            "has_ppt": bool(ppt_text_for(analysis)),
        })

    @action(detail=True, methods=["get", "patch"], url_path="submission")
    def submission(self, request, pk=None):
        """Documentación para presentarse: checklist y borradores guardados."""
        analysis = self.get_object()
        if request.method == "PATCH":
            self._edit_check(analysis)
            data = analysis.submission if isinstance(analysis.submission, dict) else {}
            body = request.data if isinstance(request.data, dict) else {}
            if "checklist" in body and isinstance(body["checklist"], list):
                data["checklist"] = [str(c) for c in body["checklist"] if str(c).strip()]
            if "documents" in body and isinstance(body["documents"], list):
                data["documents"] = [
                    {"title": str(d.get("title") or "Documento"), "content": str(d.get("content") or "")}
                    for d in body["documents"] if isinstance(d, dict)
                ]
            analysis.submission = data
            analysis.save(update_fields=["submission"])
        return self._submission_response(analysis)

    @action(detail=True, methods=["post"], url_path="submission/generate")
    def generate_submission(self, request, pk=None):
        """Genera con IA la documentación para presentarse a la licitación."""
        from .submission import _local_draft, generate_submission

        analysis = self.get_object()
        self._edit_check(analysis)
        result = generate_submission(analysis)
        if result is None:
            # Sin PPT o sin respuesta de la IA: borrador local con los datos del pliego.
            active, _ = ai_active_for(analysis.company)
            result = _local_draft(analysis) if (not active or ppt_text_for(analysis)) else {
                "provider": "mock", "checklist": [], "documents": [],
            }
        analysis.submission = result
        analysis.submission_generated_at = timezone.now()
        analysis.save(update_fields=["submission", "submission_generated_at"])
        audit(request.user, "analysis.submission_generated", company=analysis.company, target=analysis.id)
        return self._submission_response(analysis)

    @action(detail=True, methods=["get"], url_path="submission/export.docx")
    def export_submission_docx(self, request, pk=None):
        """Descarga la documentación para presentarse en Word (.docx)."""
        from docx import Document

        analysis = self.get_object()
        data = analysis.submission if isinstance(analysis.submission, dict) else {}
        doc = Document()
        doc.add_heading(f"Documentación para presentarse: {analysis.tender.title}", level=0)
        if data.get("checklist"):
            doc.add_heading("Lista de comprobación", level=1)
            for item in data["checklist"]:
                doc.add_paragraph(str(item), style="List Bullet")
        for d in data.get("documents") or []:
            doc.add_heading(str(d.get("title") or "Documento"), level=1)
            doc.add_paragraph(str(d.get("content") or ""))
        buf = io.BytesIO()
        doc.save(buf)
        response = HttpResponse(
            buf.getvalue(),
            content_type="application/vnd.openxmlformats-officedocument.wordprocessingml.document",
        )
        response["Content-Disposition"] = f'attachment; filename="documentacion-presentarse-{analysis.id}.docx"'
        return response

    @action(detail=True, methods=["get"], url_path="submission/export.pdf")
    def export_submission_pdf(self, request, pk=None):
        """Descarga la documentación para presentarse en PDF (texto)."""
        from apps.technical_memories.pdf import build_pdf

        analysis = self.get_object()
        data = analysis.submission if isinstance(analysis.submission, dict) else {}
        sections = [("Lista de comprobación", "\n".join(f"- {c}" for c in data.get("checklist") or []))]
        for d in data.get("documents") or []:
            sections.append((str(d.get("title") or "Documento"), str(d.get("content") or "")))
        pdf = build_pdf(f"Documentación para presentarse: {analysis.tender.title}", sections)
        response = HttpResponse(pdf, content_type="application/pdf")
        response["Content-Disposition"] = f'attachment; filename="documentacion-presentarse-{analysis.id}.pdf"'
        return response
