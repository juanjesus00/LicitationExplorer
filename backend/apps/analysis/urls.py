from rest_framework.routers import DefaultRouter

from .views import TenderAnalysisViewSet

router = DefaultRouter()
router.register("analyses", TenderAnalysisViewSet, basename="analysis")

urlpatterns = router.urls
