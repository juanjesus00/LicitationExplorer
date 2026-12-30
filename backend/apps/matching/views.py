from datetime import timedelta

from django.utils import timezone
from rest_framework import generics
from rest_framework.exceptions import NotFound, PermissionDenied, ValidationError
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView

from apps.alerts.models import Notification
from apps.companies.models import Company
from apps.companies.permissions import can_edit_company, user_company_ids
from apps.tenders.models import CompanyTenderState, Tender

from .models import TenderMatch
from .serializers import TenderMatchSerializer
from .services import RADAR_STATUSES, REAL_SOURCES, recalculate

HIGH_FIT = 70


def _company(request, company_pk):
    if company_pk not in set(user_company_ids(request.user)):
        raise NotFound("Empresa no encontrada.")
    return Company.objects.get(pk=company_pk)


class RecommendationListView(generics.ListAPIView):
    permission_classes = [IsAuthenticated]
    serializer_class = TenderMatchSerializer

    def get_queryset(self):
        company = _company(self.request, self.kwargs["company_pk"])
        qs = (TenderMatch.objects.filter(company=company, tender__status__in=RADAR_STATUSES,
                                         tender__source__in=REAL_SOURCES)
              .select_related("tender", "tender__authority").order_by("-total", "id"))
        territory_params = (
            ("community", "tender__community_id"),
            ("province", "tender__province_id"),
            ("island", "tender__island_id"),
            ("municipality", "tender__municipality_id"),
        )
        for param, field in territory_params:
            raw = self.request.query_params.get(param)
            if raw:
                try:
                    qs = qs.filter(**{field: int(raw)})
                except ValueError:
                    raise ValidationError({param: ["Debe ser numérico."]})
        min_fit = self.request.query_params.get("min_fit")
        if min_fit is not None:
            try:
                qs = qs.filter(total__gte=int(min_fit))
            except ValueError:
                raise ValidationError({"min_fit": ["Debe ser numérico."]})
        return qs


class RecalculateView(APIView):
    permission_classes = [IsAuthenticated]

    def post(self, request, company_pk):
        company = _company(request, company_pk)
        if not can_edit_company(request.user, company):
            raise PermissionDenied("Sin permiso para recalcular el radar.")
        count = recalculate(company)
        return Response({"calculated": count})


class DashboardView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request, company_pk):
        company = _company(request, company_pk)
        now = timezone.now()
        open_qs = Tender.objects.filter(status__in=RADAR_STATUSES, source__in=REAL_SOURCES)
        states = CompanyTenderState.objects.filter(company=company)
        matches = TenderMatch.objects.filter(company=company, tender__status__in=RADAR_STATUSES,
                                             tender__source__in=REAL_SOURCES)
        closing = open_qs.filter(submission_deadline__gte=now, submission_deadline__lte=now + timedelta(days=7))
        return Response({
            "radar_total": matches.count(),
            "high_fit": matches.filter(total__gte=HIGH_FIT).count(),
            "closing_soon": closing.count(),
            "saved": states.filter(saved=True).count(),
            "pipeline": {k: states.filter(pipeline=k).count() for k, _ in CompanyTenderState.Pipeline.choices},
            "unread_notifications": Notification.objects.filter(
                user=request.user, company=company, read_at__isnull=True).count(),
            "radar_needs_update": company.radar_needs_update,
        })
