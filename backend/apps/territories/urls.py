from django.urls import path

from .views import (
    AuthorityViewSet,
    AutonomousCommunityViewSet,
    IslandViewSet,
    MunicipalityViewSet,
    ProvinceViewSet,
)

urlpatterns = [
    path("territories/autonomous-communities/",
         AutonomousCommunityViewSet.as_view({"get": "list"}), name="territory-communities"),
    path("territories/provinces/", ProvinceViewSet.as_view({"get": "list"}), name="territory-provinces"),
    path("territories/islands/", IslandViewSet.as_view({"get": "list"}), name="territory-islands"),
    path("territories/municipalities/", MunicipalityViewSet.as_view({"get": "list"}),
         name="territory-municipalities"),
    path("authorities/", AuthorityViewSet.as_view({"get": "list"}), name="authorities"),
]
