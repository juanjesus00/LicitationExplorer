from django.urls import path

from .views import TechnicalMemoryViewSet

memory_detail = TechnicalMemoryViewSet.as_view({"get": "retrieve"})
section_update = TechnicalMemoryViewSet.as_view({"patch": "section"})
section_versions = TechnicalMemoryViewSet.as_view({"get": "versions"})
section_import = TechnicalMemoryViewSet.as_view({"post": "import_text"})

urlpatterns = [
    path("analyses/<int:analysis_pk>/memory/", memory_detail, name="analysis-memory"),
    path("analyses/<int:analysis_pk>/memory/sections/<int:section_pk>/", section_update, name="memory-section"),
    path("analyses/<int:analysis_pk>/memory/sections/<int:section_pk>/versions/", section_versions,
         name="memory-section-versions"),
    path("analyses/<int:analysis_pk>/memory/sections/<int:section_pk>/import/", section_import,
         name="memory-section-import"),
]
