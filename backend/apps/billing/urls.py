from django.urls import path

from .views import KanbanView, PlansView, SubscriptionView

urlpatterns = [
    path("billing/plans/", PlansView.as_view(), name="billing-plans"),
    path("companies/<int:company_pk>/subscription/", SubscriptionView.as_view(), name="company-subscription"),
    path("companies/<int:company_pk>/kanban/", KanbanView.as_view(), name="company-kanban"),
]
