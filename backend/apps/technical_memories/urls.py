from django.urls import path

from .views import TechnicalMemoryViewSet

memory_detail = TechnicalMemoryViewSet.as_view({"get": "retrieve"})
section_update = TechnicalMemoryViewSet.as_view({"patch": "section"})
section_versions = TechnicalMemoryViewSet.as_view({"get": "versions"})
section_import = TechnicalMemoryViewSet.as_view({"post": "import_text"})
memory_export_docx = TechnicalMemoryViewSet.as_view({"get": "export_docx"})
memory_export_pdf = TechnicalMemoryViewSet.as_view({"get": "export_pdf"})
memory_generate = TechnicalMemoryViewSet.as_view({"post": "generate_ai"})

urlpatterns = [
    path("analyses/<int:analysis_pk>/memory/", memory_detail, name="analysis-memory"),
    path("analyses/<int:analysis_pk>/memory/export.docx", memory_export_docx, name="analysis-memory-export-docx"),
    path("analyses/<int:analysis_pk>/memory/export.pdf", memory_export_pdf, name="analysis-memory-export-pdf"),
    path("analyses/<int:analysis_pk>/memory/generate/", memory_generate, name="analysis-memory-generate"),
    path("analyses/<int:analysis_pk>/memory/sections/<int:section_pk>/", section_update, name="memory-section"),
    path("analyses/<int:analysis_pk>/memory/sections/<int:section_pk>/versions/", section_versions,
         name="memory-section-versions"),
    path("analyses/<int:analysis_pk>/memory/sections/<int:section_pk>/import/", section_import,
         name="memory-section-import"),
]
