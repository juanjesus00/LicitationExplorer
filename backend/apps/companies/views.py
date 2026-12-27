from django.shortcuts import get_object_or_404
from rest_framework import mixins, status, viewsets
from rest_framework.decorators import action
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response

from apps.audit.services import audit

from .models import Company, CompanyMembership, CompanyRole
from .permissions import user_company_ids, can_edit_company
from .serializers import CompanySerializer, MembershipSerializer

ONBOARDING_STEPS = 7


class CompanyViewSet(mixins.ListModelMixin, mixins.CreateModelMixin,
                     mixins.RetrieveModelMixin, mixins.UpdateModelMixin, viewsets.GenericViewSet):
    serializer_class = CompanySerializer
    permission_classes = [IsAuthenticated]

    def get_queryset(self):
        return Company.objects.filter(id__in=user_company_ids(self.request.user))

    def perform_create(self, serializer):
        company = serializer.save(created_by=self.request.user)
        CompanyMembership.objects.create(user=self.request.user, company=company,
                                         role=CompanyRole.COMPANY_ADMIN, status="active")
        audit(self.request.user, "company.created", company=company)

    def perform_update(self, serializer):
        if not can_edit_company(self.request.user, serializer.instance):
            from rest_framework.exceptions import PermissionDenied
            raise PermissionDenied("Sin permiso para editar esta empresa.")
        serializer.save()

    @action(detail=True, methods=["get"], url_path="profile-completeness")
    def profile_completeness(self, request, pk=None):
        company = self.get_object()
        checks = {
            "Datos básicos": bool(company.tax_id and company.community and company.contact_email),
            "Actividad y CPV": bool(company.sectors and company.services and company.cpv_codes),
            "Territorio": bool(company.territories),
            "Capacidad y solvencia": bool(company.budget_min or company.budget_max or company.resources),
            "Preferencias": bool(company.preferred_contract_types),
            "Certificaciones": bool(company.certifications),
            "Base documental": company.documents.exists(),
        }
        done = sum(1 for v in checks.values() if v)
        return Response({
            "percent": round(done * 100 / len(checks)),
            "items": [{"label": k, "done": v} for k, v in checks.items()],
        })

    @action(detail=True, methods=["patch"], url_path=r"onboarding/step/(?P<step>[0-9]+)")
    def onboarding_step(self, request, pk=None, step=None):
        company = self.get_object()
        step_no = int(step)
        if not 1 <= step_no <= ONBOARDING_STEPS:
            return Response({"error": {"code": "invalid_step", "message": "Paso no válido."}},
                            status=status.HTTP_400_BAD_REQUEST)
        ser = CompanySerializer(company, data=request.data, partial=True)
        ser.is_valid(raise_exception=True)
        ser.save()
        company.onboarding_step = max(company.onboarding_step, min(step_no + 1, ONBOARDING_STEPS))
        company.save(update_fields=["onboarding_step"])
        return Response(CompanySerializer(company).data)

    @action(detail=True, methods=["post"])
    def onboarding(self, request, pk=None):
        company = self.get_object()
        company.onboarding_completed = True
        company.onboarding_step = ONBOARDING_STEPS
        company.radar_needs_update = True
        company.save(update_fields=["onboarding_completed", "onboarding_step", "radar_needs_update"])
        audit(request.user, "onboarding.completed", company=company)
        return Response(CompanySerializer(company).data)

    @action(detail=True, methods=["get"])
    def members(self, request, pk=None):
        company = self.get_object()
        qs = CompanyMembership.objects.filter(company=company).select_related("user")
        return Response(MembershipSerializer(qs, many=True).data)
