from django.urls import path

from .views import DashboardView, RecalculateView, RecommendationListView

urlpatterns = [
    path("companies/<int:company_pk>/recommendations/", RecommendationListView.as_view(), name="recommendations"),
    path("companies/<int:company_pk>/recommendations/recalculate/", RecalculateView.as_view(), name="recalculate"),
    path("companies/<int:company_pk>/dashboard/", DashboardView.as_view(), name="dashboard"),
]
