from django.db.models import Prefetch
from django.shortcuts import get_object_or_404
from django_filters.rest_framework import DjangoFilterBackend
from rest_framework import mixins, status, viewsets
from rest_framework.decorators import action
from rest_framework.exceptions import NotFound, PermissionDenied, ValidationError
from rest_framework.permissions import AllowAny, IsAuthenticated
from rest_framework.response import Response

from apps.audit.services import audit
from apps.companies.models import Company
from apps.companies.permissions import membership_for, user_company_ids

from .filters import TenderFilter
from .models import CompanyTenderState, Source, Tender
from .serializers import (
    FeedbackSerializer,
    PipelineSerializer,
    TenderCriterionSerializer,
    TenderDetailSerializer,
    TenderDocumentSerializer,
    TenderEventSerializer,
    TenderListSerializer,
    TenderRequirementSerializer,
)

ORDERING_MAP = {
    "deadline": "submission_deadline",
    "-deadline": "-submission_deadline",
    "published": "-published_at",
    "budget_desc": "-budget_without_tax",
    "budget_asc": "budget_without_tax",
}


def active_company(request):
    """Empresa activa: cabecera X-Company-Id. Debe ser una membresía activa del usuario."""
    raw = request.headers.get("X-Company-Id")
    if not raw:
        return None
    try:
        company_id = int(raw)
    except ValueError:
        raise ValidationError({"X-Company-Id": ["Debe ser numérico."]})
    if company_id not in set(user_company_ids(request.user)):
        raise PermissionDenied("No tiene acceso a esta empresa.")
    return Company.objects.get(id=company_id)


class TenderViewSet(mixins.ListModelMixin, mixins.RetrieveModelMixin, viewsets.GenericViewSet):
    filter_backends = [DjangoFilterBackend]
    filterset_class = TenderFilter
    throttle_scope = "public"

    def get_permissions(self):
        # Lectura pública (spec 18.1). Acciones de empresa exigen sesión.
        if self.action in ("list", "retrieve"):
            return [AllowAny()]
        return [IsAuthenticated()]

    def initial(self, request, *args, **kwargs):
        super().initial(request, *args, **kwargs)
        request.active_company = active_company(request) if request.user.is_authenticated else None

    def get_serializer_class(self):
        return TenderListSerializer if self.action == "list" else TenderDetailSerializer

    def get_queryset(self):
        # Los datos demo (source=seed) no se muestran como licitaciones reales.
        qs = Tender.objects.select_related("authority").exclude(source=Source.SEED)
        company = self.request.active_company
        if company is not None:
            qs = qs.prefetch_related(
                Prefetch("company_states", queryset=CompanyTenderState.objects.filter(company=company))
            )
        if self.action == "list":
            sort = self.request.query_params.get("ordering", "deadline")
            qs = qs.order_by(ORDERING_MAP.get(sort, "submission_deadline"), "id")
        return qs

    def _company_or_400(self):
        company = self.request.active_company
        if company is None:
            raise ValidationError({"X-Company-Id": ["Cabecera requerida para esta acción."]})
        return company

    def _can_write(self, company):
        m = membership_for(self.request.user, company)
        return bool(m and m.role != "read_only")

    def _state(self, tender, company):
        state, _ = CompanyTenderState.objects.get_or_create(company=company, tender=tender)
        return state

    @action(detail=True, methods=["get"])
    def documents(self, request, pk=None):
        tender = self.get_object()
        return Response(TenderDocumentSerializer(tender.documents.all(), many=True).data)

    @action(detail=True, methods=["get"])
    def events(self, request, pk=None):
        tender = self.get_object()
        return Response(TenderEventSerializer(tender.events.all(), many=True).data)

    @action(detail=True, methods=["get"])
    def criteria(self, request, pk=None):
        tender = self.get_object()
        return Response(TenderCriterionSerializer(tender.criteria.all(), many=True).data)

    @action(detail=True, methods=["get"])
    def requirements(self, request, pk=None):
        tender = self.get_object()
        return Response(TenderRequirementSerializer(tender.requirements.all(), many=True).data)

    @action(detail=True, methods=["get"])
    def similar(self, request, pk=None):
        tender = self.get_object()
        qs = (Tender.objects.filter(cpv_main=tender.cpv_main, status=tender.status)
              .exclude(id=tender.id).select_related("authority")[:5])
        return Response(TenderListSerializer(qs, many=True, context={"request": request}).data)

    @action(detail=True, methods=["post", "delete"])
    def save(self, request, pk=None):
        tender = self.get_object()
        company = self._company_or_400()
        if not self._can_write(company):
            raise PermissionDenied("Sin permiso para guardar licitaciones.")
        state = self._state(tender, company)
        state.saved = request.method == "POST"
        state.save(update_fields=["saved", "updated_at"])
        audit(request.user, "tender.saved" if state.saved else "tender.unsaved", company=company, target=tender.id)
        return Response({"saved": state.saved})

    @action(detail=True, methods=["post", "delete"])
    def discard(self, request, pk=None):
        tender = self.get_object()
        company = self._company_or_400()
        if not self._can_write(company):
            raise PermissionDenied("Sin permiso para descartar licitaciones.")
        state = self._state(tender, company)
        state.discarded = request.method == "POST"
        if state.discarded:
            state.pipeline = CompanyTenderState.Pipeline.DISCARDED
        elif state.pipeline == CompanyTenderState.Pipeline.DISCARDED:
            state.pipeline = CompanyTenderState.Pipeline.NONE
        state.save(update_fields=["discarded", "pipeline", "updated_at"])
        audit(request.user, "tender.discarded" if state.discarded else "tender.restored",
              company=company, target=tender.id)
        return Response({"discarded": state.discarded, "pipeline": state.pipeline})

    @action(detail=True, methods=["post"])
    def feedback(self, request, pk=None):
        tender = self.get_object()
        company = self._company_or_400()
        if not self._can_write(company):
            raise PermissionDenied("Sin permiso para valorar licitaciones.")
        ser = FeedbackSerializer(data=request.data)
        ser.is_valid(raise_exception=True)
        state = self._state(tender, company)
        state.feedback = ser.validated_data["feedback"]
        state.save(update_fields=["feedback", "updated_at"])
        return Response({"feedback": state.feedback})

    @action(detail=True, methods=["patch"])
    def pipeline(self, request, pk=None):
        tender = self.get_object()
        company = self._company_or_400()
        if not self._can_write(company):
            raise PermissionDenied("Sin permiso para cambiar el pipeline.")
        ser = PipelineSerializer(data=request.data)
        ser.is_valid(raise_exception=True)
        state = self._state(tender, company)
        state.pipeline = ser.validated_data["pipeline"]
        if "notes" in ser.validated_data:
            state.notes = ser.validated_data["notes"]
        state.save(update_fields=["pipeline", "notes", "updated_at"])
        return Response({"pipeline": state.pipeline, "notes": state.notes})
