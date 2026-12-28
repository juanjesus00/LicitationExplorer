from rest_framework.exceptions import PermissionDenied, ValidationError
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView

from apps.audit.services import audit
from apps.companies.models import Company
from apps.companies.permissions import can_edit_company, user_company_ids
from apps.tenders.models import CompanyTenderState

from .models import PLANS
from .services import available_plans, plan_summary, subscription_for


def _company(request, company_pk):
    if company_pk not in set(user_company_ids(request.user)):
        raise PermissionDenied("Sin acceso a esta empresa.")
    return Company.objects.get(pk=company_pk)


class PlansView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request):
        return Response(available_plans())


class SubscriptionView(APIView):
    """GET: plan actual. POST: cambiar plan (pago simulado, sin cobro real)."""

    permission_classes = [IsAuthenticated]

    def get(self, request, company_pk):
        company = _company(request, company_pk)
        return Response(plan_summary(company))

    def post(self, request, company_pk):
        company = _company(request, company_pk)
        if not can_edit_company(request.user, company):
            raise PermissionDenied("Sin permiso para cambiar el plan.")
        plan = request.data.get("plan")
        if plan not in PLANS:
            raise ValidationError({"plan": ["Plan no válido."]})
        sub = subscription_for(company)
        sub.plan = plan
        sub.save(update_fields=["plan", "updated_at"])
        audit(request.user, "billing.plan_changed", company=company, data={"plan": plan})
        return Response(plan_summary(company))


STAGES = [
    ("studying", "En estudio"),
    ("preparing", "Preparando oferta"),
    ("submitted", "Presentada"),
]


class KanbanView(APIView):
    """Pipeline en columnas. Usa los mismos estados que el pipeline de licitaciones."""

    permission_classes = [IsAuthenticated]

    def get(self, request, company_pk):
        company = _company(request, company_pk)
        states = (CompanyTenderState.objects.filter(company=company, pipeline__in=[s for s, _ in STAGES])
                  .select_related("tender").order_by("-updated_at"))
        columns = []
        for code, label in STAGES:
            cards = [
                {"tender_id": s.tender_id, "title": s.tender.title,
                 "submission_deadline": s.tender.submission_deadline, "notes": s.notes}
                for s in states if s.pipeline == code
            ]
            columns.append({"stage": code, "label": label, "cards": cards})
        return Response({"columns": columns})

