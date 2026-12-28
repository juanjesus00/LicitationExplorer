from django.urls import path

from .views import ImportTendersView, RunDetailView, RunListView

urlpatterns = [
    path("admin/tenders/import/", ImportTendersView.as_view(), name="admin-tenders-import"),
    path("admin/ingestion/runs/", RunListView.as_view(), name="admin-ingestion-runs"),
    path("admin/ingestion/runs/<int:pk>/", RunDetailView.as_view(), name="admin-ingestion-run"),
]
