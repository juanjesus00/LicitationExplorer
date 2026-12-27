from django.urls import include, path

urlpatterns = [
    path("", include("apps.accounts.urls")),
    path("", include("apps.companies.urls")),
    path("", include("apps.territories.urls")),
    path("", include("apps.tenders.urls")),
    path("", include("apps.matching.urls")),
    path("", include("apps.alerts.urls")),
    path("", include("apps.analysis.urls")),
    path("", include("apps.technical_memories.urls")),
    path("", include("apps.ingestion.urls")),
    path("", include("apps.billing.urls")),
]
