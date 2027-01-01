from django.urls import path
from rest_framework.routers import DefaultRouter

from .documents import CompanyDocumentViewSet
from .mcp import McpView
from .views import AcceptInvitationView, CompanyViewSet

router = DefaultRouter()
router.register("companies", CompanyViewSet, basename="company")

doc_list = CompanyDocumentViewSet.as_view({"get": "list", "post": "create"})
doc_detail = CompanyDocumentViewSet.as_view(
    {"get": "retrieve", "patch": "partial_update", "put": "update", "delete": "destroy"}
)
doc_reindex = CompanyDocumentViewSet.as_view({"post": "reindex"})
doc_review = CompanyDocumentViewSet.as_view({"post": "review"})

urlpatterns = router.urls + [
    path("mcp/", McpView.as_view(), name="mcp"),
    path("companies/<int:company_pk>/documents/", doc_list, name="company-document-list"),
    path("companies/<int:company_pk>/documents/<int:pk>/", doc_detail, name="company-document-detail"),
    path("companies/<int:company_pk>/documents/<int:pk>/reindex/", doc_reindex, name="company-document-reindex"),
    path("companies/<int:company_pk>/documents/<int:pk>/review/", doc_review, name="company-document-review"),
    path("companies/<int:company_pk>/invitation/accept/", AcceptInvitationView.as_view(), name="company-invitation-accept"),
]
