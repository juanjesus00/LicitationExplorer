import io

from django.http import HttpResponse
from docx import Document
from rest_framework import serializers, viewsets
from rest_framework.decorators import action
from rest_framework.exceptions import PermissionDenied, ValidationError
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response

from apps.analysis.models import TenderAnalysis
from apps.companies.permissions import can_edit_company, user_company_ids

from .models import MemorySection, MemoryVersion, TechnicalMemory
from .pdf import build_pdf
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

    @action(detail=False, methods=["post"], url_path=r"sections/(?P<section_pk>\d+)/import")
    def import_text(self, request, analysis_pk=None, section_pk=None):
        """Añade texto de un .txt o .md subido por el usuario a una sección."""
        analysis = self._analysis(request, analysis_pk)
        self._edit(request, analysis)
        memory = ensure_memory(analysis)
        section = memory.sections.filter(pk=section_pk).first()
        if section is None:
            raise ValidationError({"section": ["No existe."]})
        upload = request.FILES.get("file")
        if upload is None:
            raise ValidationError({"file": ["Suba un archivo .txt o .md."]})
        if not upload.name.lower().endswith((".txt", ".md")):
            raise ValidationError({"file": ["Solo se admiten archivos .txt o .md."]})
        if upload.size > 512 * 1024:
            raise ValidationError({"file": ["El archivo supera 512 KB."]})
        text = upload.read().decode("utf-8", errors="replace").strip()
        content = f"{section.content}\n\n{text}".strip() if section.content else text
        save_content(section, content, request.user)
        check_claims(section, analysis.company)
        return Response(MemorySectionSerializer(section).data)

    @action(detail=False, methods=["post"], url_path="generate")
    def generate_ai(self, request, analysis_pk=None):
        """Redacta las secciones de la memoria con la IA usando el contexto de la empresa."""
        import json
        import re

        from apps.companies.ai import company_context, generate

        analysis = self._analysis(request, analysis_pk)
        self._edit(request, analysis)
        memory = ensure_memory(analysis)
        sections = list(memory.sections.all())
        if not sections:
            raise ValidationError({"sections": ["No hay secciones para generar."]})
        tender = analysis.tender
        context = company_context(analysis.company)
        titles = [s.title for s in sections]
        system = (
            "Eres un redactor técnico de licitaciones públicas en España. Escribe en español, "
            "con lenguaje claro y profesional. No inventes datos que no estén en el contexto de "
            "la empresa. Responde solo con JSON válido."
        )
        user = (
            "Redacta el contenido de cada sección de la memoria técnica. Devuelve un JSON con "
            "clave = título exacto de la sección y valor = texto redactado.\n\n"
            f"LICITACIÓN: {tender.title}\n{tender.description or ''}\n\n"
            f"SECCIONES: {json.dumps(titles, ensure_ascii=False)}\n\n"
            f"PERFIL DE LA EMPRESA:\n{context or 'Sin información de empresa.'}"
        )
        text, provider = generate(system, user, analysis.company, max_tokens=3000)
        generated = {}
        if text:
            clean = re.sub(r"^```(?:json)?\s*|\s*```$", "", text.strip(), flags=re.S)
            try:
                raw = json.loads(clean)
                if isinstance(raw, dict):
                    generated = {str(k): str(v) for k, v in raw.items()}
            except (ValueError, TypeError):
                generated = {}
        fallback = (analysis.company.ai_profile or {}).get("summary") or analysis.company.profile_summary or ""
        count = 0
        for section in sections:
            content = generated.get(section.title)
            if not content:
                if provider != "mock" and text and len(sections) == 1:
                    content = text
                else:
                    content = (
                        f"{section.title}.\n\n"
                        f"{fallback or 'Añada la información de su empresa y configure su IA para redactar esta sección.'}"
                    )
            save_content(section, content.strip(), request.user)
            check_claims(section, analysis.company)
            count += 1
        return Response({"provider": provider, "generated": count})

    @action(detail=False, methods=["get"], url_path="export.pdf")
    def export_pdf(self, request, analysis_pk=None):
        """Descarga la memoria técnica completa en PDF (texto)."""
        analysis = self._analysis(request, analysis_pk)
        memory = ensure_memory(analysis)
        sections = [(s.title, s.content) for s in memory.sections.all()]
        data = build_pdf(memory.title or f"Memoria técnica: {analysis.tender.title}", sections)
        response = HttpResponse(data, content_type="application/pdf")
        response["Content-Disposition"] = f'attachment; filename="memoria-tecnica-{analysis.id}.pdf"'
        return response

    @action(detail=False, methods=["get"], url_path="export.docx")
    def export_docx(self, request, analysis_pk=None):
        """Descarga la memoria técnica completa en formato Word (.docx)."""
        analysis = self._analysis(request, analysis_pk)
        memory = ensure_memory(analysis)
        doc = Document()
        doc.add_heading(memory.title or f"Memoria técnica: {analysis.tender.title}", level=0)
        for section in memory.sections.all():
            doc.add_heading(section.title, level=1)
            doc.add_paragraph(section.content or "(Sin contenido)")
        buf = io.BytesIO()
        doc.save(buf)
        response = HttpResponse(
            buf.getvalue(),
            content_type="application/vnd.openxmlformats-officedocument.wordprocessingml.document",
        )
        response["Content-Disposition"] = f'attachment; filename="memoria-tecnica-{analysis.id}.docx"'
        return response

    @action(detail=False, methods=["get"], url_path=r"sections/(?P<section_pk>\d+)/versions")
    def versions(self, request, analysis_pk=None, section_pk=None):
        analysis = self._analysis(request, analysis_pk)
        memory = ensure_memory(analysis)
        section = memory.sections.filter(pk=section_pk).first()
        if section is None:
            raise ValidationError({"section": ["No existe."]})
        return Response(MemoryVersionSerializer(section.versions.all()[:50], many=True).data)
