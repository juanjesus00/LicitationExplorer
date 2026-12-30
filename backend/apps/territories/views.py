from rest_framework import serializers, viewsets
from rest_framework.exceptions import ValidationError
from rest_framework.permissions import AllowAny
from rest_framework.response import Response
from rest_framework.views import APIView

from .models import AutonomousCommunity, ContractingAuthority, Island, Municipality, Province


class CommunitySerializer(serializers.ModelSerializer):
    class Meta:
        model = AutonomousCommunity
        fields = ("id", "name", "slug")


class ProvinceSerializer(serializers.ModelSerializer):
    class Meta:
        model = Province
        fields = ("id", "name", "slug", "community")


class IslandSerializer(serializers.ModelSerializer):
    class Meta:
        model = Island
        fields = ("id", "name", "slug", "province")


class MunicipalitySerializer(serializers.ModelSerializer):
    class Meta:
        model = Municipality
        fields = ("id", "name", "slug", "province", "island", "ine_code")


class AuthoritySerializer(serializers.ModelSerializer):
    class Meta:
        model = ContractingAuthority
        fields = (
            "id", "name", "type", "community", "province", "island", "municipality", "website",
            "contact_email", "contact_phone", "contracting_profile_url",
        )


def _int_param(request, name):
    raw = request.query_params.get(name)
    if raw in (None, ""):
        return None
    try:
        return int(raw)
    except ValueError:
        raise ValidationError({name: ["Debe ser un identificador numérico."]})


class _ReadOnly(viewsets.ReadOnlyModelViewSet):
    permission_classes = [AllowAny]
    throttle_scope = "public"
    pagination_class = None


class AutonomousCommunityViewSet(_ReadOnly):
    serializer_class = CommunitySerializer
    queryset = AutonomousCommunity.objects.all()


class ProvinceViewSet(_ReadOnly):
    serializer_class = ProvinceSerializer

    def get_queryset(self):
        qs = Province.objects.all()
        community = _int_param(self.request, "community")
        if community:
            qs = qs.filter(community_id=community)
        return qs


class IslandViewSet(_ReadOnly):
    serializer_class = IslandSerializer

    def get_queryset(self):
        qs = Island.objects.all()
        community = _int_param(self.request, "community")
        if community:
            qs = qs.filter(province__community_id=community)
        return qs


class MunicipalityViewSet(_ReadOnly):
    serializer_class = MunicipalitySerializer

    def get_queryset(self):
        qs = Municipality.objects.all()
        community = _int_param(self.request, "community")
        province = _int_param(self.request, "province")
        island = _int_param(self.request, "island")
        if community:
            qs = qs.filter(province__community_id=community)
        if province:
            qs = qs.filter(province_id=province)
        if island:
            qs = qs.filter(island_id=island)
        return qs


class AuthorityViewSet(_ReadOnly):
    serializer_class = AuthoritySerializer

    def get_queryset(self):
        qs = ContractingAuthority.objects.all()
        params = {
            "community": "community_id",
            "province": "province_id",
            "island": "island_id",
            "municipality": "municipality_id",
        }
        for param, field in params.items():
            value = _int_param(self.request, param)
            if value:
                qs = qs.filter(**{field: value})
        authority_type = self.request.query_params.get("type")
        if authority_type:
            qs = qs.filter(type=authority_type)
        return qs
