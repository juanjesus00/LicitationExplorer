from django.urls import path
from rest_framework.routers import DefaultRouter

from .views import AlertViewSet, NotificationListView, NotificationReadView

router = DefaultRouter()
router.register("alerts", AlertViewSet, basename="alert")

urlpatterns = router.urls + [
    path("notifications/", NotificationListView.as_view(), name="notifications"),
    path("notifications/<int:pk>/read/", NotificationReadView.as_view(), name="notification-read"),
]
